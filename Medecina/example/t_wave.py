import base64
import glob
import os
import xml.etree.ElementTree as ET
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import wfdb
from scipy.signal import butter, filtfilt, find_peaks

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
TENMIN_DIR = os.path.join(BASE_DIR, "data_tenmin")
RES_DIR = os.path.join(BASE_DIR, "results")

# Записи из QT Database (есть ручная разметка T кардиологом)
RECORDS = [
    "sel100", "sel16265", "sel803", "sel16273", "sel17453", "sele0121",
    "sel40", "sel116", "sele0104", "sel114", "sel213", "sel301", "sel223",
]
TOL = 0.15  # допуск при сравнении с разметкой, с


def get_tenmin_records(tenmin_dir=TENMIN_DIR):
    """Список 10-минутных XML-тестов (имя файла без .xml)."""
    if not os.path.isdir(tenmin_dir):
        return []
    paths = sorted(glob.glob(os.path.join(tenmin_dir, "*.xml")))
    return [os.path.splitext(os.path.basename(p))[0] for p in paths]


def load_tenmin_xml(name, tenmin_dir=TENMIN_DIR):
    """
    Чтение 10-минутной ЭКГ из XML-файла Поли-Спектр.
    Возвращает словарь: метаданные пациента, fs, sig_names, сигналы в мВ, QRSTicks.
    """
    path = os.path.join(tenmin_dir, name + ".xml")
    root = ET.parse(path).getroot()
    patient_name = (root.findtext("Patient/Name") or name).strip()
    reg_date = (root.findtext("Records/Record_0/Date") or root.findtext("Patient/RegDate") or "").strip()
    rec = root.find("Records/Record_0")
    fs = int(float(rec.findtext("Frequency") or 1000))
    rec_time = float(rec.findtext("RecTime") or 600)

    qrs_b64 = rec.findtext("QRSTicks") or ""
    qrs_ticks = (
        np.frombuffer(base64.b64decode(qrs_b64), dtype="<i4").astype(int)
        if qrs_b64
        else np.array([], dtype=int)
    )

    curves_node = rec.find("Curves")
    cnt = int(curves_node.findtext("Count") or 0)
    sig_names = []
    raw_leads = []
    for k in range(cnt):
        c = curves_node.find(f"Curve_{k}")
        lname = (c.findtext("LeadName") or f"Ch{k+1}").strip()
        b64 = c.findtext("Curve") or ""
        # Исходные данные в Вольтах (float32), переводим в мВ
        arr_mv = np.frombuffer(base64.b64decode(b64), dtype="<f4").astype(np.float64) * 1000.0
        sig_names.append(lname)
        raw_leads.append(arr_mv)

    return {
        "name": name,
        "patient_name": patient_name,
        "date": reg_date,
        "fs": fs,
        "rec_time": rec_time,
        "sig_names": sig_names,
        "raw": raw_leads,
        "qrs_ticks": qrs_ticks,
    }


def bandpass(x, low, high, fs, order=2):
    """Полосовой фильтр Баттерворта без фазового сдвига."""
    nyq = fs / 2.0
    b, a = butter(order, [low / nyq, high / nyq], btype="band")
    return filtfilt(b, a, x)


def _qrs_integrated(x, fs):
    """Энергия QRS-комплекса (упрощенный Пан-Томпкинс) и оценка контрастности отведения."""
    f = bandpass(x, 5, 15, fs)
    d = np.diff(f, prepend=f[0])
    sq = d ** 2
    win = max(1, int(0.15 * fs))
    integ = np.convolve(sq, np.ones(win) / win, mode="same")
    snr = float(np.percentile(integ, 98) / (np.median(integ) + 1e-12))
    return integ, snr


