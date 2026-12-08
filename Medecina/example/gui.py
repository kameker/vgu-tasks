import argparse
from collections import OrderedDict
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import urllib.parse
import webbrowser

import numpy as np

from t_wave import (
    RECORDS,
    TOL,
    analyze_record,
    analyze_tenmin_record,
    get_tenmin_records,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "gui_static")

TENMIN_NOTES = {
    "Быковский Андрей": {
        "tag": "перепутаны электроды (испр. −I) · ЧСС 96",
        "note": "В исходном XML отведение I было записано перевёрнутым (P < 0, QRS < 0, T < 0 — характерно для перепутанных электродов LA ↔ RA, при этом отведения II и III также поменялись местами). Алгоритм автоматически обнаруживает инверсию полярности и переворачивает отведение I в нормальный вид (+0.34 мВ).",
    },
    "Новиков Павел": {
        "tag": "чистый ритм · ЧСС 83",
        "note": "Ровная синусовая ЭКГ с выраженным положительным зубцом T (+0.33 мВ в отведении II). Совпадение R с прибором 818 из 821 (99.6%), разброс интервала R–Tпик всего 4 мс на 825 ударах.",
    },
    "Перунов Илья": {
        "tag": "крупный T · ЧСС 78",
        "note": "Высокий положительный зубец T (+0.40 мВ в отведении I и +0.36 мВ в II). В отведении III зубец T сглажен (+0.04 мВ), поэтому автовыбор опирается на отведение I (IQR R–Tпик 10 мс).",
    },
    "Свиридов Максим": {
        "tag": "артефакты движения · ЧСС 90",
        "note": "На 10–30 с и 560–600 с присутствуют сильные двигательные артефакты (до 20–34 мВ). Устойчивый к выбросам пороговый детектор R сохраняет 859 из 889 комплексов (96.6%), а в отведении II интервал R–Tпик стабилен (211 мс, IQR 11 мс).",
    },
    "Соколова Александра": {
        "tag": "стабильный ритм · ЧСС 84",
        "note": "Высококачественная запись во II отведении: совпадение R с прибором 832 из 833 (99.9%, 0 лишних пиков), R–Tпик 234 мс (IQR 7 мс), R–Tконец 314 мс (IQR 9 мс).",
    },
}

QTDB_NOTES = {
    "sel100": {"group": "typical", "tag": "инверсия T", "note": "Инвертированный зубец T (~ −0.14 мВ) и плотный P-зубец. Алгоритм по производной даёт 2.4 ± 7.5 мс."},
    "sel16265": {"group": "typical", "tag": "выраженный S", "note": "Сдвиг начала окна до первой смены знака производной отсекает хвост S-зубца (~8 мс)."},
    "sel803": {"group": "typical", "tag": "нормальный T", "note": "Классическая асимметричная форма положительного T: вершина 1.7 ± 7.8 мс, конец 3.3 ± 11.6 мс."},
    "sel16273": {"group": "typical", "tag": "нормальный T", "note": "Чёткий положительный T в первом отведении (2.9 ± 5.8 мс)."},
    "sel17453": {"group": "typical", "tag": "сглаженный T", "note": "Пологий положительный T с волной U."},
    "sele0121": {"group": "typical", "tag": "тахикардия 96", "note": "Высокая ЧСС (96 уд/мин). Адаптивное окно 0.6·RR не захватывает следующий зубец P."},
    "sel40": {"group": "typical", "tag": "нормальный T", "note": "Стабильный синусовый ритм, −0.8 ± 11.0 мс."},
    "sel116": {"group": "typical", "tag": "высокий T", "note": "Крупный T (0.7 мВ), 50 из 50 ударов, точность 7.6 ± 8.0 мс."},
    "sele0104": {"group": "hard", "tag": "брадикардия 53", "note": "Пологий T в отведении D3; во 2-м отведении D4 вершина ~0.0 мс."},
    "sel114": {"group": "hard", "tag": "малый QRS / высокий T", "note": "В V5 амплитуда QRS очень мала; автовыбор R по MLII даёт 50/50 и ошибку 1.4 ± 8.4 мс."},
    "sel213": {"group": "hard", "tag": "двухфазный T, 109", "note": "Двухфазный T в MLII; в V1 (отв. 2) однофазный положительный T даёт 3.9 ± 14.2 мс."},
    "sel301": {"group": "hard", "tag": "депрессия ST", "note": "Выраженная депрессия ST перед положительным T. Проверка ST-спада снижает ошибку с −97 до −13.5 мс."},
    "sel223": {"group": "hard", "tag": "депрессия ST", "note": "Опущенный сегмент ST и невысокий положительный T в MLII."},
}

