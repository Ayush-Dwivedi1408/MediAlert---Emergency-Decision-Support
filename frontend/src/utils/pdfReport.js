import jsPDF from "jspdf";
import autoTable from "jspdf-autotable";

export function generateMedicalReport({ patient, visit, results, triage, news2 }) {
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });

  // ── Colour palette ───────────────────────────────────────────────────────
  const C = {
    primary:  [37,  99, 235],
    danger:   [220, 38,  38],
    warning:  [217,119,   6],
    success:  [22, 163,  74],
    purple:   [124, 58, 237],
    dark:     [15,  23,  42],
    grey:     [100,116, 139],
    lightbg:  [240,245, 255],
    white:    [255,255, 255],
  };

  const concernColor =
    triage?.clinical_concern === "HIGH"     ? C.danger  :
    triage?.clinical_concern === "ELEVATED" ? C.warning :
                                              C.grey;
  const TRIAGE_TEXT = { RED: "RED - Immediate", YELLOW: "YELLOW - Urgent", GREEN: "GREEN - Non-urgent" };
  const triageText = (t) => t?.triage_category ? TRIAGE_TEXT[t.triage_category] : "Not classified - clinician review required";
  const news2Text = (n, fallbackScore) => {
    if (n && n.score_status === "NOT_APPLICABLE") return "Not calculated (age under 16)";
    if (n && n.news2_score != null) return `${n.is_complete ? "" : ">= "}${n.news2_score} / 20  (${n.aggregate_category || ""}${n.is_complete ? "" : ", INCOMPLETE"})`;
    if (n && n.score_status === "NO_DATA") return "Not calculated (no vitals)";
    return fallbackScore != null ? fallbackScore + " / 20" : "—";
  };

  const W      = 210;
  const margin = 14;
  let y        = 0;

  // ── Helpers ──────────────────────────────────────────────────────────────
  const setFont = (size, style = "normal", color = C.dark) => {
    doc.setFontSize(size);
    doc.setFont("helvetica", style);
    doc.setTextColor(...color);
  };
  const fillRect = (x, yr, w, h, color) => {
    doc.setFillColor(...color);
    doc.rect(x, yr, w, h, "F");
  };
  const hline = (yr, color = [220,220,220]) => {
    doc.setDrawColor(...color);
    doc.line(margin, yr, W - margin, yr);
  };
  const sectionHeader = (label, yr) => {
    fillRect(margin, yr - 4, W - margin * 2, 9, C.lightbg);
    setFont(10, "bold", C.primary);
    doc.text(label, margin + 3, yr + 3);
    return yr + 10;
  };
  const kv = (key, val, x, yr, keyW = 42) => {
    setFont(8, "bold",   C.grey);
    doc.text(key + ":", x, yr);
    setFont(8, "normal", C.dark);
    doc.text(String(val != null && val !== "" ? val : "—"), x + keyW, yr);
  };
  const addPageIfNeeded = (needed = 30) => {
    if (y + needed > 278) { doc.addPage(); y = 18; }
  };

  const now      = new Date();
  const reportId = "RPT-" + Math.floor(Math.random() * 900000 + 100000);
  const lv       = visit || {};
  const res      = results || {};
  const pat      = patient || {};
  const isV2     = (lv.scoring_version || "clinical_v2") === "clinical_v2" && !!(triage || lv.triage_result || lv.news2_detail);
  const triageObj = triage || lv.triage_result || null;
  const news2Obj  = news2 || lv.news2_detail || null;
  const isCrit   = triageObj?.clinical_concern === "HIGH";

  // ════════════════════════════════════════════════════════════════════════
  // PAGE 1
  // ════════════════════════════════════════════════════════════════════════

  // ── Header band ──────────────────────────────────────────────────────────
  fillRect(0, 0, W, 34, C.primary);
  setFont(22, "bold", C.white);
  doc.text("MediAlert", margin, 14);
  setFont(9, "normal", [180,210,255]);
  doc.text("Emergency Decision Support Platform", margin, 21);
  doc.text("CONFIDENTIAL MEDICAL REPORT", margin, 27);
  setFont(8, "normal", [180,210,255]);
  doc.text(`Generated: ${now.toLocaleString()}`, W - margin, 21, { align: "right" });
  doc.text(`Report ID: ${reportId}`, W - margin, 27, { align: "right" });
  y = 38;

  // ── Emergency banner ─────────────────────────────────────────────────────
  if (isCrit) {
    fillRect(margin, y, W - margin * 2, 12, C.danger);
    setFont(10, "bold", C.white);
    doc.text("HIGH CLINICAL CONCERN - SEEK EMERGENCY CARE (102 / 108)", margin + 4, y + 8);
    y += 16;
  } else if (triageObj) {
    fillRect(margin, y, W - margin * 2, 12, concernColor);
    setFont(8, "bold", C.white);
    doc.text(doc.splitTextToSize(`Triage: ${triageText(triageObj)}   |   ${triageObj.recommended_next_action || ""}`, W - margin * 2 - 8)[0], margin + 4, y + 8);
    y += 16;
  }

  // ── 1. Patient Information ────────────────────────────────────────────────
  y = sectionHeader("1.  PATIENT INFORMATION", y + 2);
  autoTable(doc, {
    startY: y,
    head: [],
    body: [
      ["Patient ID",         pat.id || pat.unique_id || "—",     "Full Name",          pat.name || "—"],
      ["Age",                pat.age ? pat.age + " years" : "—", "Gender",             pat.gender || "—"],
      ["Blood Group",        pat.blood_group || "Unknown",       "Known Allergies",    pat.allergies || "None"],
      ["Known Conditions",   pat.known_conditions || "None",     "Current Medications",pat.current_medications || "None"],
      ["Emergency Contact",  pat.emergency_contact || "—",       "Contact Phone",      pat.emergency_contact_phone || "—"],
    ],
    columnStyles: {
      0: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 42 },
      1: { cellWidth: 58 },
      2: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 42 },
      3: { cellWidth: 48 },
    },
    styles:  { fontSize: 8.5, cellPadding: 3.5 },
    theme:   "grid",
  });
  y = doc.lastAutoTable.finalY + 8;

  // ── 2. Visit Details & Vitals ─────────────────────────────────────────────
  addPageIfNeeded(55);
  y = sectionHeader("2.  VISIT DETAILS & VITAL SIGNS", y);
  autoTable(doc, {
    startY: y,
    head: [],
    body: [
      ["Visit Date",  lv.visit_date ? new Date(lv.visit_date).toLocaleString() : now.toLocaleString(), "Triage Category", triageObj ? triageText(triageObj) : (lv.triage_level ? "Legacy " + lv.triage_level + " (retired)" : "—")],
      ["NEWS2 Score", news2Text(news2Obj, lv.news2_score),                                            "Scoring",      isV2 ? "NEWS2 (RCP 2017) + rule-based triage" : "Legacy (retired)"],
      ["Pulse",       lv.pulse ? lv.pulse + " bpm" : "—",                                             "SpO2",         lv.spo2 ? lv.spo2 + "%" : "—"],
      ["Temperature", lv.temperature ? lv.temperature + " °F" : "—",                                  "Blood Pressure",lv.blood_pressure || "—"],
      ["Resp. Rate",  lv.respiratory_rate ? lv.respiratory_rate + " / min" : "—",                     "Pregnancy",    "Not collected"],
    ],
    columnStyles: {
      0: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 42 },
      1: { cellWidth: 58 },
      2: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 42 },
      3: { cellWidth: 48 },
    },
    styles:  { fontSize: 8.5, cellPadding: 3.5 },
    theme:   "grid",
  });
  y = doc.lastAutoTable.finalY + 4;

  // Vital flags: only parameters that scored 3 on the NEWS2 chart (RCP Chart 1). No separate thresholds.
  const vitalFlags = [];
  const ps = news2Obj?.parameter_scores || {};
  const pv = news2Obj?.parameter_values || {};
  Object.entries(ps).forEach(([p, pts]) => { if (pts === 3 && p !== "consciousness") vitalFlags.push(`${p.replace(/_/g, " ")} ${p === "temperature" ? (pv.temperature_input_f != null ? pv.temperature_input_f + " F" : "") : (pv[p] ?? "")} - scores 3 on the NEWS2 chart`); });
  if (ps.consciousness === 3) vitalFlags.push("Consciousness (ACVPU) - scores 3 on the NEWS2 chart");

  if (vitalFlags.length > 0) {
    fillRect(margin, y, W - margin * 2, vitalFlags.length * 5 + 8, [255,245,245]);
    doc.setDrawColor(...C.danger);
    doc.rect(margin, y, W - margin * 2, vitalFlags.length * 5 + 8);
    setFont(8, "bold", C.danger);
    doc.text("VITAL SIGNS SCORING 3 ON NEWS2:", margin + 3, y + 5);
    vitalFlags.forEach((flag, i) => {
      setFont(7.5, "normal", C.danger);
      doc.text(flag, margin + 5, y + 10 + i * 5);
    });
    y += vitalFlags.length * 5 + 12;
  }
  y += 4;

  // ── 3. Reported Symptoms ─────────────────────────────────────────────────
  addPageIfNeeded(30);
  y = sectionHeader("3.  REPORTED SYMPTOMS", y);
  const symptoms = Array.isArray(lv.symptoms)
    ? lv.symptoms
    : typeof lv.symptoms === "string"
      ? lv.symptoms.split(",").map(s => s.trim())
      : [];

  if (symptoms.length > 0) {
    const sympText = symptoms.map(s => s.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase())).join("   •   ");
    const lines    = doc.splitTextToSize("• " + sympText, W - margin * 2 - 4);
    fillRect(margin, y, W - margin * 2, lines.length * 5 + 8, [255,250,250]);
    setFont(8.5, "normal", [100,20,20]);
    doc.text(lines, margin + 4, y + 5);
    y += lines.length * 5 + 14;
  } else {
    setFont(8.5, "normal", C.grey);
    doc.text("No symptoms recorded.", margin + 4, y + 4);
    y += 12;
  }

  // ── 4. AI Risk Assessment ─────────────────────────────────────────────────
  addPageIfNeeded(30);
  y = sectionHeader("4.  CLINICAL ASSESSMENT (NEWS2 + TRIAGE)", y);

  setFont(8, "bold", C.grey);
  doc.text("NEWS2:", margin, y + 4);
  setFont(11, "bold", isCrit ? C.danger : C.dark);
  doc.text(news2Text(news2Obj, lv.news2_score), margin + 20, y + 5);
  y += 9;
  if (news2Obj && news2Obj.is_complete === false && news2Obj.score_status !== "NOT_APPLICABLE") {
    setFont(7.5, "bold", C.warning);
    doc.text(doc.splitTextToSize("INCOMPLETE - missing: " + (news2Obj.missing_parameters || []).join(", ").replace(/_/g, " ") + ". Score is a minimum; missing values are not counted as normal.", W - margin * 2 - 4), margin + 3, y);
    y += 9;
  }
  if (news2Obj?.escalation_recommendation) {
    setFont(7.5, "normal", C.dark);
    const el = doc.splitTextToSize(news2Obj.escalation_recommendation, W - margin * 2 - 4);
    doc.text(el, margin + 3, y);
    y += el.length * 4 + 3;
  }
  setFont(8, "bold", C.grey);
  doc.text("Triage category:", margin, y + 4);
  setFont(9, "bold", C.dark);
  doc.text(triageObj ? triageText(triageObj) : (lv.triage_level ? "Legacy " + lv.triage_level + " (retired scale)" : "—"), margin + 32, y + 4);
  y += 8;
  if (triageObj?.triage_reason) {
    setFont(7.5, "normal", C.dark);
    const tl = doc.splitTextToSize(triageObj.triage_reason, W - margin * 2 - 4);
    doc.text(tl, margin + 3, y);
    y += tl.length * 4 + 3;
  }

  const triggers = [
    ...((triageObj?.contributing_symptoms || []).map(w => `Warning sign: ${String(w.symptom || "").replace(/_/g, " ")} (${String(w.concern || "").toLowerCase()})`)),
    ...((triageObj?.contributing_vitals || []).filter(v => v.reason).map(v => v.reason)),
  ];
  if (triggers.length > 0) {
    addPageIfNeeded(triggers.length * 6 + 10);
    setFont(8, "bold", C.grey);
    doc.text("Clinical warning signs identified (unvalidated precautionary rules):", margin, y);
    y += 5;
    triggers.forEach(t => {
      setFont(8, "normal", [150,50,50]);
      const tlines = doc.splitTextToSize("- " + t, W - margin * 2 - 6);
      doc.text(tlines, margin + 3, y);
      y += tlines.length * 4.5 + 2;
    });
  }

  addPageIfNeeded(24);
  setFont(7, "italic", C.grey);
  const lim = doc.splitTextToSize("Limitations: NEWS2 (Royal College of Physicians, 2017) is for adults aged 16 and over and is not suitable for children under 16 or for pregnant women; " + ({ yes: "pregnancy was reported, so NEWS2 was not calculated.", unsure: "pregnancy status was reported as unsure, so interpret with caution.", no: "pregnancy was reported as no (self-reported, not verified)." }[news2Obj?.pregnancy_status] || "pregnancy status was not collected for this assessment.") + " SpO2 Scale 2 is not supported. Guideline-referenced and software-tested only; not clinician-reviewed or prospectively validated. This report is decision support, not a diagnosis.", W - margin * 2 - 4);
  doc.text(lim, margin + 2, y + 3);
  y += lim.length * 3.5 + 4;
  hline(y + 2); y += 8;

  // ── 5. AI Predicted Conditions ───────────────────────────────────────────
  const diseases = res.diseases || res.predicted_diseases || lv.predicted_diseases || [];
  if (diseases.length > 0) {
    addPageIfNeeded(40);
    y = sectionHeader("5.  AI PREDICTED CONDITIONS", y);
    autoTable(doc, {
      startY: y,
      head:   [["#", "Condition", "Probability", "Contributing Symptoms", "Clinical Description"]],
      body:   diseases.map((d, i) => [
        i + 1,
        d.name || "—",
        (d.probability || 0) + "%",
        (d.contributing_symptoms || []).slice(0, 3).map(s => s.replace(/_/g, " ")).join(", ") || "—",
        d.description || "—",
      ]),
      headStyles:   { fillColor: C.primary, textColor: C.white, fontSize: 8 },
      styles:       { fontSize: 7.5, cellPadding: 3 },
      columnStyles: { 0: { cellWidth: 8 }, 1: { cellWidth: 40 }, 2: { cellWidth: 22 }, 3: { cellWidth: 55 }, 4: { cellWidth: 59 } },
      theme:        "striped",
    });
    y = doc.lastAutoTable.finalY + 8;

    // Why predicted (expanded explanation per disease)
    diseases.slice(0, 3).forEach(d => {
      if (!d.why_predicted) return;
      addPageIfNeeded(16);
      setFont(7.5, "bold", C.primary);
      doc.text(`${d.name} — AI Reasoning:`, margin, y);
      y += 4;
      const wlines = doc.splitTextToSize(d.why_predicted, W - margin * 2 - 4);
      setFont(7.5, "normal", C.grey);
      doc.text(wlines, margin + 3, y);
      y += wlines.length * 4 + 4;
    });
    hline(y); y += 8;
  }

  // ── 6. First Aid Instructions ────────────────────────────────────────────
  const firstAid = res.first_aid || [];
  if (firstAid.length > 0) {
    addPageIfNeeded(30);
    y = sectionHeader("6.  FIRST AID INSTRUCTIONS", y);
    firstAid.slice(0, 3).forEach(fa => {
      addPageIfNeeded(25);
      setFont(9, "bold", C.dark);
      doc.text(`For ${fa.disease}:`, margin, y);
      y += 5;
      (fa.immediate_steps || fa.steps || []).forEach((step, i) => {
        addPageIfNeeded(8);
        const slines = doc.splitTextToSize(`${i + 1}. ${step}`, W - margin * 2 - 8);
        setFont(8, "normal", C.dark);
        doc.text(slines, margin + 5, y);
        y += slines.length * 4.5 + 1;
      });
      if (fa.what_to_avoid?.length) {
        addPageIfNeeded(10);
        fillRect(margin, y, W - margin * 2, fa.what_to_avoid.length * 5 + 8, [255,245,245]);
        setFont(7.5, "bold", C.danger);
        doc.text("⛔ AVOID:", margin + 3, y + 5);
        fa.what_to_avoid.forEach((a, i) => {
          setFont(7.5, "normal", C.danger);
          doc.text("• " + a, margin + 16, y + 5 + (i + 1) * 4.5);
        });
        y += fa.what_to_avoid.length * 4.5 + 12;
      }
      if (fa.recovery_timeline) {
        setFont(7.5, "normal", C.grey);
        doc.text(`⏱ Recovery: ${fa.recovery_timeline}`, margin + 3, y);
        y += 5;
      }
      y += 4;
    });
    hline(y); y += 8;
  }

  // ── 7. When to Seek Hospital Care ────────────────────────────────────────
  if (res.when_to_hospital) {
    addPageIfNeeded(22);
    y = sectionHeader("7.  WHEN TO SEEK HOSPITAL CARE", y);
    fillRect(margin, y, W - margin * 2, 18, [255,251,235]);
    doc.setDrawColor(...C.warning);
    doc.rect(margin, y, W - margin * 2, 18);
    setFont(8, "bold", C.warning);
    doc.text("Clinical Guidance:", margin + 4, y + 6);
    const hlines = doc.splitTextToSize(res.when_to_hospital, W - margin * 2 - 8);
    setFont(8, "normal", C.dark);
    doc.text(hlines, margin + 4, y + 11);
    y += 22 + hlines.length * 3;
  }

  // ── 8. Plain Language Summary ─────────────────────────────────────────────
  const literacy = res.health_literacy || lv.health_literacy;
  if (literacy?.simple_summary) {
    addPageIfNeeded(28);
    y = sectionHeader("8.  PLAIN LANGUAGE SUMMARY (For Patient & Family)", y);
    fillRect(margin, y, W - margin * 2, 3, C.success);
    y += 5;
    const plines = doc.splitTextToSize(literacy.simple_summary, W - margin * 2 - 4);
    setFont(8.5, "normal", C.dark);
    doc.text(plines, margin + 3, y);
    y += plines.length * 5 + 6;

    if (literacy.key_warning_signs?.length > 0) {
      setFont(8, "bold", C.warning);
      doc.text("Watch out for:", margin + 3, y);
      y += 5;
      literacy.key_warning_signs.forEach(w => {
        addPageIfNeeded(6);
        setFont(8, "normal", [180,100,0]);
        doc.text("⚠ " + w, margin + 5, y);
        y += 5;
      });
    }
    hline(y + 2); y += 8;
  }

  // ── 9. Clinical Recommendations ──────────────────────────────────────────
  addPageIfNeeded(30);
  y = sectionHeader("9.  CLINICAL RECOMMENDATIONS", y);
  // Recommendations follow the triage engine output (no separate risk tiers, no medication advice).
  const recommendations = [
    ...(triageObj?.recommended_next_action ? [triageObj.recommended_next_action] : ["Review with a qualified healthcare professional."]),
    "Call 102 / 108 if the condition worsens or you are worried.",
    "Do not take or give any medicine on the basis of this report; ask a doctor or pharmacist.",
    "Bring this report and a list of current medicines to any consultation.",
  ];

  recommendations.forEach((r, i) => {
    addPageIfNeeded(7);
    fillRect(margin, y - 3, 4, 6, i === 0 && isCrit ? C.danger : C.success);
    setFont(8.5, "normal", C.dark);
    doc.text(`${i + 1}. ${r}`, margin + 6, y);
    y += 6;
  });
  y += 4;

  // ── 10. Drug Interactions & Allergy Warnings ──────────────────────────────
  const drugInts    = res.drug_interactions?.filter(Boolean) || [];
  const allergyWrns = res.allergy_warnings?.filter(Boolean)  || [];
  if (drugInts.length > 0 || allergyWrns.length > 0) {
    addPageIfNeeded(30);
    y = sectionHeader("10. DRUG INTERACTIONS & ALLERGY WARNINGS", y);
    if (allergyWrns.length > 0) {
      fillRect(margin, y, W - margin * 2, allergyWrns.length * 6 + 10, [255,245,245]);
      setFont(8, "bold", C.danger);
      doc.text("🚨 Allergy Alerts:", margin + 4, y + 6);
      allergyWrns.forEach((a, i) => {
        setFont(8, "normal", C.danger);
        doc.text("• " + a, margin + 6, y + 11 + i * 5);
      });
      y += allergyWrns.length * 6 + 14;
    }
    if (drugInts.length > 0) {
      addPageIfNeeded(drugInts.length * 6 + 14);
      fillRect(margin, y, W - margin * 2, drugInts.length * 6 + 10, [255,251,235]);
      setFont(8, "bold", C.warning);
      doc.text("💊 Drug Interaction Warnings:", margin + 4, y + 6);
      drugInts.forEach((d, i) => {
        setFont(8, "normal", [150,80,0]);
        doc.text("• " + d, margin + 6, y + 11 + i * 5);
      });
      y += drugInts.length * 6 + 14;
    }
  }

  // ════════════════════════════════════════════════════════════════════════
  // FOOTER on every page
  // ════════════════════════════════════════════════════════════════════════
  const totalPages = doc.internal.getNumberOfPages();
  for (let p = 1; p <= totalPages; p++) {
    doc.setPage(p);
    const pH = doc.internal.pageSize.getHeight();
    fillRect(0, pH - 14, W, 14, C.primary);
    setFont(6.5, "normal", [180,210,255]);
    doc.text(
      "DISCLAIMER: This report is generated by MediAlert AI for informational purposes only. It is NOT a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified healthcare professional.",
      margin, pH - 8
    );
    setFont(7, "bold", [180,210,255]);
    doc.text(`Page ${p} of ${totalPages}  ·  ${reportId}  ·  MediAlert v2.0`, W - margin, pH - 4, { align: "right" });
    setFont(6.5, "normal", [180,210,255]);
    doc.text(`Generated: ${now.toLocaleString()}`, margin, pH - 4);
  }

  doc.save(`MediAlert_Report_${pat.name || "Patient"}_${now.toISOString().slice(0, 10)}.pdf`);
}