def detect_r(x, fs):
    """
    Устойчивая к артефактам детекция R-зубцов по одному отведению (упрощенный Пан-Томпкинс).
    Порог считается по 10-секундным блокам по медиане старших пиков и ограничивается
    относительно глобального уровня QRS, чтобы единичные артефакты движения не подавляли ритм.
    """
    integ, _ = _qrs_integrated(x, fs)
    cand, _ = find_peaks(integ, distance=max(1, int(0.25 * fs)))
    if len(cand) == 0:
        return np.array([], dtype=int)

    blk = int(10 * fs)
    blk_refs = []
    for s in range(0, len(integ), blk):
        c = cand[(cand >= s) & (cand < s + blk)]
        if len(c) > 0:
            vals = np.sort(integ[c])
            blk_refs.append(np.median(vals[-min(len(vals), 8):]))
    global_ref = float(np.median(blk_refs)) if blk_refs else float(np.percentile(integ, 98))

    peaks = []
    for s in range(0, len(integ), blk):
        c = cand[(cand >= s) & (cand < s + blk)]
        if len(c) == 0:
            continue
        vals = np.sort(integ[c])
        local_ref = float(np.median(vals[-min(len(vals), 8):]))
        ref = max(0.35 * global_ref, min(local_ref, 2.5 * global_ref))
        peaks.extend(c[integ[c] > 0.28 * ref].tolist())

    peaks = np.array(sorted(set(peaks)), dtype=int)
    r = []
    w = int(0.08 * fs)
    for p in peaks:
        a, b = max(p - w, 0), min(p + w, len(x))
        r.append(a + int(np.argmax(np.abs(x[a:b] - np.median(x[a:b])))))
    r = np.unique(np.array(r, dtype=int))

    # Рефрактерная очистка (не ближе 220 мс)
    if len(r) > 1:
        cleaned = [int(r[0])]
        min_dist = int(0.22 * fs)
        for idx in r[1:]:
            idx = int(idx)
            if idx - cleaned[-1] < min_dist:
                if abs(x[idx]) > abs(x[cleaned[-1]]):
                    cleaned[-1] = idx
            else:
                cleaned.append(idx)
        r = np.array(cleaned, dtype=int)
    return r


def detect_r_dual(leads, fs):
    """Выбор лучшего из доступных отведений для детекции R-зубцов по стабильности RR и контрастности QRS."""
    best_lead = 0
    best_r = np.array([], dtype=int)
    best_score = -1.0
    snrs = []
    for idx, x in enumerate(leads):
        integ, snr = _qrs_integrated(x, fs)
        snrs.append(snr)
        r = detect_r(x, fs)
        if len(r) < 5:
            score = 0.0
        else:
            rr = np.diff(r) / fs
            valid = rr[(rr > 0.30) & (rr < 2.0)]
            if len(valid) < 3:
                score = 0.0
            else:
                med_rr = float(np.median(valid))
                iqr_rr = float(np.percentile(valid, 75) - np.percentile(valid, 25))
                reg = 1.0 / (0.02 + iqr_rr / med_rr)
                frac = len(valid) / len(rr)
                snr_rob = float(np.percentile(integ, 90) / (np.median(integ) + 1e-12))
                score = reg * frac * np.log1p(min(snr_rob, 25.0))
        if score > best_score:
            best_score = score
            best_lead = idx
            best_r = r
    return best_r, best_lead, snrs