_CACHE = OrderedDict()
_CACHE_LOCK = threading.Lock()
_CACHE_MAX = 48


def _get_analysis(dataset, name, params):
    key = (
        dataset,
        name,
        str(params["lead"]),
        params["r_source"],
        params["dual_r"],
        round(params["low_hz"], 2),
        round(params["high_hz"], 2),
        round(params["end_ratio"], 3),
        round(params["back_ratio"], 3),
        params["check_st_drop"],
        params["auto_invert"],
        params["force_invert"],
    )
    with _CACHE_LOCK:
        if key in _CACHE:
            _CACHE.move_to_end(key)
            return _CACHE[key]

    if dataset == "tenmin":
        lead_arg = "auto" if str(params["lead"]) == "auto" else int(params["lead"])
        res = analyze_tenmin_record(
            name,
            lead=lead_arg,
            r_source=params["r_source"],
            dual_r=params["dual_r"],
            low_hz=params["low_hz"],
            high_hz=params["high_hz"],
            end_ratio=params["end_ratio"],
            back_ratio=params["back_ratio"],
            check_st_drop=params["check_st_drop"],
            auto_invert=params["auto_invert"],
            force_invert=params["force_invert"],
        )
    else:
        lead_arg = 0 if str(params["lead"]) == "auto" else min(1, int(params["lead"]))
        res = analyze_record(
            name,
            lead=lead_arg,
            dual_r=params["dual_r"],
            low_hz=params["low_hz"],
            high_hz=params["high_hz"],
            end_ratio=params["end_ratio"],
            back_ratio=params["back_ratio"],
            check_st_drop=params["check_st_drop"],
        )

    with _CACHE_LOCK:
        _CACHE[key] = res
        while len(_CACHE) > _CACHE_MAX:
            _CACHE.popitem(last=False)
    return res


def _parse_params(query):
    def _float(k, default, lo, hi):
        try:
            v = float(query.get(k, [default])[0])
            return max(lo, min(hi, v))
        except (TypeError, ValueError):
            return default

    def _bool(k, default):
        v = str(query.get(k, [str(default)])[0]).lower()
        return v in ("1", "true", "yes", "on")

    lead_raw = str(query.get("lead", ["auto"])[0]).lower()
    if lead_raw not in ("auto", "0", "1", "2"):
        lead_raw = "auto"

    r_source = str(query.get("r_source", ["algo"])[0]).lower()
    if r_source not in ("algo", "device"):
        r_source = "algo"

    return {
        "lead": lead_raw,
        "r_source": r_source,
        "dual_r": _bool("dual_r", True),
        "low_hz": _float("low_hz", 0.5, 0.05, 5.0),
        "high_hz": _float("high_hz", 20.0, 8.0, 45.0),
        "end_ratio": _float("end_ratio", 0.30, 0.05, 0.60),
        "back_ratio": _float("back_ratio", 0.50, 0.15, 0.90),
        "check_st_drop": _bool("check_st_drop", False),
        "auto_invert": _bool("auto_invert", True),
        "force_invert": _bool("force_invert", False),
    }


