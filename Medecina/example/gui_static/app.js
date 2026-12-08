(() => {
  const state = {
    dataset: "tenmin",
    params: {
      lead: "auto",
      r_source: "algo",
      dual_r: true,
      low_hz: 0.5,
      high_hz: 20.0,
      end_ratio: 0.30,
      back_ratio: 0.50,
      check_st_drop: false,
      auto_invert: true,
      force_invert: false,
    },
    summary: null,
    record: null,
    currentName: null,
    viewStart: 0,
    viewEnd: 8000,
    winData: null,
    winFetchId: 0,
    activeBeatIdx: 0,
    isDragging: false,
    dragStartX: 0,
    dragStartSample: 0,
    hoverX: null,
  };

  const els = {
    headerSubtitle: document.getElementById("header-subtitle"),
    presetBar: document.getElementById("preset-bar"),
    sidebarTitle: document.getElementById("sidebar-title"),
    recordList: document.getElementById("record-list"),
    kpi1Lbl: document.getElementById("kpi1-lbl"),
    kpi1Val: document.getElementById("kpi1-val"),
    kpi2Lbl: document.getElementById("kpi2-lbl"),
    kpi2Val: document.getElementById("kpi2-val"),
    kpi3Lbl: document.getElementById("kpi3-lbl"),
    kpi3Val: document.getElementById("kpi3-val"),
    kpi4Lbl: document.getElementById("kpi4-lbl"),
    kpi4Val: document.getElementById("kpi4-val"),
    recTitle: document.getElementById("rec-title"),
    recTag: document.getElementById("rec-tag"),
    recLeads: document.getElementById("rec-leads"),
    recRLead: document.getElementById("rec-rlead"),
    recInv: document.getElementById("rec-inv"),
    recNote: document.getElementById("rec-note"),
    ms1Lbl: document.getElementById("ms1-lbl"),
    ms1Val: document.getElementById("ms1-val"),
    ms2Lbl: document.getElementById("ms2-lbl"),
    ms2Val: document.getElementById("ms2-val"),
    ms3Lbl: document.getElementById("ms3-lbl"),
    ms3Val: document.getElementById("ms3-val"),
    ms4Lbl: document.getElementById("ms4-lbl"),
    ms4Val: document.getElementById("ms4-val"),
    ms5Lbl: document.getElementById("ms5-lbl"),
    ms5Val: document.getElementById("ms5-val"),
    beatCounter: document.getElementById("beat-counter"),
    beatsFilterBar: document.getElementById("beats-filter-bar"),
    chkOutliersOnly: document.getElementById("chk-outliers-only"),
    beatsCountHint: document.getElementById("beats-count-hint"),
    beatsThead: document.getElementById("beats-thead"),
    beatsTbody: document.getElementById("beats-tbody"),
    summaryThead: document.getElementById("summary-thead"),
    summaryTbody: document.getElementById("summary-tbody"),
    chartsTitle: document.getElementById("charts-title"),
    tabBtnSummary: document.getElementById("tab-btn-summary"),
    ecgCanvas: document.getElementById("ecg-canvas"),
    minimapCanvas: document.getElementById("minimap-canvas"),
    minimapTitle: document.getElementById("minimap-title"),
    minimapPos: document.getElementById("minimap-pos"),
    tooltip: document.getElementById("ecg-tooltip"),
    histPeak: document.getElementById("hist-peak-canvas"),
    histEnd: document.getElementById("hist-end-canvas"),
    chkGrid: document.getElementById("chk-ecg-grid"),
    chkWindow: document.getElementById("chk-window"),
    chkRef: document.getElementById("chk-ref"),
    lblChkRef: document.getElementById("lbl-chk-ref"),
    legRefP: document.getElementById("leg-refp"),
    legRefE: document.getElementById("leg-refe"),
    chkDeriv: document.getElementById("chk-deriv"),
    chkOtherLead: document.getElementById("chk-other-lead"),
    lblChkOther: document.getElementById("lbl-chk-other"),
    chkRaw: document.getElementById("chk-raw"),
    leadQuickGroup: document.getElementById("lead-quick-group"),
    rowRSource: document.getElementById("row-r-source"),
    paramLead: document.getElementById("param-lead"),
    paramRSource: document.getElementById("param-r-source"),
    paramAutoInvert: document.getElementById("param-auto-invert"),
    paramDualR: document.getElementById("param-dual-r"),
    paramStDrop: document.getElementById("param-st-drop"),
    paramLow: document.getElementById("param-low"),
    paramHigh: document.getElementById("param-high"),
    paramEndRatio: document.getElementById("param-end-ratio"),
    paramBackRatio: document.getElementById("param-back-ratio"),
    valLow: document.getElementById("val-low"),
    valHigh: document.getElementById("val-high"),
    valEndRatio: document.getElementById("val-end-ratio"),
    valBackRatio: document.getElementById("val-back-ratio"),
  };

  function qsParams(extra = {}) {
    const p = { dataset: state.dataset, ...state.params, ...extra };
    return new URLSearchParams(p).toString();
  }

  function fmtMeanStd(s) {
    if (!s || s.mean === null) return "—";
    const sign = s.mean > 0 ? "+" : "";
    return `${sign}${s.mean.toFixed(1)} ± ${s.std.toFixed(1)} мс`;
  }

  function errPill(val) {
    if (val === null || val === undefined) return `<span class="pill pill-bad">пропуск</span>`;
    const abs = Math.abs(val);
    const cls = abs <= 20 ? "pill-good" : abs <= 45 ? "pill-warn" : "pill-bad";
    const sign = val > 0 ? "+" : "";
    return `<span class="pill ${cls}">${sign}${val.toFixed(0)} мс</span>`;
  }

  function renderPresetBar() {
    if (state.dataset === "tenmin") {
      els.headerSubtitle.innerHTML = "Десятиминутки (Поли-Спектр, 1000 Гц, 3 отведения I / II / III · сравнение с <code>QRSTicks</code>)";
      els.presetBar.innerHTML = `
        <span class="presets-label">Режим:</span>
        <button class="preset-btn active" data-preset="tm-auto">Авто-отведение (Пан–Томпкинс)</button>
        <button class="preset-btn" data-preset="tm-device">Опорные QRSTicks (прибор)</button>
        <button class="preset-btn" data-preset="tm-lead2">Отведение II (стандарт)</button>
      `;
      els.lblChkRef.textContent = "QRSTicks прибора";
      els.legRefP.innerHTML = `<i class="line line-refp"></i> QRSTicks (прибор)`;
      els.legRefE.hidden = true;
      els.minimapTitle.textContent = "Вся запись (10 мин):";
      els.tabBtnSummary.textContent = "Динамика за 10 минут и сводка";
      els.chartsTitle.textContent = "Динамика ЧСС и интервалов зубца T за 10 минут (0–600 с) — клик переносит к моменту на ЭКГ";
      els.beatsFilterBar.style.display = "flex";
      els.rowRSource.style.display = "block";
      els.leadQuickGroup.querySelectorAll(".lead-btn").forEach(b => {
        b.style.display = "inline-block";
      });
    } else {
      els.headerSubtitle.innerHTML = "QT Database (PhysioNet, 250 Гц) · Сравнение алгоритма с разметкой кардиолога <code>q1c</code>";
      els.presetBar.innerHTML = `
        <span class="presets-label">Режим:</span>
        <button class="preset-btn" data-preset="qt-base">Базовый (1 отв.)</button>
        <button class="preset-btn active" data-preset="qt-imp">Улучшенный (2 отв. R + ST)</button>
        <button class="preset-btn" data-preset="qt-lead2">Отведение 2 (V1/D4)</button>
      `;
      els.lblChkRef.textContent = "Разметка врача";
      els.legRefP.innerHTML = `<i class="line line-refp"></i> T вершина (врач q1c)`;
      els.legRefE.hidden = false;
      els.minimapTitle.textContent = "Вся запись (15 мин):";
      els.tabBtnSummary.textContent = "Сводка по 13 записям и гистограммы";
      els.chartsTitle.textContent = "Распределение ошибок по всем 13 записям";
      els.beatsFilterBar.style.display = "none";
      els.rowRSource.style.display = "none";
      els.leadQuickGroup.querySelectorAll(".lead-btn").forEach(b => {
        b.style.display = (b.dataset.lead === "2" || b.dataset.lead === "auto") ? "none" : "inline-block";
      });
    }

    els.presetBar.querySelectorAll(".preset-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        els.presetBar.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const p = btn.dataset.preset;
        if (p === "tm-auto") applyParams({ lead: "auto", r_source: "algo", dual_r: true, check_st_drop: false });
        else if (p === "tm-device") applyParams({ lead: "auto", r_source: "device", dual_r: true, check_st_drop: false });
        else if (p === "tm-lead2") applyParams({ lead: "1", r_source: "algo", dual_r: true, check_st_drop: false });
        else if (p === "qt-base") applyParams({ lead: "0", dual_r: false, check_st_drop: false });
        else if (p === "qt-imp") applyParams({ lead: "0", dual_r: true, check_st_drop: true });
        else if (p === "qt-lead2") applyParams({ lead: "1", dual_r: true, check_st_drop: true });
      });
    });
  }

  function syncParamInputs() {
    els.paramLead.value = String(state.params.lead);
    els.paramRSource.value = state.params.r_source;
    els.paramAutoInvert.checked = !!state.params.auto_invert;
    els.paramDualR.checked = !!state.params.dual_r;
    els.paramStDrop.checked = !!state.params.check_st_drop;
    els.paramLow.value = String(state.params.low_hz);
    els.paramHigh.value = String(state.params.high_hz);
    els.paramEndRatio.value = String(state.params.end_ratio);
    els.paramBackRatio.value = String(state.params.back_ratio);
    els.valLow.textContent = `${Number(state.params.low_hz).toFixed(2).replace(/\.00$/, ".0")} Гц`;
    els.valHigh.textContent = `${Math.round(state.params.high_hz)} Гц`;
    els.valEndRatio.textContent = Number(state.params.end_ratio).toFixed(2);
    els.valBackRatio.textContent = Number(state.params.back_ratio).toFixed(2);
    els.leadQuickGroup.querySelectorAll(".lead-btn").forEach(b => {
      b.classList.toggle("active", b.dataset.lead === String(state.params.lead));
    });
    const invBtn = document.getElementById("btn-invert");
    if (invBtn) {
      invBtn.classList.toggle("active", !!state.params.force_invert);
      invBtn.style.display = state.dataset === "tenmin" ? "inline-block" : "none";
    }
  }

  async function loadSummary() {
    const resp = await fetch(`/api/summary?${qsParams()}`);
    state.summary = await resp.json();
    renderSummary();
  }

  function renderSummary() {
    const sum = state.summary;
    if (!sum) return;

    if (state.dataset === "tenmin") {
      const tot = sum.total;
      els.sidebarTitle.textContent = `Тесты (${sum.records.length})`;
      els.kpi1Lbl.textContent = "R vs прибор";
      els.kpi1Val.textContent = `${tot.r_match_pct.toFixed(1)}% (${tot.r_hits_dev}/${tot.r_dev_total})`;
      els.kpi2Lbl.textContent = "Найдено зубцов T";
      els.kpi2Val.textContent = `${tot.t_count}`;
      els.kpi3Lbl.textContent = "Стабильность R–T";
      els.kpi3Val.textContent = `${tot.mean_phys_ok.toFixed(1)}%`;
      els.kpi4Lbl.textContent = "Мед. IQR R–Tпик";
      els.kpi4Val.textContent = tot.med_iqr !== null ? `${tot.med_iqr.toFixed(0)} мс` : "—";

      els.recordList.innerHTML = `<div class="group-title">10-минутные записи (${sum.records.length})</div>` +
        sum.records.map(r => {
          const dot = r.r_match_pct >= 98 ? "status-good" : r.r_match_pct >= 92 ? "status-warn" : "status-bad";
          return `
            <button class="rec-card ${r.name === state.currentName ? "active" : ""}" data-name="${r.name}">
              <div class="rec-top">
                <span class="rec-name"><i class="status-dot ${dot}"></i>${r.display_name}</span>
                <span class="rec-sens">${r.r_match_pct}%</span>
              </div>
              <div class="rec-sub">
                <span class="rec-tag-mini">${r.tag}</span>
                <span>отв.${r.lead_name} · ${r.rt_med ?? "—"}мс</span>
              </div>
            </button>
          `;
        }).join("");

      els.summaryThead.innerHTML = `
        <tr>
          <th>Испытуемый</th>
          <th>Отв. T</th>
          <th>ЧСС</th>
          <th>R vs прибор</th>
          <th>Найдено T</th>
          <th>R–Tпик (IQR)</th>
          <th>R–Tконец (IQR)</th>
          <th>Ампл. T</th>
          <th>Оценка QTc</th>
        </tr>
      `;
      els.summaryTbody.innerHTML = sum.records.map(r => `
        <tr data-name="${r.name}" class="${r.name === state.currentName ? "active-row" : ""}">
          <td><strong>${r.display_name}</strong></td>
          <td>${r.lead_name}</td>
          <td>${r.hr}</td>
          <td>${r.r_hits_dev} из ${r.r_dev_total} (${r.r_match_pct}%)</td>
          <td>${r.t_count}</td>
          <td>${r.rt_med} мс (IQR ${r.rt_iqr})</td>
          <td>${r.rt_end_med} мс (IQR ${r.rt_end_iqr})</td>
          <td>${r.t_amp_med !== null ? `${r.t_amp_med > 0 ? "+" : ""}${r.t_amp_med.toFixed(3)} мВ` : "—"}</td>
          <td>${r.qtc_est_ms} мс</td>
        </tr>
      `).join("");
    } else {
      const tot = sum.total;
      els.sidebarTitle.textContent = `Записи (${sum.records.length})`;
      els.kpi1Lbl.textContent = "Чувствительность";
      els.kpi1Val.textContent = `${tot.sensitivity.toFixed(1)}% (${tot.t_hits}/${tot.t_ref})`;
      els.kpi2Lbl.textContent = "Вершина T (мед. |Δ|)";
      els.kpi2Val.textContent = tot.peak.med_abs !== null ? `${tot.peak.med_abs.toFixed(1)} мс` : "—";
      els.kpi3Lbl.textContent = "Конец T (мед. |Δ|)";
      els.kpi3Val.textContent = tot.end.med_abs !== null ? `${tot.end.med_abs.toFixed(1)} мс` : "—";
      els.kpi4Lbl.textContent = "Точность < 40 мс";
      els.kpi4Val.textContent = `${tot.peak.lt40.toFixed(0)}% / ${tot.end.lt40.toFixed(0)}%`;

      const typical = sum.records.filter(r => r.group === "typical");
      const hard = sum.records.filter(r => r.group === "hard");
      const statusCls = (row) => {
        if (row.t_hits < row.t_ref) return "status-bad";
        const med = row.peak.med_abs ?? 999;
        return med <= 15 ? "status-good" : med <= 40 ? "status-warn" : "status-bad";
      };
      const renderGroup = (title, items) => `
        <div class="group-title">${title}</div>
        ${items.map(r => `
          <button class="rec-card ${r.name === state.currentName ? "active" : ""}" data-name="${r.name}">
            <div class="rec-top">
              <span class="rec-name"><i class="status-dot ${statusCls(r)}"></i>${r.name}</span>
              <span class="rec-sens">${r.t_hits}/${r.t_ref}</span>
            </div>
            <div class="rec-sub">
              <span class="rec-tag-mini">${r.tag}</span>
              <span>${r.peak.mean !== null ? `${r.peak.mean > 0 ? "+" : ""}${r.peak.mean.toFixed(1)}±${r.peak.std.toFixed(0)}` : "—"}</span>
            </div>
          </button>
        `).join("")}
      `;
      els.recordList.innerHTML = renderGroup("Типичная морфология (8)", typical) + renderGroup("Сложные случаи (5)", hard);

      els.summaryThead.innerHTML = `
        <tr>
          <th>Запись</th>
          <th>Отведения</th>
          <th>ЧСС</th>
          <th>Всего T</th>
          <th>Найдено R</th>
          <th>Найдено T</th>
          <th>Вершина T, мс</th>
          <th>Конец T, мс</th>
        </tr>
      `;
      els.summaryTbody.innerHTML = sum.records.map(r => `
        <tr data-name="${r.name}" class="${r.name === state.currentName ? "active-row" : ""}">
          <td><strong>${r.name}</strong> <span class="rec-tag-mini">${r.tag}</span></td>
          <td>${r.sig_names.join(" / ")}</td>
          <td>${r.hr}</td>
          <td>${r.t_count}</td>
          <td>${r.r_hits} из ${r.r_ref}</td>
          <td>${r.t_hits} из ${r.t_ref}</td>
          <td>${fmtMeanStd(r.peak)}</td>
          <td>${fmtMeanStd(r.end)}</td>
        </tr>
      `).join("");
    }

    els.recordList.querySelectorAll(".rec-card").forEach(btn => {
      btn.addEventListener("click", () => selectRecord(btn.dataset.name));
    });
    els.summaryTbody.querySelectorAll("tr").forEach(tr => {
      tr.addEventListener("click", () => selectRecord(tr.dataset.name));
    });

    if (state.dataset === "qtdb") drawBottomCharts();
  }

  async function selectRecord(name, keepView = false) {
    state.currentName = name;
    document.querySelectorAll(".rec-card").forEach(el => {
      el.classList.toggle("active", el.dataset.name === name);
    });
    document.querySelectorAll("#summary-tbody tr").forEach(el => {
      el.classList.toggle("active-row", el.dataset.name === name);
    });

    const resp = await fetch(`/api/record?${qsParams({ name })}`);
    const rec = await resp.json();
    state.record = rec;

    els.recTitle.textContent = rec.display_name || rec.name;
    els.recTag.textContent = rec.tag || "";
    els.recLeads.textContent = `T: отв. ${rec.sig_names[rec.lead] || "ch" + rec.lead}`;
    els.recInv.hidden = !(state.dataset === "tenmin" && rec.inverted);
    if (state.dataset === "tenmin") {
      const rSrcTxt = rec.r_source === "device" ? "QRSTicks прибора" : `отв. ${rec.sig_names[rec.r_lead]}`;
      els.recRLead.textContent = `R: ${rSrcTxt} · ${rec.fs} Гц`;
      els.recNote.textContent = rec.note;
      els.ms1Lbl.textContent = "ЧСС";
      els.ms1Val.textContent = `${rec.hr.toFixed(0)} уд/мин`;
      els.ms2Lbl.textContent = "R vs прибор";
      els.ms2Val.textContent = `${rec.r_hits_dev} из ${rec.r_dev_total} (${rec.r_match_pct}%)`;
      els.ms3Lbl.textContent = "R–Tпик (IQR)";
      els.ms3Val.textContent = `${rec.rt_med} мс (IQR ${rec.rt_iqr})`;
      els.ms4Lbl.textContent = "R–Tконец (IQR)";
      els.ms4Val.textContent = `${rec.rt_end_med} мс (IQR ${rec.rt_end_iqr})`;
      els.ms5Lbl.textContent = "Ампл. T / QTc";
      const sign = rec.t_amp_med > 0 ? "+" : "";
      els.ms5Val.textContent = `${sign}${rec.t_amp_med.toFixed(3)} мВ · ${rec.qtc_est_ms} мс`;
    } else {
      els.recRLead.textContent = `R: ${rec.sig_names[rec.r_lead]} (SNR ${rec.qrs_snr[rec.r_lead]})`;
      els.recNote.textContent = rec.note;
      els.ms1Lbl.textContent = "ЧСС";
      els.ms1Val.textContent = `${rec.hr.toFixed(0)} уд/мин`;
      els.ms2Lbl.textContent = "Найдено R";
      els.ms2Val.textContent = `${rec.r_hits} из ${rec.r_ref_total}`;
      els.ms3Lbl.textContent = "Найдено T";
      els.ms3Val.textContent = `${rec.t_hits} из ${rec.t_ref_total}`;
      els.ms4Lbl.textContent = "Вершина T, мс";
      els.ms4Val.textContent = fmtMeanStd(rec.peak_stats);
      els.ms5Lbl.textContent = "Конец T, мс";
      els.ms5Val.textContent = fmtMeanStd(rec.end_stats);
    }

    renderBeatsTable();
    drawBottomCharts();

    if (!keepView) {
      const half = Math.round(4 * rec.fs);
      const mid = rec.default_center || Math.round(rec.n_samples / 2);
      state.winData = null;
      setViewWindow(mid - half, mid + half);
      const listLen = state.dataset === "tenmin" ? rec.beats.length : rec.beats_ref.length;
      state.activeBeatIdx = Math.floor(listLen / 2);
      updateBeatCounter();
    } else {
      state.winData = null;
      await fetchWindow();
    }
    drawMinimap();
  }

  function renderBeatsTable() {
    const rec = state.record;
    if (!rec) return;

    if (state.dataset === "tenmin") {
      const onlyOut = els.chkOutliersOnly.checked;
      const rows = onlyOut ? rec.beats.filter(b => b.is_outlier) : rec.beats;
      els.beatsCountHint.textContent = `Показано ударов: ${rows.length} из ${rec.beats.length}`;
      els.beatsThead.innerHTML = `
        <tr>
          <th>#</th>
          <th>Время R, с</th>
          <th>RR, мс</th>
          <th>R–Tпик, мс</th>
          <th>R–Tконец, мс</th>
          <th>Спуск T, мс</th>
          <th>Ампл. T, мВ</th>
          <th>Форма T</th>
          <th>QRSTicks</th>
        </tr>
      `;
      els.beatsTbody.innerHTML = rows.map(b => {
        const pol = b.polarity === 1 ? "положит. (+)" : "отрицат. (−)";
        const rtCls = (b.rt_ms >= 120 && b.rt_ms <= 380) ? "pill-good" : "pill-bad";
        const devPill = b.dev_match
          ? `<span class="pill pill-good">совпал</span>`
          : `<span class="pill pill-warn">нет в XML</span>`;
        return `
          <tr data-beat="${b.idx - 1}" class="${b.idx - 1 === state.activeBeatIdx ? "active-row" : ""}">
            <td>${b.idx}</td>
            <td>${b.t_sec.toFixed(3)}</td>
            <td>${b.rr_ms !== null ? b.rr_ms.toFixed(0) : "—"}</td>
            <td><span class="pill ${rtCls}">${b.rt_ms.toFixed(0)}</span></td>
            <td>${b.rt_end_ms.toFixed(0)}</td>
            <td>${b.fall_ms.toFixed(0)}</td>
            <td>${b.t_amp_mv > 0 ? "+" : ""}${b.t_amp_mv.toFixed(3)}</td>
            <td>${pol}</td>
            <td>${devPill}</td>
          </tr>
        `;
      }).join("");
    } else {
      els.beatsThead.innerHTML = `
        <tr>
          <th>#</th>
          <th>Время R, с</th>
          <th>T вершина (алг / врач)</th>
          <th>Ошибка вершины, мс</th>
          <th>T конец (алг / врач)</th>
          <th>Ошибка конца, мс</th>
          <th>Форма T</th>
        </tr>
      `;
      els.beatsTbody.innerHTML = rec.beats_ref.map((b, i) => {
        const rSec = b.ref_r !== null ? (b.ref_r / rec.fs).toFixed(3) : "—";
        const tpText = `${b.det_peak !== null ? (b.det_peak / rec.fs).toFixed(3) : "—"} / ${(b.ref_peak / rec.fs).toFixed(3)}`;
        const teText = `${b.det_end !== null ? (b.det_end / rec.fs).toFixed(3) : "—"} / ${b.ref_end !== null ? (b.ref_end / rec.fs).toFixed(3) : "—"}`;
        const pol = b.polarity === 1 ? "положит. (+)" : b.polarity === -1 ? "отрицат. (−)" : "—";
        return `
          <tr data-beat="${i}" class="${i === state.activeBeatIdx ? "active-row" : ""}">
            <td>${b.idx}</td>
            <td>${rSec}</td>
            <td>${tpText}</td>
            <td>${errPill(b.err_peak_ms)}</td>
            <td>${teText}</td>
            <td>${errPill(b.err_end_ms)}</td>
            <td>${pol}</td>
          </tr>
        `;
      }).join("");
    }

    els.beatsTbody.querySelectorAll("tr").forEach(tr => {
      tr.addEventListener("click", () => jumpToBeat(Number(tr.dataset.beat), true));
    });
  }

  function updateBeatCounter() {
    const rec = state.record;
    if (!rec) return;
    const n = state.dataset === "tenmin" ? rec.beats.length : rec.beats_ref.length;
    els.beatCounter.textContent = n ? `Удар ${state.activeBeatIdx + 1} / ${n}` : "Удары —";
    els.beatsTbody.querySelectorAll("tr").forEach(tr => {
      tr.classList.toggle("active-row", Number(tr.dataset.beat) === state.activeBeatIdx);
    });
  }

  function jumpToBeat(idx, zoomSingle = false) {
    const rec = state.record;
    if (!rec) return;
    const list = state.dataset === "tenmin" ? rec.beats : rec.beats_ref;
    if (!list.length) return;
    state.activeBeatIdx = Math.max(0, Math.min(list.length - 1, idx));
    updateBeatCounter();
    const b = list[state.activeBeatIdx];
    const center = state.dataset === "tenmin" ? b.r : (b.ref_r || b.ref_peak);
    const span = zoomSingle ? Math.round(1.6 * rec.fs) : (state.viewEnd - state.viewStart);
    const half = Math.round(span / 2);
    setViewWindow(center - half + Math.round(0.15 * rec.fs), center + half + Math.round(0.15 * rec.fs));
  }

  function setViewWindow(a, b) {
    const rec = state.record;
    if (!rec) return;
    const minSpan = Math.round(0.6 * rec.fs);
    const maxSpan = Math.round(30 * rec.fs);
    let span = Math.max(minSpan, Math.min(maxSpan, Math.round(b - a)));
    let start = Math.max(0, Math.round(a));
    let end = start + span;
    if (end > rec.n_samples) {
      end = rec.n_samples;
      start = Math.max(0, end - span);
    }
    state.viewStart = start;
    state.viewEnd = end;
    els.minimapPos.textContent = `${(start / rec.fs).toFixed(1)} – ${(end / rec.fs).toFixed(1)} с (окно ${(span / rec.fs).toFixed(1)} с)`;
    drawMinimap();
    fetchWindow();
  }

  async function fetchWindow() {
    const rec = state.record;
    if (!rec) return;
    const a = state.viewStart;
    const b = state.viewEnd;
    if (
      state.winData &&
      state.winData.dataset === state.dataset &&
      state.winData.name === rec.name &&
      state.winData.lead === rec.lead &&
      a >= state.winData.a &&
      b <= state.winData.b
    ) {
      drawEcg();
      return;
    }

    const pad = Math.round((b - a) * 0.5);
    const reqA = Math.max(0, a - pad);
    const reqB = Math.min(rec.n_samples, b + pad);
    const fid = ++state.winFetchId;

    const resp = await fetch(`/api/window?${qsParams({ name: rec.name, a: reqA, b: reqB })}`);
    const data = await resp.json();
    if (fid !== state.winFetchId) return;
    state.winData = { ...data, dataset: state.dataset, name: rec.name, lead: rec.lead };
    if (data.other_name) {
      els.lblChkOther.textContent = `Отв. ${data.other_name}`;
    }
    drawEcg();
  }

  function prepCanvas(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(100, Math.round(rect.width * dpr));
    const h = Math.max(40, Math.round(rect.height * dpr));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, W: rect.width, H: rect.height };
  }

  function drawEcg() {
    const rec = state.record;
    const win = state.winData;
    const { ctx, W, H } = prepCanvas(els.ecgCanvas);
    ctx.clearRect(0, 0, W, H);
    if (!rec || !win) return;

    const fs = rec.fs;
    const a = state.viewStart;
    const b = state.viewEnd;
    const i0 = Math.max(0, a - win.a);
    const i1 = Math.min(win.filtered.length, b - win.a);
    if (i1 <= i0 + 2) return;

    const showDeriv = els.chkDeriv.checked;
    const padL = 52;
    const padR = 16;
    const padT = 16;
    const padB = 24;
    const plotW = W - padL - padR;
    const topH = showDeriv ? Math.round((H - padT - padB) * 0.66) : (H - padT - padB);
    const gapH = showDeriv ? 18 : 0;
    const botY = padT + topH + gapH;
    const botH = showDeriv ? (H - padB - botY) : 0;

    const slice = win.filtered.slice(i0, i1);
    let ymin = Infinity, ymax = -Infinity;
    for (let k = 0; k < slice.length; k++) {
      if (slice[k] < ymin) ymin = slice[k];
      if (slice[k] > ymax) ymax = slice[k];
    }
    if (els.chkOtherLead.checked) {
      const o = win.other_lead.slice(i0, i1);
      for (let k = 0; k < o.length; k++) {
        if (o[k] < ymin) ymin = o[k];
        if (o[k] > ymax) ymax = o[k];
      }
    }
    const yr = Math.max(0.4, ymax - ymin);
    ymin -= yr * 0.14;
    ymax += yr * 0.16;

    const xToPx = (samp) => padL + ((samp - a) / (b - a)) * plotW;
    const yToPx = (val) => padT + (1 - (val - ymin) / (ymax - ymin)) * topH;

    // Миллиметровка ЭКГ
    ctx.fillStyle = els.chkGrid.checked ? "#fff9f9" : "#ffffff";
    ctx.fillRect(padL, padT, plotW, topH);

    if (els.chkGrid.checked) {
      const dur = (b - a) / fs;
      if (dur <= 6.5) {
        ctx.strokeStyle = "rgba(239, 68, 68, 0.11)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        const tStart = Math.floor((a / fs) / 0.04) * 0.04;
        for (let t = tStart; t <= b / fs; t += 0.04) {
          const px = Math.round(xToPx(t * fs)) + 0.5;
          if (px >= padL && px <= padL + plotW) {
            ctx.moveTo(px, padT);
            ctx.lineTo(px, padT + topH);
          }
        }
        const yMinG = Math.floor(ymin / 0.1) * 0.1;
        for (let yv = yMinG; yv <= ymax; yv += 0.1) {
          const py = Math.round(yToPx(yv)) + 0.5;
          if (py >= padT && py <= padT + topH) {
            ctx.moveTo(padL, py);
            ctx.lineTo(padL + plotW, py);
          }
        }
        ctx.stroke();
      }
      ctx.strokeStyle = "rgba(220, 38, 38, 0.23)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      const tMaj = Math.floor((a / fs) / 0.2) * 0.2;
      for (let t = tMaj; t <= b / fs; t += 0.2) {
        const px = Math.round(xToPx(t * fs)) + 0.5;
        if (px >= padL && px <= padL + plotW) {
          ctx.moveTo(px, padT);
          ctx.lineTo(px, padT + topH);
        }
      }
      const yMaj = Math.floor(ymin / 0.5) * 0.5;
      for (let yv = yMaj; yv <= ymax; yv += 0.5) {
        const py = Math.round(yToPx(yv)) + 0.5;
        if (py >= padT && py <= padT + topH) {
          ctx.moveTo(padL, py);
          ctx.lineTo(padL + plotW, py);
        }
      }
      ctx.stroke();
    }

    if (0 >= ymin && 0 <= ymax) {
      ctx.strokeStyle = "rgba(100, 116, 139, 0.35)";
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(padL, yToPx(0));
      ctx.lineTo(padL + plotW, yToPx(0));
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Окна поиска T
    if (els.chkWindow.checked && rec.beat_details) {
      ctx.fillStyle = "rgba(14, 165, 233, 0.12)";
      ctx.strokeStyle = "rgba(14, 165, 233, 0.30)";
      ctx.lineWidth = 1;
      for (const bd of rec.beat_details) {
        if (bd.win_stop < a || bd.win_start > b) continue;
        const x1 = Math.max(padL, xToPx(bd.win_start));
        const x2 = Math.min(padL + plotW, xToPx(bd.win_stop));
        if (x2 > x1) {
          ctx.fillRect(x1, padT, x2 - x1, topH);
          ctx.strokeRect(x1, padT, x2 - x1, topH);
        }
      }
    }

    ctx.save();
    ctx.beginPath();
    ctx.rect(padL, padT, plotW, topH);
    ctx.clip();

    if (els.chkRaw.checked) {
      ctx.strokeStyle = "rgba(148, 163, 184, 0.7)";
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      for (let k = i0; k < i1; k++) {
        const px = xToPx(win.a + k);
        const py = yToPx(win.raw[k]);
        if (k === i0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
    }

    if (els.chkOtherLead.checked) {
      ctx.strokeStyle = "rgba(14, 116, 144, 0.55)";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      for (let k = i0; k < i1; k++) {
        const px = xToPx(win.a + k);
        const py = yToPx(win.other_lead[k]);
        if (k === i0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
    }

    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 1.75;
    ctx.beginPath();
    for (let k = i0; k < i1; k++) {
      const px = xToPx(win.a + k);
      const py = yToPx(win.filtered[k]);
      if (k === i0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // Опорная разметка (QRSTicks для десятиминуток, либо q1c для QTDB)
    if (els.chkRef.checked) {
      ctx.lineWidth = 1.4;
      ctx.strokeStyle = "#16a34a";
      ctx.setLineDash([5, 4]);
      const greenPts = state.dataset === "tenmin" ? (rec.qrs_ticks || []) : (rec.ref_peak || []);
      ctx.beginPath();
      for (const p of greenPts) {
        if (p < a || p > b) continue;
        const px = xToPx(p);
        ctx.moveTo(px, padT);
        ctx.lineTo(px, padT + topH);
      }
      ctx.stroke();

      if (state.dataset === "qtdb") {
        ctx.strokeStyle = "#ea580c";
        ctx.setLineDash([2, 3]);
        ctx.beginPath();
        for (const p of rec.ref_end) {
          if (p < a || p > b) continue;
          const px = xToPx(p);
          ctx.moveTo(px, padT);
          ctx.lineTo(px, padT + topH);
        }
        ctx.stroke();
      }
      ctx.setLineDash([]);
    }

    const getVal = (samp) => {
      const idx = samp - win.a;
      return idx >= 0 && idx < win.filtered.length ? win.filtered[idx] : 0;
    };

    ctx.fillStyle = "#2563eb";
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1.2;
    for (const rp of rec.r) {
      if (rp < a || rp > b) continue;
      const px = xToPx(rp);
      const py = yToPx(getVal(rp));
      ctx.beginPath();
      ctx.arc(px, py, 4.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    ctx.fillStyle = "#dc2626";
    for (const tp of rec.t_peak) {
      if (tp < a || tp > b) continue;
      const px = xToPx(tp);
      const py = yToPx(getVal(tp));
      ctx.beginPath();
      ctx.moveTo(px, py - 7);
      ctx.lineTo(px - 5.5, py + 4);
      ctx.lineTo(px + 5.5, py + 4);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }

    ctx.fillStyle = "#9333ea";
    for (const te of rec.t_end) {
      if (te < a || te > b) continue;
      const px = xToPx(te);
      const py = yToPx(getVal(te));
      ctx.fillRect(px - 4, py - 4, 8, 8);
      ctx.strokeRect(px - 4, py - 4, 8, 8);
    }

    // Бейджи на ударах при крупном зуме (<= 4.5 с)
    if ((b - a) / fs <= 4.5) {
      ctx.font = "600 10.5px -apple-system, sans-serif";
      ctx.textAlign = "left";
      if (state.dataset === "tenmin") {
        for (const bd of rec.beat_details) {
          if (bd.t_peak < a || bd.t_peak > b) continue;
          const px = xToPx(bd.win_start);
          const txt = `R–T ${Math.round(bd.rt_ms)} / ${Math.round(bd.rt_end_ms)} мс`;
          const tw = ctx.measureText(txt).width + 10;
          const bx = Math.max(padL + 2, Math.min(padL + plotW - tw - 2, px + 2));
          ctx.fillStyle = (bd.rt_ms >= 120 && bd.rt_ms <= 380) ? "rgba(2,132,199,0.9)" : "rgba(220,38,38,0.9)";
          ctx.fillRect(bx, padT + 6, tw, 16);
          ctx.fillStyle = "#fff";
          ctx.fillText(txt, bx + 5, padT + 17.5);
        }
      } else if (els.chkRef.checked) {
        for (const br of rec.beats_ref) {
          if (br.ref_peak < a || br.ref_peak > b || br.err_peak_ms === null) continue;
          const px = xToPx(br.ref_peak);
          const s = br.err_peak_ms > 0 ? `+${br.err_peak_ms.toFixed(0)}` : `${br.err_peak_ms.toFixed(0)}`;
          const txt = `ΔT ${s} мс`;
          const tw = ctx.measureText(txt).width + 10;
          const bx = Math.max(padL + 2, Math.min(padL + plotW - tw - 2, px + 4));
          ctx.fillStyle = Math.abs(br.err_peak_ms) <= 25 ? "rgba(22,163,74,0.9)" : "rgba(220,38,38,0.9)";
          ctx.fillRect(bx, padT + 6, tw, 16);
          ctx.fillStyle = "#fff";
          ctx.fillText(txt, bx + 5, padT + 17.5);
        }
      }
    }

    ctx.restore();

    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 1;
    ctx.strokeRect(padL, padT, plotW, topH);

    ctx.fillStyle = "#64748b";
    ctx.font = "11px ui-monospace, monospace";
    ctx.textAlign = "right";
    const yStep = yr > 1.5 ? 0.5 : 0.2;
    for (let yv = Math.ceil(ymin / yStep) * yStep; yv <= ymax; yv += yStep) {
      const py = yToPx(yv);
      if (py >= padT + 8 && py <= padT + topH - 6) {
        ctx.fillText(yv.toFixed(1), padL - 6, py + 3);
      }
    }
    ctx.save();
    ctx.translate(14, padT + topH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText("мВ", 0, 0);
    ctx.restore();

    if (showDeriv && botH > 20) {
      const dSlice = win.dx.slice(i0, i1);
      let dmin = Infinity, dmax = -Infinity;
      for (let k = 0; k < dSlice.length; k++) {
        if (dSlice[k] < dmin) dmin = dSlice[k];
        if (dSlice[k] > dmax) dmax = dSlice[k];
      }
      const dr = Math.max(0.5, dmax - dmin);
      dmin -= dr * 0.12;
      dmax += dr * 0.12;
      const dToPx = (v) => botY + (1 - (v - dmin) / (dmax - dmin)) * botH;

      ctx.fillStyle = "#f8fafc";
      ctx.fillRect(padL, botY, plotW, botH);
      if (0 >= dmin && 0 <= dmax) {
        ctx.strokeStyle = "rgba(100, 116, 139, 0.35)";
        ctx.beginPath();
        ctx.moveTo(padL, dToPx(0));
        ctx.lineTo(padL + plotW, dToPx(0));
        ctx.stroke();
      }

      ctx.save();
      ctx.beginPath();
      ctx.rect(padL, botY, plotW, botH);
      ctx.clip();

      ctx.strokeStyle = "rgba(147, 51, 234, 0.45)";
      ctx.setLineDash([4, 3]);
      ctx.lineWidth = 1;
      for (const bd of rec.beat_details) {
        if (bd.t_end < a || bd.win_start > b) continue;
        const thrVal = state.params.end_ratio * Math.abs(bd.max_slope);
        const x1 = Math.max(padL, xToPx(bd.slope_idx));
        const x2 = Math.min(padL + plotW, xToPx(bd.t_end + Math.round(0.04 * fs)));
        ctx.beginPath();
        ctx.moveTo(x1, dToPx(thrVal));
        ctx.lineTo(x2, dToPx(thrVal));
        ctx.moveTo(x1, dToPx(-thrVal));
        ctx.lineTo(x2, dToPx(-thrVal));
        ctx.stroke();
      }
      ctx.setLineDash([]);

      ctx.strokeStyle = "#0369a1";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      for (let k = i0; k < i1; k++) {
        const px = xToPx(win.a + k);
        const py = dToPx(win.dx[k]);
        if (k === i0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();

      for (const bd of rec.beat_details) {
        if (bd.slope_idx >= a && bd.slope_idx <= b) {
          const idx = bd.slope_idx - win.a;
          if (idx >= 0 && idx < win.dx.length) {
            ctx.fillStyle = "#ea580c";
            ctx.beginPath();
            ctx.arc(xToPx(bd.slope_idx), dToPx(win.dx[idx]), 3.5, 0, Math.PI * 2);
            ctx.fill();
          }
        }
        if (bd.t_end >= a && bd.t_end <= b) {
          const idx = bd.t_end - win.a;
          if (idx >= 0 && idx < win.dx.length) {
            ctx.fillStyle = "#9333ea";
            ctx.fillRect(xToPx(bd.t_end) - 3, dToPx(win.dx[idx]) - 3, 6, 6);
          }
        }
      }
      ctx.restore();

      ctx.strokeStyle = "#cbd5e1";
      ctx.strokeRect(padL, botY, plotW, botH);
      ctx.fillStyle = "#475569";
      ctx.font = "11px -apple-system, sans-serif";
      ctx.textAlign = "left";
      ctx.fillText(`dx/dt (мВ/с, сглаж. 10 Гц) · оранжевый круг: макс. склон m · пунктир: порог ${Math.round(state.params.end_ratio * 100)}% для конца T`, padL + 6, botY + 13);
    }

    const axisY = showDeriv ? botY + botH : padT + topH;
    const dur = (b - a) / fs;
    const tickStep = dur <= 2.5 ? 0.2 : dur <= 6 ? 0.5 : dur <= 14 ? 1.0 : 2.0;
    ctx.fillStyle = "#475569";
    ctx.font = "11px ui-monospace, monospace";
    ctx.textAlign = "center";
    for (let t = Math.ceil((a / fs) / tickStep) * tickStep; t <= b / fs; t += tickStep) {
      const px = xToPx(t * fs);
      if (px >= padL + 15 && px <= padL + plotW - 15) {
        ctx.fillText(`${t.toFixed(1)} с`, px, axisY + 15);
      }
    }

    if (state.hoverX !== null && state.hoverX >= padL && state.hoverX <= padL + plotW) {
      ctx.strokeStyle = "rgba(15, 23, 42, 0.28)";
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(state.hoverX, padT);
      ctx.lineTo(state.hoverX, axisY);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  function drawMinimap() {
    const rec = state.record;
    const { ctx, W, H } = prepCanvas(els.minimapCanvas);
    ctx.clearRect(0, 0, W, H);
    if (!rec || !rec.minimap) return;

    const { mins, maxs } = rec.minimap;
    let gmin = Infinity, gmax = -Infinity;
    for (let i = 0; i < mins.length; i++) {
      if (mins[i] < gmin) gmin = mins[i];
      if (maxs[i] > gmax) gmax = maxs[i];
    }
    const gr = Math.max(0.5, gmax - gmin);

    if (state.dataset === "qtdb" && rec.ref_span && rec.ref_span[1] > rec.ref_span[0]) {
      const rx1 = (rec.ref_span[0] / rec.n_samples) * W;
      const rx2 = (rec.ref_span[1] / rec.n_samples) * W;
      ctx.fillStyle = "rgba(22, 163, 74, 0.14)";
      ctx.fillRect(rx1, 0, Math.max(4, rx2 - rx1), H);
    }

    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i < mins.length; i++) {
      const x = (i / mins.length) * W;
      const y1 = H - ((mins[i] - gmin) / gr) * (H - 6) - 3;
      const y2 = H - ((maxs[i] - gmin) / gr) * (H - 6) - 3;
      ctx.moveTo(x, y1);
      ctx.lineTo(x, y2);
    }
    ctx.stroke();

    const vx1 = (state.viewStart / rec.n_samples) * W;
    const vx2 = (state.viewEnd / rec.n_samples) * W;
    ctx.fillStyle = "rgba(2, 132, 199, 0.22)";
    ctx.strokeStyle = "#0284c7";
    ctx.lineWidth = 1.5;
    ctx.fillRect(vx1, 1, Math.max(6, vx2 - vx1), H - 2);
    ctx.strokeRect(vx1, 1, Math.max(6, vx2 - vx1), H - 2);
  }

  function drawTrend(canvas, times, seriesList, title, yLabel, yMin, yMax) {
    const { ctx, W, H } = prepCanvas(canvas);
    ctx.clearRect(0, 0, W, H);
    const padL = 42, padR = 24, padT = 26, padB = 22;
    const pw = W - padL - padR;
    const ph = H - padT - padB;

    ctx.fillStyle = "#0f172a";
    ctx.font = "600 11.5px -apple-system, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(title, padL, 15);

    if (!times || !times.length) return;
    const maxT = Math.max(600, times[times.length - 1]);

    // Grid
    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i <= 4; i++) {
      const py = padT + (i / 4) * ph;
      ctx.moveTo(padL, py);
      ctx.lineTo(padL + pw, py);
    }
    ctx.stroke();

    ctx.fillStyle = "#64748b";
    ctx.font = "10.5px ui-monospace, monospace";
    ctx.textAlign = "right";
    for (let i = 0; i <= 4; i++) {
      const val = yMax - (i / 4) * (yMax - yMin);
      ctx.fillText(String(Math.round(val)), padL - 6, padT + (i / 4) * ph + 3);
    }

    for (const s of seriesList) {
      ctx.fillStyle = s.color;
      for (let i = 0; i < times.length; i++) {
        const v = s.values[i];
        if (v === null || v === undefined) continue;
        const x = padL + (times[i] / maxT) * pw;
        const y = padT + (1 - Math.max(0, Math.min(1, (v - yMin) / (yMax - yMin)))) * ph;
        ctx.fillRect(x - 1.5, y - 1.5, 3, 3);
      }
    }

    // Legend
    let lx = W - padR;
    ctx.font = "11px -apple-system, sans-serif";
    ctx.textAlign = "right";
    for (let i = seriesList.length - 1; i >= 0; i--) {
      const s = seriesList[i];
      ctx.fillStyle = s.color;
      ctx.fillText("● " + s.label, lx, 15);
      lx -= ctx.measureText("● " + s.label).width + 12;
    }

    ctx.textAlign = "center";
    ctx.fillStyle = "#64748b";
    ctx.font = "10.5px ui-monospace, monospace";
    for (let t = 0; t <= 600; t += 120) {
      const tx = padL + (t / maxT) * pw;
      ctx.fillText(`${t} с`, tx, padT + ph + 14);
    }
  }

  function drawHistogram(canvas, values, title, color) {
    const { ctx, W, H } = prepCanvas(canvas);
    ctx.clearRect(0, 0, W, H);
    const padL = 36, padR = 12, padT = 22, padB = 22;
    const pw = W - padL - padR;
    const ph = H - padT - padB;
    ctx.fillStyle = "#0f172a";
    ctx.font = "600 12px -apple-system, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(title, padL, 14);
    if (!values || !values.length) return;

    const minV = -150, maxV = 150, bins = 30;
    const binW = (maxV - minV) / bins;
    const counts = new Array(bins).fill(0);
    for (const v of values) {
      const idx = Math.max(0, Math.min(bins - 1, Math.floor((v - minV) / binW)));
      counts[idx]++;
    }
    const maxC = Math.max(1, ...counts);
    const xZero = padL + ((0 - minV) / (maxV - minV)) * pw;
    ctx.strokeStyle = "rgba(15, 23, 42, 0.3)";
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(xZero, padT);
    ctx.lineTo(xZero, padT + ph);
    ctx.stroke();
    ctx.setLineDash([]);

    for (let i = 0; i < bins; i++) {
      const bh = (counts[i] / maxC) * ph;
      ctx.fillStyle = color;
      ctx.fillRect(padL + (i / bins) * pw, padT + ph - bh, Math.max(1, pw / bins - 1), bh);
    }
    ctx.strokeStyle = "#cbd5e1";
    ctx.beginPath();
    ctx.moveTo(padL, padT + ph);
    ctx.lineTo(padL + pw, padT + ph);
    ctx.stroke();

    ctx.fillStyle = "#64748b";
    ctx.font = "10.5px ui-monospace, monospace";
    ctx.textAlign = "center";
    for (const tick of [-150, -100, -50, 0, 50, 100, 150]) {
      ctx.fillText(String(tick), padL + ((tick - minV) / (maxV - minV)) * pw, padT + ph + 14);
    }
  }

  function drawBottomCharts() {
    if (state.dataset === "tenmin") {
      const rec = state.record;
      if (!rec || !rec.trends) return;
      drawTrend(
        els.histPeak,
        rec.trends.t,
        [{ values: rec.trends.hr, color: "#0284c7", label: "ЧСС (уд/мин)" }],
        `${rec.display_name}: ЧСС за 10 минут`,
        "уд/мин",
        45,
        155
      );
      drawTrend(
        els.histEnd,
        rec.trends.t,
        [
          { values: rec.trends.rt, color: "#dc2626", label: "R–Tпик (мс)" },
          { values: rec.trends.rte, color: "#9333ea", label: "R–Tконец (мс)" },
        ],
        "Интервалы R–T (0–600 с)",
        "мс",
        120,
        420
      );
    } else if (state.summary && state.summary.total.peak_errors) {
      drawHistogram(els.histPeak, state.summary.total.peak_errors, "Ошибка вершины T (алгоритм − врач), мс", "rgba(220, 38, 38, 0.78)");
      drawHistogram(els.histEnd, state.summary.total.end_errors, "Ошибка конца T (алгоритм − врач), мс", "rgba(147, 51, 234, 0.75)");
    }
  }

  // Клик по графикам трендов за 10 минут переносит ЭКГ на нужное время!
  [els.histPeak, els.histEnd].forEach(c => {
    c.addEventListener("click", (e) => {
      if (state.dataset !== "tenmin" || !state.record) return;
      const rect = c.getBoundingClientRect();
      const frac = Math.max(0, Math.min(1, (e.clientX - rect.left - 42) / (rect.width - 56)));
      const samp = Math.round(frac * state.record.n_samples);
      const half = Math.round((state.viewEnd - state.viewStart) / 2);
      setViewWindow(samp - half, samp + half);
    });
  });

  // Pan & Zoom & Tooltip
  els.ecgCanvas.addEventListener("mousedown", (e) => {
    state.isDragging = true;
    state.dragStartX = e.clientX;
    state.dragStartSample = state.viewStart;
  });
  window.addEventListener("mouseup", () => { state.isDragging = false; });
  window.addEventListener("mousemove", (e) => {
    const rec = state.record;
    if (!rec || !state.isDragging) return;
    const rect = els.ecgCanvas.getBoundingClientRect();
    const plotW = Math.max(50, rect.width - 68);
    const dxPx = e.clientX - state.dragStartX;
    const span = state.viewEnd - state.viewStart;
    const deltaSamp = Math.round((-dxPx / plotW) * span);
    setViewWindow(state.dragStartSample + deltaSamp, state.dragStartSample + deltaSamp + span);
  });

  els.ecgCanvas.addEventListener("mousemove", (e) => {
    const rec = state.record;
    const win = state.winData;
    if (!rec || !win) return;
    const rect = els.ecgCanvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const padL = 52, padR = 16;
    const plotW = rect.width - padL - padR;
    if (x < padL || x > padL + plotW) {
      state.hoverX = null;
      els.tooltip.hidden = true;
      drawEcg();
      return;
    }
    state.hoverX = x;
    const frac = (x - padL) / plotW;
    const samp = Math.round(state.viewStart + frac * (state.viewEnd - state.viewStart));
    const idx = samp - win.a;
    const val = idx >= 0 && idx < win.filtered.length ? win.filtered[idx] : 0;
    const dval = idx >= 0 && idx < win.dx.length ? win.dx[idx] : 0;

    let beatTxt = "";
    if (state.dataset === "tenmin") {
      for (const bd of rec.beat_details) {
        if (samp >= bd.r - 0.05 * rec.fs && samp <= bd.t_end + 0.05 * rec.fs) {
          beatTxt = `<br>R–Tпик: <b>${bd.rt_ms.toFixed(0)} мс</b> · R–Tконец: <b>${bd.rt_end_ms.toFixed(0)} мс</b> · Ампл.: ${bd.t_amp_mv > 0 ? "+" : ""}${bd.t_amp_mv.toFixed(3)} мВ`;
          break;
        }
      }
    } else {
      for (const br of rec.beats_ref) {
        if (Math.abs(br.ref_peak - samp) <= 0.3 * rec.fs) {
          const ep = br.err_peak_ms !== null ? `${br.err_peak_ms > 0 ? "+" : ""}${br.err_peak_ms} мс` : "пропуск";
          const ee = br.err_end_ms !== null ? `${br.err_end_ms > 0 ? "+" : ""}${br.err_end_ms} мс` : "—";
          beatTxt = `<br>Удар #${br.idx}: Δпик <b>${ep}</b>, Δконец <b>${ee}</b>`;
          break;
        }
      }
    }

    els.tooltip.innerHTML = `t = <b>${(samp / rec.fs).toFixed(3)} с</b> · ${val.toFixed(3)} мВ · dx/dt = ${dval.toFixed(2)} мВ/с${beatTxt}`;
    els.tooltip.hidden = false;
    els.tooltip.style.left = `${Math.min(rect.width - 260, x + 12)}px`;
    els.tooltip.style.top = `${Math.max(8, e.clientY - rect.top - 36)}px`;
    drawEcg();
  });

  els.ecgCanvas.addEventListener("mouseleave", () => {
    state.hoverX = null;
    els.tooltip.hidden = true;
    drawEcg();
  });

  els.ecgCanvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const rec = state.record;
    if (!rec) return;
    const rect = els.ecgCanvas.getBoundingClientRect();
    const padL = 52, padR = 16;
    const plotW = rect.width - padL - padR;
    const frac = Math.max(0, Math.min(1, (e.clientX - rect.left - padL) / plotW));
    const factor = e.deltaY > 0 ? 1.25 : 0.8;
    const oldSpan = state.viewEnd - state.viewStart;
    const newSpan = Math.round(oldSpan * factor);
    const anchor = state.viewStart + frac * oldSpan;
    setViewWindow(anchor - frac * newSpan, anchor + (1 - frac) * newSpan);
  }, { passive: false });

  function seekFromMinimap(clientX) {
    const rec = state.record;
    if (!rec) return;
    const rect = els.minimapCanvas.getBoundingClientRect();
    const frac = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
    const center = Math.round(frac * rec.n_samples);
    const span = state.viewEnd - state.viewStart;
    setViewWindow(center - Math.round(span / 2), center + Math.round(span / 2));
  }
  let miniDrag = false;
  els.minimapCanvas.addEventListener("mousedown", (e) => { miniDrag = true; seekFromMinimap(e.clientX); });
  window.addEventListener("mousemove", (e) => { if (miniDrag) seekFromMinimap(e.clientX); });
  window.addEventListener("mouseup", () => { miniDrag = false; });

  document.getElementById("btn-prev-beat").addEventListener("click", () => jumpToBeat(state.activeBeatIdx - 1));
  document.getElementById("btn-next-beat").addEventListener("click", () => jumpToBeat(state.activeBeatIdx + 1));
  document.getElementById("btn-go-ref").addEventListener("click", () => {
    const rec = state.record;
    if (!rec) return;
    const half = Math.round(4 * rec.fs);
    setViewWindow(rec.default_center - half, rec.default_center + half);
  });
  document.getElementById("btn-zoom-in").addEventListener("click", () => {
    const c = (state.viewStart + state.viewEnd) / 2;
    const h = (state.viewEnd - state.viewStart) * 0.35;
    setViewWindow(c - h, c + h);
  });
  document.getElementById("btn-zoom-out").addEventListener("click", () => {
    const c = (state.viewStart + state.viewEnd) / 2;
    const h = (state.viewEnd - state.viewStart) * 0.72;
    setViewWindow(c - h, c + h);
  });
  document.getElementById("btn-reset-zoom").addEventListener("click", () => {
    const rec = state.record;
    if (!rec) return;
    const c = (state.viewStart + state.viewEnd) / 2;
    const h = Math.round(4 * rec.fs);
    setViewWindow(c - h, c + h);
  });
  document.getElementById("btn-beat-zoom").addEventListener("click", () => jumpToBeat(state.activeBeatIdx, true));
  els.chkOutliersOnly.addEventListener("change", renderBeatsTable);

  [els.chkGrid, els.chkWindow, els.chkRef, els.chkDeriv, els.chkOtherLead, els.chkRaw].forEach(el => {
    el.addEventListener("change", drawEcg);
  });

  // Quick lead switch
  els.leadQuickGroup.querySelectorAll(".lead-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      els.presetBar.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
      applyParams({ lead: btn.dataset.lead });
    });
  });

  document.getElementById("btn-invert").addEventListener("click", () => {
    applyParams({ force_invert: !state.params.force_invert });
  });

  // Dataset switch
  document.querySelectorAll(".ds-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      const ds = btn.dataset.ds;
      if (ds === state.dataset) return;
      document.querySelectorAll(".ds-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      state.dataset = ds;
      state.winData = null;
      if (ds === "tenmin") {
        Object.assign(state.params, { lead: "auto", r_source: "algo", dual_r: true, check_st_drop: false, end_ratio: 0.30, back_ratio: 0.50, low_hz: 0.5, high_hz: 20.0 });
      } else {
        Object.assign(state.params, { lead: "0", r_source: "algo", dual_r: true, check_st_drop: true, end_ratio: 0.30, back_ratio: 0.50, low_hz: 0.5, high_hz: 20.0 });
      }
      renderPresetBar();
      syncParamInputs();
      await loadSummary();
      if (state.summary && state.summary.records.length) {
        await selectRecord(state.summary.records[0].name);
      }
    });
  });

  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
      if (btn.dataset.tab === "summary") drawBottomCharts();
    });
  });

  async function applyParams(newParams) {
    Object.assign(state.params, newParams);
    syncParamInputs();
    state.winData = null;
    await loadSummary();
    if (state.currentName) {
      await selectRecord(state.currentName, true);
    }
  }

  [
    [els.paramLow, els.valLow, v => `${Number(v).toFixed(2).replace(/\.00$/, ".0")} Гц`],
    [els.paramHigh, els.valHigh, v => `${Math.round(v)} Гц`],
    [els.paramEndRatio, els.valEndRatio, v => Number(v).toFixed(2)],
    [els.paramBackRatio, els.valBackRatio, v => Number(v).toFixed(2)],
  ].forEach(([inp, lbl, fmt]) => {
    inp.addEventListener("input", () => { lbl.textContent = fmt(inp.value); });
  });

  document.getElementById("btn-apply-params").addEventListener("click", () => {
    els.presetBar.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
    applyParams({
      lead: els.paramLead.value,
      r_source: els.paramRSource.value,
      auto_invert: els.paramAutoInvert.checked,
      dual_r: els.paramDualR.checked,
      check_st_drop: els.paramStDrop.checked,
      low_hz: Number(els.paramLow.value),
      high_hz: Number(els.paramHigh.value),
      end_ratio: Number(els.paramEndRatio.value),
      back_ratio: Number(els.paramBackRatio.value),
    });
  });

  document.getElementById("btn-reset-params").addEventListener("click", () => {
    if (state.dataset === "tenmin") {
      applyParams({ lead: "auto", r_source: "algo", auto_invert: true, force_invert: false, dual_r: true, check_st_drop: false, end_ratio: 0.30, back_ratio: 0.50, low_hz: 0.5, high_hz: 20.0 });
    } else {
      applyParams({ lead: "0", dual_r: true, check_st_drop: true, end_ratio: 0.30, back_ratio: 0.50, low_hz: 0.5, high_hz: 20.0 });
    }
  });

  window.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
    if (e.key === "ArrowLeft") jumpToBeat(state.activeBeatIdx - 1);
    if (e.key === "ArrowRight") jumpToBeat(state.activeBeatIdx + 1);
  });

  const ro = new ResizeObserver(() => {
    drawEcg();
    drawMinimap();
    drawBottomCharts();
  });
  ro.observe(els.ecgCanvas);

  // Init
  (async () => {
    renderPresetBar();
    syncParamInputs();
    await loadSummary();
    if (state.summary && state.summary.records.length) {
      await selectRecord(state.summary.records[0].name);
    }
  })();
})();