def detect_t(x, r, fs, end_ratio=0.30, back_ratio=0.50, check_st_drop=False, return_details=False):
    """
    Детекция вершины и конца зубца T в окне после каждого R.

    Параметры:
    - end_ratio: доля от максимальной крутизны конечного склона для определения конца T.
    - back_ratio: порог крутизны обратного спада при восходящем наклоне.
    - check_st_drop: проверка положительного T при депрессии ST
      (смягченный порог спада 0.30 при реальном падении > 0.08 мВ за 80 мс).
    """
    t_peak, t_end = [], []
    details = []

    b_, a_ = butter(2, 10 / (fs / 2.0))
    dx = np.gradient(filtfilt(b_, a_, x), 1.0 / fs)  # мВ/с

    for i in range(len(r)):
        next_r = int(r[i + 1]) if i + 1 < len(r) else len(x)
        rr = next_r - int(r[i])
        start = int(r[i]) + int(0.12 * fs)
        stop = min(int(r[i]) + min(int(0.6 * rr), int(0.5 * fs)), len(x) - 1)
        if stop - start < 5:
            continue

        # Пропускаем хвост S-зубца: ждем первой смены знака производной
        zc = np.where(np.diff(np.sign(dx[start:stop])) != 0)[0]
        if len(zc) > 0:
            start = start + int(zc[0]) + 1
        if stop - start < 5:
            continue

        # Самый крутой участок в окне (обычно конечный склон T)
        m = start + int(np.argmax(np.abs(dx[start:stop])))
        sgn = -np.sign(dx[m])  # спад -> T положительный (+1), подъем -> отрицательный (-1)
        if sgn == 0:
            continue

        lim_back = min(m + int(0.2 * fs), next_r - int(0.1 * fs), len(x))
        back = -dx[m:lim_back] if lim_back > m else np.array([])

        # Проверяем, не является ли крутой подъем восходящим коленом положительного T
        is_pos_steep_rise = False
        if dx[m] > 0 and len(back) > 2:
            if back.max() > back_ratio * dx[m]:
                is_pos_steep_rise = True
            elif check_st_drop and back.max() > 0.30 * dx[m]:
                m2_cand = m + int(np.argmax(back))
                tp_cand = m + int(np.argmax(x[m:m2_cand + 1]))
                post_lim = min(tp_cand + int(0.08 * fs), next_r - int(0.08 * fs), len(x))
                if post_lim > tp_cand + 2 and (x[tp_cand] - np.min(x[tp_cand:post_lim])) > 0.08:
                    is_pos_steep_rise = True

        if is_pos_steep_rise:
            m2 = m + int(np.argmax(back))
            tp = m + int(np.argmax(x[m:m2 + 1]))
            m = m2
            polarity = 1
        else:
            if m - start < 1:
                continue
            tp = start + int(np.argmax(sgn * x[start:m + 1]))
            polarity = int(sgn)

        # Конец T: после конечного склона |dx| падает ниже end_ratio от максимальной.
        lim_end = max(m + 1, min(m + int(0.2 * fs), next_r - int(0.1 * fs), len(x)))
        q = np.where(np.abs(dx[m:lim_end]) < end_ratio * abs(dx[m]))[0]
        te = m + (int(q[0]) if len(q) > 0 else (lim_end - m))
        te = min(te, len(x) - 1)

        t_peak.append(int(tp))
        t_end.append(int(te))
        if return_details:
            details.append({
                "r": int(r[i]),
                "rr_ms": round(rr / fs * 1000.0, 1) if i + 1 < len(r) else None,
                "win_start": int(start),
                "win_stop": int(stop),
                "slope_idx": int(m),
                "t_peak": int(tp),
                "t_end": int(te),
                "polarity": polarity,
                "max_slope": float(dx[m]),
                "rt_ms": round((tp - int(r[i])) / fs * 1000.0, 1),
                "rt_end_ms": round((te - int(r[i])) / fs * 1000.0, 1),
                "t_amp_mv": round(float(x[tp] - x[te]), 3),
            })

    if return_details:
        return np.array(t_peak, dtype=int), np.array(t_end, dtype=int), dx, details
    return np.array(t_peak, dtype=int), np.array(t_end, dtype=int)