// ════════════════════════════════════════════════════════════════════════
// FULL HISTORY EXPORT — all visits + all follow-up check-ins with vitals
// ════════════════════════════════════════════════════════════════════════
const TRIAGE_TEXT_H = { RED: "RED - Immediate", YELLOW: "YELLOW - Urgent", GREEN: "GREEN - Non-urgent" };

export function generateFullHistoryReport({ patient, visits, followUpsMap = {}, intelligenceMap = {} }) {
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });

  const C = {
    primary: [37, 99, 235], danger: [220, 38, 38], warning: [217, 119, 6],
    success: [22, 163, 74], purple: [124, 58, 237], dark: [15, 23, 42],
    grey: [100, 116, 139], lightbg: [240, 245, 255], white: [255, 255, 255],
  };
  const W = 210, margin = 14;
  let y = 0;
  const pat = patient || {};
  const now = new Date();
  const reportId = "HIST-" + Math.floor(Math.random() * 900000 + 100000);

  const setFont = (size, style = "normal", color = C.dark) => {
    doc.setFontSize(size); doc.setFont("helvetica", style); doc.setTextColor(...color);
  };
  const fillRect = (x, yr, w, h, color) => { doc.setFillColor(...color); doc.rect(x, yr, w, h, "F"); };
  const hline = (yr, color = [220, 220, 220]) => { doc.setDrawColor(...color); doc.line(margin, yr, W - margin, yr); };
  const sectionHeader = (label, yr, color = C.primary) => {
    fillRect(margin, yr - 4, W - margin * 2, 9, C.lightbg);
    setFont(10, "bold", color);
    doc.text(label, margin + 3, yr + 3);
    return yr + 10;
  };
  const addPageIfNeeded = (needed = 30) => { if (y + needed > 278) { doc.addPage(); y = 18; } };
  const fmt = s => (s || "").toString().replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());

  // ── Header band ─────────────────────────────────────────────────────────
  fillRect(0, 0, W, 34, C.primary);
  setFont(20, "bold", C.white);
  doc.text("MediAlert — Full Patient History", margin, 14);
  setFont(9, "normal", [180, 210, 255]);
  doc.text("Complete Visit & Follow-Up Record", margin, 21);
  doc.text(`Patient: ${pat.name || "—"}  ·  ID: ${pat.id || "—"}`, margin, 27);
  setFont(8, "normal", [180, 210, 255]);
  doc.text(`Generated: ${now.toLocaleString()}`, W - margin, 21, { align: "right" });
  doc.text(`Report ID: ${reportId}`, W - margin, 27, { align: "right" });
  y = 40;

  // ── Patient summary ────────────────────────────────────────────────────
  y = sectionHeader("PATIENT SUMMARY", y);
  autoTable(doc, {
    startY: y,
    body: [
      ["Age", pat.age ? pat.age + " years" : "—", "Gender", pat.gender || "—"],
      ["Blood Group", pat.blood_group || "Unknown", "Mobile", pat.mobile_number || "—"],
      ["Allergies", pat.allergies || "None", "Conditions", pat.known_conditions || "None"],
      ["Medications", pat.current_medications || "None", "Emergency Contact", `${pat.emergency_contact || "—"} (${pat.emergency_contact_phone || "—"})`],
      ["Total Visits", String(visits.length), "Report Generated", now.toLocaleDateString()],
    ],
    columnStyles: { 0: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 38 }, 1: { cellWidth: 58 }, 2: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 38 }, 3: { cellWidth: 48 } },
    styles: { fontSize: 8.5, cellPadding: 3.2 },
    theme: "grid",
  });
  y = doc.lastAutoTable.finalY + 8;

  // ── Per-visit sections ──────────────────────────────────────────────────
  visits.forEach((visit, idx) => {
    addPageIfNeeded(60);
    const vIsV2 = visit.scoring_version === "clinical_v2";
    const triageColor = vIsV2 ? (visit.triage_result?.clinical_concern === "HIGH" ? C.danger : visit.triage_result?.clinical_concern === "ELEVATED" ? C.warning : C.grey) : C.grey;
    y = sectionHeader(`VISIT ${idx + 1} — ${visit.visit_date ? new Date(visit.visit_date).toLocaleString() : "—"}`, y, triageColor);

    autoTable(doc, {
      startY: y,
      body: [
        ["Triage", vIsV2 ? (visit.triage_category ? TRIAGE_TEXT_H[visit.triage_category] : "Not classified - clinician review required") : (visit.triage_level ? "Legacy " + visit.triage_level + " (retired)" : "—"), "Scoring", vIsV2 ? "Current (NEWS2)" : "Legacy (retired)"],
        ["NEWS2", visit.news2_score != null && vIsV2 ? (visit.news2_detail?.is_complete === false ? ">= " : "") + visit.news2_score + "/20" + (visit.news2_detail?.is_complete === false ? " (incomplete)" : "") : "—", "Pulse / SpO2", `${visit.pulse ?? "—"} bpm / ${visit.spo2 ?? "—"}%`],
        ["Temp / BP", `${visit.temperature ?? "—"}°F / ${visit.blood_pressure || "—"}`, "Resp. Rate", visit.respiratory_rate != null ? visit.respiratory_rate + "/min" : "—"],
      ],
      columnStyles: { 0: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 38 }, 1: { cellWidth: 58 }, 2: { fontStyle: "bold", fillColor: C.lightbg, cellWidth: 38 }, 3: { cellWidth: 48 } },
      styles: { fontSize: 8, cellPadding: 3 },
      theme: "grid",
    });
    y = doc.lastAutoTable.finalY + 4;

    const symptoms = (visit.symptoms || []).map(fmt).join(", ") || "None recorded";
    setFont(8, "bold", C.grey); doc.text("Symptoms:", margin, y);
    setFont(8, "normal", C.dark);
    const symLines = doc.splitTextToSize(symptoms, W - margin * 2 - 25);
    doc.text(symLines, margin + 25, y);
    y += symLines.length * 4.5 + 4;

    const diseases = visit.predicted_diseases || [];
    if (diseases.length > 0) {
      addPageIfNeeded(20);
      setFont(8, "bold", C.grey); doc.text("AI Predicted Conditions:", margin, y); y += 4;
      diseases.slice(0, 5).forEach(d => {
        setFont(7.5, "normal", C.dark);
        doc.text(`• ${d.name} (${d.probability}%)`, margin + 3, y);
        y += 4;
      });
      y += 2;
    }

    // Follow-ups for this visit
    const followups = followUpsMap[visit.id] || [];
    const intel = intelligenceMap[visit.id];
    if (followups.length > 0) {
      addPageIfNeeded(20 + followups.length * 8);
      setFont(8.5, "bold", C.purple);
      doc.text(`Follow-Up Check-ins (${followups.length})`, margin, y);
      y += 5;
      autoTable(doc, {
        startY: y,
        head: [["Day", "Date", "Status", "NEWS2", "Resolved", "New", "Vitals"]],
        body: followups.map(f => [
          "Day " + f.day_number,
          f.followup_date ? new Date(f.followup_date).toLocaleDateString() : "—",
          f.recovery_status || "—",
          f.scoring_version === "clinical_v2" && f.news2_score != null ? (f.news2_detail?.is_complete === false ? ">= " : "") + f.news2_score + (f.news2_detail?.is_complete === false ? " (incomplete)" : "") : (f.current_risk_score != null ? "Legacy risk (retired)" : "—"),
          (f.symptoms_improved || []).map(fmt).join(", ") || "—",
          (f.symptoms_worsened || []).map(fmt).join(", ") || "—",
          [f.pulse && f.pulse + " bpm", f.spo2 && f.spo2 + "%", f.temperature && f.temperature + "°F"].filter(Boolean).join(" / ") || "—",
        ]),
        headStyles: { fillColor: C.purple, textColor: C.white, fontSize: 7.5 },
        styles: { fontSize: 7, cellPadding: 2.5 },
        theme: "striped",
      });
      y = doc.lastAutoTable.finalY + 4;

      // Intelligence narratives (change summary / retriage) per follow-up
      if (intel?.followups?.length) {
        intel.followups.forEach(fa => {
          addPageIfNeeded(12);
          setFont(7.5, "italic", C.grey);
          const narrLines = doc.splitTextToSize(`Day ${fa.day_number}: ${fa.change_summary?.narrative || ""}`, W - margin * 2 - 4);
          doc.text(narrLines, margin + 2, y);
          y += narrLines.length * 3.8 + 1;
          if (fa.retriage?.triggered) {
            setFont(7.5, "bold", C.danger);
            doc.text(`Re-review prompt: ${fa.retriage.reasons.join("; ")}`, margin + 2, y);
            y += 4.5;
          }
        });
        y += 2;
      }
      if (intel?.next_checkin) {
        setFont(7.5, "bold", intel.next_checkin.urgent ? C.danger : C.success);
        doc.text(`Next recommended check-in: ${intel.next_checkin.days === 0 ? "Immediate" : "Day " + intel.next_checkin.days} — ${intel.next_checkin.message}`, margin, y);
        y += 6;
      }
    }
    hline(y); y += 8;
  });

  // ── Footer on every page ─────────────────────────────────────────────────
  const totalPages = doc.internal.getNumberOfPages();
  for (let p = 1; p <= totalPages; p++) {
    doc.setPage(p);
    const pH = doc.internal.pageSize.getHeight();
    fillRect(0, pH - 14, W, 14, C.primary);
    setFont(6.5, "normal", [180, 210, 255]);
    doc.text(
      "DISCLAIMER: This report is generated by MediAlert AI for informational purposes only. It is NOT a substitute for professional medical advice.",
      margin, pH - 8
    );
    setFont(7, "bold", [180, 210, 255]);
    doc.text(`Page ${p} of ${totalPages}  ·  ${reportId}  ·  MediAlert v2.0`, W - margin, pH - 4, { align: "right" });
  }

  doc.save(`MediAlert_FullHistory_${pat.name || "Patient"}_${now.toISOString().slice(0, 10)}.pdf`);
}