def _stats(arr):
    if len(arr) == 0:
        return {"mean": None, "std": None, "med_abs": None, "lt40": 0.0}
    return {
        "mean": round(float(np.mean(arr)), 1),
        "std": round(float(np.std(arr)), 1),
        "med_abs": round(float(np.median(np.abs(arr))), 1),
        "lt40": round(float(100.0 * np.mean(np.abs(arr) < 40.0)), 1),
    }


def _build_minimap(sig, buckets=900):
    n = len(sig)
    step = max(1, n // buckets)
    trimmed = sig[: (n // step) * step].reshape(-1, step)
    mins = np.round(trimmed.min(axis=1), 3).tolist()
    maxs = np.round(trimmed.max(axis=1), 3).tolist()
    return {"mins": mins, "maxs": maxs, "step": step}


def _match_errors_per_ref(det, ref, fs, tol=TOL):
    out = []
    used = set()
    for p in ref:
        if p < 0 or len(det) == 0:
            out.append(None)
            continue
        order = np.argsort(np.abs(det - p))
        matched = None
        for j in order:
            j = int(j)
            if abs(det[j] - p) > tol * fs:
                break
            if j not in used:
                used.add(j)
                matched = round(float((det[j] - p) / fs * 1000.0), 1)
                break
        out.append(matched)
    return out


class GuiHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def log_message(self, format, *args):
        pass

    def _send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        dataset = str(query.get("dataset", ["tenmin"])[0])
        if dataset not in ("tenmin", "qtdb"):
            dataset = "tenmin"

        if parsed.path == "/api/summary":
            params = _parse_params(query)
            if dataset == "tenmin":
                names = get_tenmin_records()
                rows = []
                tot_r_hits = 0
                tot_r_dev = 0
                tot_t = 0
                iqrs = []
                phys_oks = []
                for name in names:
                    res = _get_analysis("tenmin", name, params)
                    meta = TENMIN_NOTES.get(name, {})
                    tot_r_hits += res["r_hits_dev"]
                    tot_r_dev += res["r_dev_total"]
                    tot_t += len(res["t_peak"])
                    if res["rt_iqr"] is not None:
                        iqrs.append(res["rt_iqr"])
                    phys_oks.append(res["phys_ok_pct"])
                    rows.append({
                        "name": name,
                        "display_name": res["patient_name"],
                        "date": res["date"],
                        "tag": meta.get("tag", ""),
                        "note": meta.get("note", ""),
                        "sig_names": res["sig_names"],
                        "lead": res["lead"],
                        "inverted": res["inverted"],
                        "lead_name": res["sig_names"][res["lead"]],
                        "r_lead": res["r_lead"],
                        "hr": round(res["hr"], 0),
                        "r_hits_dev": res["r_hits_dev"],
                        "r_dev_total": res["r_dev_total"],
                        "r_extra_dev": res["r_extra_dev"],
                        "r_match_pct": round(100.0 * res["r_hits_dev"] / max(1, res["r_dev_total"]), 1),
                        "t_count": int(len(res["t_peak"])),
                        "rt_med": res["rt_med"],
                        "rt_iqr": res["rt_iqr"],
                        "rt_end_med": res["rt_end_med"],
                        "rt_end_iqr": res["rt_end_iqr"],
                        "t_amp_med": res["t_amp_med"],
                        "pos_pct": res["pos_pct"],
                        "phys_ok_pct": res["phys_ok_pct"],
                        "qtc_est_ms": res["qtc_est_ms"],
                    })
                self._send_json({
                    "dataset": "tenmin",
                    "params": params,
                    "records": rows,
                    "total": {
                        "r_hits_dev": tot_r_hits,
                        "r_dev_total": tot_r_dev,
                        "r_match_pct": round(100.0 * tot_r_hits / max(1, tot_r_dev), 1),
                        "t_count": tot_t,
                        "med_iqr": round(float(np.median(iqrs)), 1) if iqrs else None,
                        "mean_phys_ok": round(float(np.mean(phys_oks)), 1) if phys_oks else 0.0,
                    },
                })
                return

            # QTDB summary
            rows = []
            all_p, all_e = [], []
            total_ref = 0
            for name in RECORDS:
                res = _get_analysis("qtdb", name, params)
                ep = res["e_peak"]
                ee = res["e_end"]
                all_p.extend(ep.tolist())
                all_e.extend(ee.tolist())
                total_ref += len(res["ref_peak"])
                meta = QTDB_NOTES.get(name, {})
                rows.append({
                    "name": name,
                    "display_name": name,
                    "group": meta.get("group", "typical"),
                    "tag": meta.get("tag", ""),
                    "note": meta.get("note", ""),
                    "sig_names": res["sig_names"],
                    "hr": round(res["hr"], 0),
                    "r_lead": res["r_lead"],
                    "t_count": int(len(res["t_peak"])),
                    "r_hits": int(len(res["e_r"])),
                    "r_ref": int(len(res["ref_r"])),
                    "t_hits": int(len(ep)),
                    "t_ref": int(len(res["ref_peak"])),
                    "peak": _stats(ep),
                    "end": _stats(ee),
                })
            all_p_arr = np.array(all_p, dtype=float)
            all_e_arr = np.array(all_e, dtype=float)
            self._send_json({
                "dataset": "qtdb",
                "params": params,
                "records": rows,
                "total": {
                    "t_hits": int(len(all_p_arr)),
                    "t_ref": int(total_ref),
                    "sensitivity": round(100.0 * len(all_p_arr) / max(1, total_ref), 1),
                    "peak": _stats(all_p_arr),
                    "end": _stats(all_e_arr),
                    "peak_errors": [round(float(v), 1) for v in all_p_arr],
                    "end_errors": [round(float(v), 1) for v in all_e_arr],
                },
            })
            return

        if parsed.path == "/api/record":
            params = _parse_params(query)
            if dataset == "tenmin":
                names = get_tenmin_records()
                name = query.get("name", [names[0] if names else ""])[0]
                if name not in names:
                    self._send_json({"error": "Unknown XML record"}, status=HTTPStatus.BAD_REQUEST)
                    return
                res = _get_analysis("tenmin", name, params)
                fs = res["fs"]
                x_t = res["filtered"][res["lead"]]
                meta = TENMIN_NOTES.get(name, {})

                qrs_ticks = res["qrs_ticks"]
                beats = []
                # Временной ряд для графиков трендов за 10 минут
                trend_t = []
                trend_hr = []
                trend_rt = []
                trend_rte = []

                for i, bd in enumerate(res["beat_details"]):
                    rs = bd["r"]
                    rr_ms = bd["rr_ms"]
                    inst_hr = round(60000.0 / rr_ms, 1) if (rr_ms and 300 <= rr_ms <= 2000) else None
                    dev_match = bool(len(qrs_ticks) and np.min(np.abs(qrs_ticks - rs)) <= 0.08 * fs)
                    is_outlier = (bd["rt_ms"] < 120.0) or (bd["rt_ms"] > 380.0) or (not dev_match)
                    beats.append({
                        "idx": i + 1,
                        "r": rs,
                        "t_sec": round(rs / fs, 3),
                        "rr_ms": rr_ms,
                        "rt_ms": bd["rt_ms"],
                        "rt_end_ms": bd["rt_end_ms"],
                        "fall_ms": round(bd["rt_end_ms"] - bd["rt_ms"], 1),
                        "t_amp_mv": bd["t_amp_mv"],
                        "polarity": bd["polarity"],
                        "dev_match": dev_match,
                        "is_outlier": is_outlier,
                    })
                    trend_t.append(round(rs / fs, 2))
                    trend_hr.append(inst_hr)
                    trend_rt.append(bd["rt_ms"] if 100 <= bd["rt_ms"] <= 420 else None)
                    trend_rte.append(bd["rt_end_ms"] if 140 <= bd["rt_end_ms"] <= 520 else None)

                self._send_json({
                    "dataset": "tenmin",
                    "name": name,
                    "display_name": res["patient_name"],
                    "date": res["date"],
                    "tag": meta.get("tag", ""),
                    "note": meta.get("note", ""),
                    "fs": fs,
                    "n_samples": int(len(x_t)),
                    "duration_s": round(len(x_t) / fs, 2),
                    "sig_names": res["sig_names"],
                    "lead": res["lead"],
                    "inverted": res["inverted"],
                    "r_lead": res["r_lead"],
                    "r_source": res["r_source"],
                    "qrs_snr": [round(s, 1) for s in res["qrs_snr"]],
                    "hr": res["hr"],
                    "r_count": int(len(res["r"])),
                    "t_count": int(len(res["t_peak"])),
                    "r_hits_dev": res["r_hits_dev"],
                    "r_dev_total": res["r_dev_total"],
                    "r_extra_dev": res["r_extra_dev"],
                    "r_match_pct": round(100.0 * res["r_hits_dev"] / max(1, res["r_dev_total"]), 1),
                    "rt_med": res["rt_med"],
                    "rt_iqr": res["rt_iqr"],
                    "rt_end_med": res["rt_end_med"],
                    "rt_end_iqr": res["rt_end_iqr"],
                    "t_amp_med": res["t_amp_med"],
                    "pos_pct": res["pos_pct"],
                    "phys_ok_pct": res["phys_ok_pct"],
                    "qtc_est_ms": res["qtc_est_ms"],
                    "minimap": _build_minimap(x_t),
                    "ref_span": [0, int(len(x_t))],
                    "default_center": int(len(x_t) // 2),
                    "beats": beats,
                    "trends": {
                        "t": trend_t,
                        "hr": trend_hr,
                        "rt": trend_rt,
                        "rte": trend_rte,
                    },
                    "r": res["r"].tolist(),
                    "qrs_ticks": qrs_ticks.tolist(),
                    "t_peak": res["t_peak"].tolist(),
                    "t_end": res["t_end"].tolist(),
                    "beat_details": res["beat_details"],
                })
                return

            # QTDB record
            name = query.get("name", [RECORDS[0]])[0]
            if name not in RECORDS:
                self._send_json({"error": "Unknown record"}, status=HTTPStatus.BAD_REQUEST)
                return
            res = _get_analysis("qtdb", name, params)
            fs = res["fs"]
            x_t = res["filtered"][res["lead"]]
            ref_peak = res["ref_peak"]
            ref_end = res["ref_end"]
            t_peak = res["t_peak"]
            t_end = res["t_end"]
            r = res["r"]

            peak_match = _match_errors_per_ref(t_peak, ref_peak, fs)
            end_match = _match_errors_per_ref(t_end, ref_end, fs)
            r_match = _match_errors_per_ref(r, res["ref_r"], fs, tol=0.10)

            beats_ref = []
            for idx in range(len(ref_peak)):
                rp = int(ref_peak[idx])
                re = int(ref_end[idx])
                j_t = int(np.argmin(np.abs(t_peak - rp))) if len(t_peak) else -1
                j_r = int(np.argmin(np.abs(res["ref_r"] - rp))) if len(res["ref_r"]) else -1
                det_info = res["beat_details"][j_t] if (j_t >= 0 and abs(t_peak[j_t] - rp) <= TOL * fs) else None
                beats_ref.append({
                    "idx": idx + 1,
                    "ref_r": int(res["ref_r"][j_r]) if j_r >= 0 else None,
                    "ref_peak": rp,
                    "ref_end": re if re > 0 else None,
                    "det_peak": int(t_peak[j_t]) if det_info else None,
                    "det_end": int(t_end[j_t]) if det_info else None,
                    "polarity": det_info["polarity"] if det_info else None,
                    "err_peak_ms": peak_match[idx],
                    "err_end_ms": end_match[idx],
                    "err_r_ms": r_match[j_r] if (j_r >= 0 and j_r < len(r_match)) else None,
                })

            meta = QTDB_NOTES.get(name, {})
            self._send_json({
                "dataset": "qtdb",
                "name": name,
                "display_name": name,
                "group": meta.get("group", "typical"),
                "tag": meta.get("tag", ""),
                "note": meta.get("note", ""),
                "fs": fs,
                "n_samples": int(len(x_t)),
                "duration_s": round(len(x_t) / fs, 2),
                "sig_names": res["sig_names"],
                "lead": res["lead"],
                "r_lead": res["r_lead"],
                "qrs_snr": [round(s, 1) for s in res["qrs_snr"]],
                "hr": round(res["hr"], 1),
                "t_count": int(len(t_peak)),
                "r_count": int(len(r)),
                "r_hits": int(len(res["e_r"])),
                "r_ref_total": int(len(res["ref_r"])),
                "t_hits": int(len(res["e_peak"])),
                "t_ref_total": int(len(ref_peak)),
                "peak_stats": _stats(res["e_peak"]),
                "end_stats": _stats(res["e_end"]),
                "minimap": _build_minimap(x_t),
                "ref_span": [int(ref_peak[0]), int(ref_peak[-1])] if len(ref_peak) else [0, 0],
                "default_center": int(ref_peak[len(ref_peak) // 2]) if len(ref_peak) else len(x_t) // 2,
                "beats_ref": beats_ref,
                "r": r.tolist(),
                "t_peak": t_peak.tolist(),
                "t_end": t_end.tolist(),
                "ref_r": res["ref_r"].tolist(),
                "ref_peak": ref_peak.tolist(),
                "ref_end": ref_end[ref_end > 0].tolist(),
                "beat_details": res["beat_details"],
            })
            return

        if parsed.path == "/api/window":
            params = _parse_params(query)
            if dataset == "tenmin":
                names = get_tenmin_records()
                name = query.get("name", [names[0] if names else ""])[0]
                if name not in names:
                    self._send_json({"error": "Unknown XML record"}, status=HTTPStatus.BAD_REQUEST)
                    return
                res = _get_analysis("tenmin", name, params)
            else:
                name = query.get("name", [RECORDS[0]])[0]
                if name not in RECORDS:
                    self._send_json({"error": "Unknown record"}, status=HTTPStatus.BAD_REQUEST)
                    return
                res = _get_analysis("qtdb", name, params)

            fs = res["fs"]
            n = len(res["filtered"][0])
            a = max(0, int(query.get("a", [0])[0]))
            b = min(n, int(query.get("b", [min(n, 8 * fs)])[0]))
            if b <= a:
                b = min(n, a + fs)

            lead = res["lead"]
            other = (lead + 1) % len(res["filtered"])
            self._send_json({
                "a": a,
                "b": b,
                "fs": fs,
                "other_name": res["sig_names"][other],
                "filtered": np.round(res["filtered"][lead][a:b], 4).tolist(),
                "other_lead": np.round(res["filtered"][other][a:b], 4).tolist(),
                "raw": np.round(res["raw"][lead][a:b] - np.median(res["raw"][lead][a:b]), 4).tolist(),
                "dx": np.round(res["dx"][a:b], 4).tolist(),
            })
            return

        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()


def main():
    parser = argparse.ArgumentParser(description="GUI для демонстрации детекции зубца T на ЭКГ")
    parser.add_argument("--port", type=int, default=8050, help="Порт локального сервера (0 = свободный)")
    parser.add_argument("--no-browser", action="store_true", help="Не открывать браузер автоматически")
    args = parser.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), GuiHandler)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(f"GUI запущено: {url}")
    print("Для остановки нажмите Ctrl+C")

    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
        server.server_close()


if __name__ == "__main__":
    main()