def is_lead_inverted(raw, r, fs):
    """
    Проверка перевёрнутой полярности отведения (например, при перепутанных электродах LA <-> RA):
    в перевёрнутом отведении одновременно отрицательны P, доминантный QRS и зубец T.
    Оценка делается по широкополосному сигналу (0.05–35 Гц), чтобы ФВЧ 0.5 Гц не искажал полярность.
    """
    if len(r) < 5:
        return False
    x = bandpass(raw, 0.05, 35.0, fs)
    w_qrs = int(0.05 * fs)
    t_a, t_b = int(0.14 * fs), int(0.32 * fs)
    p_a, p_b = int(0.18 * fs), int(0.07 * fs)
    qrs_vals, t_vals, p_vals = [], [], []
    step = max(1, len(r) // 60)
    for ri in r[::step]:
        ri = int(ri)
        if ri - int(0.25 * fs) < 0 or ri + int(0.42 * fs) >= len(x):
            continue
        base = float(np.median(x[ri + int(0.36 * fs) : ri + int(0.42 * fs)]))
        seg_q = x[ri - w_qrs : ri + w_qrs + 1] - base
        seg_t = x[ri + t_a : ri + t_b] - base
        seg_p = x[ri - p_a : ri - p_b] - base
        qrs_vals.append(seg_q[int(np.argmax(np.abs(seg_q)))])
        t_vals.append(seg_t[int(np.argmax(np.abs(seg_t)))])
        p_vals.append(seg_p[int(np.argmax(np.abs(seg_p)))])
    if len(qrs_vals) < 3:
        return False
    med_p = float(np.median(p_vals))
    med_q = float(np.median(qrs_vals))
    med_t = float(np.median(t_vals))
    return (med_q < -0.10) and (med_t < -0.05) and (med_p < 0.0)


def choose_best_t_lead(filtered_leads, r, fs, end_ratio=0.30, back_ratio=0.50, check_st_drop=False):
    """
    Автоматический выбор отведения с наиболее выраженным и стабильным зубцом T:
    максимум отношения медианной амплитуды |T| к разбросу (IQR) интервала R-Tпик.
    """
    best_idx = 0
    best_score = -1.0
    for idx, x in enumerate(filtered_leads):
        _, _, _, det = detect_t(
            x, r, fs,
            end_ratio=end_ratio, back_ratio=back_ratio, check_st_drop=check_st_drop,
            return_details=True,
        )
        if len(det) < 5:
            continue
        rts = np.array([d["rt_ms"] for d in det])
        amps = np.abs([d["t_amp_mv"] for d in det])
        iqr = max(4.0, float(np.percentile(rts, 75) - np.percentile(rts, 25)))
        med_amp = float(np.median(amps))
        score = med_amp / iqr
        if score > best_score:
            best_score = score
            best_idx = idx
    return best_idx


def load_reference(name, data_dir=DATA_DIR):
    """Ручная разметка кардиолога QTDB (q1c): 't' - вершина T, следующая ')' - конец T."""
    ann = wfdb.rdann(os.path.join(data_dir, name), "q1c")
    ref_peak, ref_end, ref_r = [], [], []
    for i, s in enumerate(ann.symbol):
        if s == "N":
            ref_r.append(int(ann.sample[i]))
        elif s == "t":
            ref_peak.append(int(ann.sample[i]))
            if i + 1 < len(ann.symbol) and ann.symbol[i + 1] == ")":
                ref_end.append(int(ann.sample[i + 1]))
            else:
                ref_end.append(-1)
    return np.array(ref_peak, dtype=int), np.array(ref_end, dtype=int), np.array(ref_r, dtype=int)


def compare(det, ref, fs, tol=TOL):
    """Сопоставление 1-к-1 найденных точек с разметкой в пределах tol, ошибки в мс."""
    errors = []
    used = set()
    for p in ref:
        if p < 0 or len(det) == 0:
            continue
        order = np.argsort(np.abs(det - p))
        for j in order:
            j = int(j)
            if abs(det[j] - p) > tol * fs:
                break
            if j not in used:
                used.add(j)
                errors.append((det[j] - p) / fs * 1000.0)
                break
    return np.array(errors, dtype=float)


def analyze_tenmin_record(
    name,
    lead="auto",
    r_source="algo",
    dual_r=True,
    low_hz=0.5,
    high_hz=20.0,
    end_ratio=0.30,
    back_ratio=0.50,
    check_st_drop=False,
    auto_invert=True,
    force_invert=False,
    tenmin_dir=TENMIN_DIR,
):
    """Полный анализ одной 10-минутной XML-записи."""
    data = load_tenmin_xml(name, tenmin_dir=tenmin_dir)
    fs = data["fs"]
    raw_leads = [arr.copy() for arr in data["raw"]]
    filtered_leads = [bandpass(raw, low_hz, high_hz, fs) for raw in raw_leads]
    qrs_ticks = data["qrs_ticks"]

    snrs = [_qrs_integrated(x, fs)[1] for x in filtered_leads]
    if r_source == "device" and len(qrs_ticks) > 0:
        r = qrs_ticks.copy()
        r_lead = -1
    elif dual_r and len(filtered_leads) > 1:
        r, r_lead, snrs = detect_r_dual(filtered_leads, fs)
    else:
        tmp_lead = 1 if (lead == "auto" and len(filtered_leads) > 1) else (int(lead) if lead != "auto" else 0)
        tmp_lead = max(0, min(len(filtered_leads) - 1, tmp_lead))
        r = detect_r(filtered_leads[tmp_lead], fs)
        r_lead = tmp_lead

    # Проверяем и при необходимости исправляем перевёрнутую полярность отведений (LA<->RA)
    inverted_leads = []
    for idx in range(len(raw_leads)):
        inv = bool(auto_invert and is_lead_inverted(raw_leads[idx], r, fs))
        if force_invert:
            inv = not inv
        inverted_leads.append(inv)
        if inv:
            raw_leads[idx] = -raw_leads[idx]
            filtered_leads[idx] = -filtered_leads[idx]

    if lead == "auto":
        t_lead = choose_best_t_lead(
            filtered_leads, r, fs,
            end_ratio=end_ratio, back_ratio=back_ratio, check_st_drop=check_st_drop,
        )
    else:
        t_lead = max(0, min(len(filtered_leads) - 1, int(lead)))

    x_t = filtered_leads[t_lead]
    # Если инверсия активна и R искались по тому же перевёрнутому отведению, уточним полярность R
    if r_source == "algo" and inverted_leads[t_lead] and (r_lead == t_lead or not dual_r):
        r = detect_r(filtered_leads[t_lead], fs)

    t_peak, t_end, dx, beat_details = detect_t(
        x_t, r, fs,
        end_ratio=end_ratio, back_ratio=back_ratio, check_st_drop=check_st_drop,
        return_details=True,
    )

    # Сравнение нашего детектора R (или выбранных R) с QRSTicks прибора (±80 мс)
    e_r_vs_dev = compare(r, qrs_ticks, fs, tol=0.08)
    r_extra = max(0, len(r) - len(e_r_vs_dev))

    rr_samples = np.diff(r) if len(r) > 1 else np.array([fs])
    # Отсеиваем редкие артефактные паузы > 2 с при расчете медианной ЧСС
    valid_rr = rr_samples[(rr_samples > 0.25 * fs) & (rr_samples < 2.2 * fs)]
    med_rr_s = float(np.median(valid_rr if len(valid_rr) else rr_samples)) / fs
    hr = 60.0 / med_rr_s if med_rr_s > 0 else 0.0

    rts = np.array([d["rt_ms"] for d in beat_details], dtype=float)
    rt_ends = np.array([d["rt_end_ms"] for d in beat_details], dtype=float)
    amps = np.array([d["t_amp_mv"] for d in beat_details], dtype=float)
    pols = np.array([d["polarity"] for d in beat_details], dtype=float)
    phys_ok = np.mean((rts >= 120.0) & (rts <= 380.0)) * 100.0 if len(rts) else 0.0

    # Оценочный QTc (по Базетту с поправкой на ~40 мс от начала Q до вершины R)
    qt_est_s = (float(np.median(rt_ends)) + 35.0) / 1000.0 if len(rt_ends) else 0.0
    qtc_bazett_ms = (qt_est_s / np.sqrt(max(0.3, med_rr_s))) * 1000.0 if qt_est_s > 0 else 0.0

    return {
        "dataset": "tenmin",
        "name": name,
        "patient_name": data["patient_name"],
        "date": data["date"],
        "fs": fs,
        "sig_names": data["sig_names"],
        "raw": raw_leads,
        "filtered": filtered_leads,
        "dx": dx,
        "lead": t_lead,
        "inverted": bool(inverted_leads[t_lead]),
        "inverted_leads": inverted_leads,
        "r_lead": int(r_lead),
        "r_source": r_source,
        "qrs_snr": [float(s) for s in snrs],
        "r": r,
        "qrs_ticks": qrs_ticks,
        "t_peak": t_peak,
        "t_end": t_end,
        "beat_details": beat_details,
        "hr": round(hr, 1),
        "r_hits_dev": int(len(e_r_vs_dev)),
        "r_dev_total": int(len(qrs_ticks)),
        "r_extra_dev": int(r_extra),
        "rt_med": round(float(np.median(rts)), 1) if len(rts) else None,
        "rt_iqr": round(float(np.percentile(rts, 75) - np.percentile(rts, 25)), 1) if len(rts) else None,
        "rt_end_med": round(float(np.median(rt_ends)), 1) if len(rt_ends) else None,
        "rt_end_iqr": round(float(np.percentile(rt_ends, 75) - np.percentile(rt_ends, 25)), 1) if len(rt_ends) else None,
        "t_amp_med": round(float(np.median(amps)), 3) if len(amps) else None,
        "pos_pct": round(float(np.mean(pols > 0) * 100.0), 1) if len(pols) else 0.0,
        "phys_ok_pct": round(float(phys_ok), 1),
        "qtc_est_ms": round(float(qtc_bazett_ms), 0),
    }


def analyze_record(
    name,
    lead=0,
    dual_r=False,
    low_hz=0.5,
    high_hz=20.0,
    end_ratio=0.30,
    back_ratio=0.50,
    check_st_drop=False,
    data_dir=DATA_DIR,
):
    """Полный анализ одной записи QTDB с возвратом сигналов, разметки, детекций и метрик."""
    rec = wfdb.rdrecord(os.path.join(data_dir, name))
    fs = int(rec.fs)
    raw0 = rec.p_signal[:, 0]
    raw1 = rec.p_signal[:, 1] if rec.p_signal.shape[1] > 1 else raw0

    x0 = bandpass(raw0, low_hz, high_hz, fs)
    x1 = bandpass(raw1, low_hz, high_hz, fs)
    x_t = x0 if lead == 0 else x1

    if dual_r and rec.p_signal.shape[1] > 1:
        r, r_lead, snrs = detect_r_dual([x0, x1], fs)
    else:
        r_lead = lead
        r = detect_r(x_t, fs)
        snrs = [_qrs_integrated(x0, fs)[1], _qrs_integrated(x1, fs)[1]]

    t_peak, t_end, dx, beat_details = detect_t(
        x_t, r, fs,
        end_ratio=end_ratio, back_ratio=back_ratio, check_st_drop=check_st_drop,
        return_details=True,
    )
    ref_peak, ref_end, ref_r = load_reference(name, data_dir=data_dir)

    e_peak = compare(t_peak, ref_peak, fs)
    e_end = compare(t_end, ref_end[ref_end > 0], fs)
    e_r = compare(r, ref_r, fs, tol=0.10)

    rr_samples = np.diff(r) if len(r) > 1 else np.array([fs])
    hr = float(60.0 * fs / np.median(rr_samples))

    return {
        "dataset": "qtdb",
        "name": name,
        "fs": fs,
        "sig_names": list(rec.sig_name),
        "raw": [raw0, raw1],
        "filtered": [x0, x1],
        "dx": dx,
        "lead": lead,
        "r_lead": int(r_lead),
        "qrs_snr": [float(snrs[0]), float(snrs[1])],
        "r": r,
        "t_peak": t_peak,
        "t_end": t_end,
        "beat_details": beat_details,
        "ref_r": ref_r,
        "ref_peak": ref_peak,
        "ref_end": ref_end,
        "e_r": e_r,
        "e_peak": e_peak,
        "e_end": e_end,
        "hr": hr,
    }


def run_tenmin_benchmark(save_plots=True):
    """Оценка 10-минутных XML-записей и сохранение графиков в results/."""
    names = get_tenmin_records()
    if not names:
        print("XML-записи в data_tenmin/ не найдены.")
        return
    os.makedirs(RES_DIR, exist_ok=True)
    print("\nАНАЛИЗ 10-МИНУТНЫХ ЭКГ-ТЕСТОВ (1000 Гц, 3 отведения)")
    print("%-22s %5s %4s %11s %6s %13s %13s %9s" % (
        "Испытуемый", "Отв.", "ЧСС", "R vs прибор", "T", "R-Tпик, мс", "R-Tкон, мс", "Ампл. T",
    ))

    for name in names:
        res = analyze_tenmin_record(name, lead="auto", r_source="algo", dual_r=True)
        lname = res["sig_names"][res["lead"]]
        r_str = f"{res['r_hits_dev']}/{res['r_dev_total']}"
        rt_str = f"{res['rt_med']:.0f} (IQR {res['rt_iqr']:.0f})"
        rte_str = f"{res['rt_end_med']:.0f} (IQR {res['rt_end_iqr']:.0f})"
        print("%-22s %5s %4.0f %11s %6d %13s %13s %+7.3f мВ" % (
            res["patient_name"], lname, res["hr"], r_str, len(res["t_peak"]),
            rt_str, rte_str, res["t_amp_med"],
        ))

        if save_plots:
            fs = res["fs"]
            x = res["filtered"][res["lead"]]
            r = res["r"]
            tp = res["t_peak"]
            te = res["t_end"]
            # Участок 8 секунд из середины записи
            mid = len(x) // 2
            a, b = max(0, mid - 4 * fs), min(len(x), mid + 4 * fs)
            tt = np.arange(a, b) / fs

            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 6.2), gridspec_kw={"height_ratios": [1.3, 1]})
            ax1.plot(tt, x[a:b], "k", lw=1, label=f"ЭКГ (отв. {lname}, 0.5-20 Гц)")
            rr_ = r[(r >= a) & (r < b)]
            ax1.plot(rr_ / fs, x[rr_], "bo", ms=5, label="R")
            tp_ = tp[(tp >= a) & (tp < b)]
            ax1.plot(tp_ / fs, x[tp_], "r^", ms=8, label="T вершина")
            te_ = te[(te >= a) & (te < b)]
            ax1.plot(te_ / fs, x[te_], "ms", ms=6, label="T конец")
            ax1.set_title(f"{res['patient_name']} — отведение {lname}, ЧСС {res['hr']:.0f} уд/мин")
            ax1.set_ylabel("мВ")
            ax1.set_xlabel("Время, с")
            ax1.legend(loc="upper right", fontsize=8)
            ax1.grid(alpha=0.3)

            # Нижний график: динамика R-Tпик и R-Tконец за 10 минут
            t_beats = np.array([d["r"] / fs for d in res["beat_details"]])
            rts = np.array([d["rt_ms"] for d in res["beat_details"]])
            rtes = np.array([d["rt_end_ms"] for d in res["beat_details"]])
            mask = (rts >= 100) & (rts <= 400)
            ax2.plot(t_beats[mask], rts[mask], ".", ms=3.5, color="tab:red", alpha=0.75, label="R-Tпик, мс")
            ax2.plot(t_beats[mask], rtes[mask], ".", ms=3.5, color="tab:purple", alpha=0.65, label="R-Tконец, мс")
            ax2.set_xlabel("Время записи, с (0–600 с)")
            ax2.set_ylabel("Интервал, мс")
            ax2.set_ylim(100, 440)
            ax2.legend(loc="upper right", fontsize=8)
            ax2.grid(alpha=0.3)

            plt.tight_layout()
            plt.savefig(os.path.join(RES_DIR, f"tenmin_{name}.png"), dpi=120)
            plt.close()


if __name__ == "__main__":
    run_tenmin_benchmark(save_plots=True)
