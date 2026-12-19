import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useStore } from "../store";
import { translations } from "../i18n";
import { generateMedicalReport } from "../utils/pdfReport";

// Triage colours are shown ONLY when a clinician-approved rule set assigned one.
// Every colour is always accompanied by a text label and icon (never colour alone).
const TRIAGE_STYLE = {
  RED:    { color: "#dc2626", icon: "■", text: "RED - Immediate" },
  YELLOW: { color: "#d97706", icon: "▲", text: "YELLOW - Urgent" },
  GREEN:  { color: "#16a34a", icon: "●", text: "GREEN - Non-urgent" },
};
const CONCERN_STYLE = {
  HIGH:                 { color: "#dc2626", label: "High clinical concern" },
  ELEVATED:             { color: "#d97706", label: "Elevated clinical concern" },
  NONE_IDENTIFIED:      { color: "#64748b", label: "No warning sign identified from the information entered" },
  INSUFFICIENT_INFORMATION: { color: "#64748b", label: "Insufficient information" },
};
const N2_CATEGORY_TEXT = {
  LOW: "Low (aggregate 0-4)", LOW_MEDIUM: "Low-medium (single parameter scored 3)",
  MEDIUM: "Medium (aggregate 5-6)", HIGH: "High (aggregate 7 or more)",
};
const N2_CATEGORY_COLOR = { LOW: "#16a34a", LOW_MEDIUM: "#d97706", MEDIUM: "#ea580c", HIGH: "#dc2626" };

// Qualitative match strength instead of a falsely-precise percentage --
// reuses the same 60/35 thresholds already used for probColor below.
function matchLabel(probability) {
  if (probability > 60) return "High match";
  if (probability > 35) return "Moderate match";
  return "Low match";
}

// ── Disease Card — first aid shown for ALL diseases ───────────────────────────
function DiseaseCard({ disease, firstAid, rank }) {
  const [expanded, setExpanded] = useState(rank === 0);
  // Match first aid by disease name OR fall back to same-index entry
  const fa = firstAid?.find(f =>
    f.disease?.toLowerCase().trim() === disease.name?.toLowerCase().trim()
  ) || firstAid?.[rank];

  const probColor = disease.probability > 60 ? "#dc2626" : disease.probability > 35 ? "#f59e0b" : "#64748b";

  return (
    <div style={{ border: "1px solid var(--border)", borderRadius: 14, overflow: "hidden", marginBottom: 12 }}>
      <div
        style={{ padding: "16px 20px", cursor: "pointer", display: "flex", justifyContent: "space-between", alignItems: "center", background: expanded ? "var(--stat-bg)" : "transparent" }}
        onClick={() => setExpanded(!expanded)}
      >
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
            <span style={{ fontWeight: 800, fontSize: 15 }}>#{rank + 1} {disease.name} — {matchLabel(disease.probability)}</span>
          </div>
          <div style={{ fontSize: 12, color: "var(--muted)" }}>{disease.description}</div>
          <div style={{ height: 6, borderRadius: 3, background: "var(--border)", marginTop: 8, overflow: "hidden" }}>
            <div style={{ height: "100%", width: disease.probability + "%", background: probColor, borderRadius: 3, transition: "width 1s" }} />
          </div>
        </div>
        <div style={{ marginLeft: 16, color: "var(--muted)", fontSize: 18 }}>{expanded ? "▲" : "▼"}</div>
      </div>

      {expanded && (
        <div style={{ padding: "0 20px 20px" }}>

          {/* SHAP explanation */}
          {disease.contributing_symptoms?.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: "var(--muted)", marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.5px" }}>
                🔍 Contributing Factors
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {disease.contributing_symptoms.map(sym => (
                  <span key={sym} style={{ padding: "4px 12px", borderRadius: 20, background: "#2563eb22", color: "#2563eb", fontSize: 12, fontWeight: 600 }}>
                    ✓ {sym.replace(/_/g, " ")}
                  </span>
                ))}
              </div>
              {disease.why_predicted && (
                <div style={{ marginTop: 10, padding: "10px 14px", background: "var(--stat-bg)", borderRadius: 10, fontSize: 13, color: "var(--text)", lineHeight: 1.6 }}>
                  💡 {disease.why_predicted}
                </div>
              )}
            </div>
          )}

          {/* First Aid — for EVERY disease */}
          <div style={{ marginTop: 14, background: "var(--stat-bg)", borderRadius: 12, padding: "14px 16px" }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: "#16a34a", marginBottom: 10, textTransform: "uppercase", letterSpacing: "0.5px" }}>
              🩹 First Aid Steps
            </div>
            {fa ? (
              <>
                <ol style={{ paddingLeft: 20, margin: 0 }}>
                  {(fa.immediate_steps || fa.steps || []).map((step, i) => (
                    <li key={i} style={{ fontSize: 13, marginBottom: 6, lineHeight: 1.6, color: "var(--text)" }}>{step}</li>
                  ))}
                </ol>

                {fa.what_to_avoid?.length > 0 && (
                  <div style={{ marginTop: 12, background: "#dc262610", border: "1px solid #dc262633", borderRadius: 8, padding: "10px 14px" }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: "#dc2626", marginBottom: 6 }}>⛔ AVOID:</div>
                    {fa.what_to_avoid.map((a, i) => (
                      <div key={i} style={{ fontSize: 12, color: "#dc2626", marginBottom: 3 }}>• {a}</div>
                    ))}
                  </div>
                )}

                {fa.recovery_timeline && (
                  <div style={{ marginTop: 10, padding: "8px 12px", background: "#16a34a10", border: "1px solid #16a34a33", borderRadius: 8, fontSize: 12, color: "#16a34a" }}>
                    ⏱ Recovery: {fa.recovery_timeline}
                  </div>
                )}
              </>
            ) : (
              /* Fallback generic first aid when API didn't return it for this disease */
              <div>
                <ol style={{ paddingLeft: 20, margin: 0 }}>
                  {[
                    "Keep the patient calm and comfortable",
                    "Monitor breathing and pulse every 5 minutes",
                    "Do not give food or water until assessed by a doctor",
                    "Seek medical attention if symptoms worsen",
                  ].map((step, i) => (
                    <li key={i} style={{ fontSize: 13, marginBottom: 6, lineHeight: 1.6, color: "var(--text)" }}>{step}</li>
                  ))}
                </ol>
                <div style={{ marginTop: 10, fontSize: 11, color: "var(--muted)", fontStyle: "italic" }}>
                  For specific first aid, consult a healthcare professional.
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// How each NEWS2 input is shown in the table (the API keeps temperature under its own keys).
function valueText(p, news2) {
  const pv = news2.parameter_values || {};
  if (p === "temperature") {
    return pv.temperature_input_f != null ? `${pv.temperature_input_f} °F (${pv.temperature_c} °C)` : "not entered";
  }
  if (p === "supplemental_oxygen") return news2.supplemental_oxygen === true ? "Yes" : news2.supplemental_oxygen === false ? "No (room air)" : "not entered";
  if (p === "consciousness") return news2.consciousness_status ?? "not entered";
  return pv[p] ?? "not entered";
}

export default function ResultsPage() {
  const { patient, currentVisit, lang } = useStore();
  const T   = translations[lang];
  const nav = useNavigate();

  if (!currentVisit) {
    return (
      <div style={{ textAlign: "center", padding: 60, color: "var(--muted)" }}>
        <div style={{ fontSize: 40, marginBottom: 12 }}>📋</div>
        <div>No results yet. Start from the Assessment page.</div>
        <button onClick={() => nav("/symptoms")} style={{ marginTop: 16, padding: "10px 24px", borderRadius: 10, border: "none", background: "var(--accent)", color: "#fff", cursor: "pointer", fontWeight: 700 }}>
          Go to Assessment
        </button>
      </div>
    );
  }

  const { news2, triage, prediction, alerts } = currentVisit;
  const diseases    = prediction?.diseases || [];
  const firstAid    = prediction?.first_aid || [];
  const triageStyle = TRIAGE_STYLE[triage?.triage_category] || null;
  const concern     = CONCERN_STYLE[triage?.clinical_concern] || CONCERN_STYLE.INSUFFICIENT_INFORMATION;
  const warningSigns = triage?.contributing_symptoms || [];

  // Top-ranked disease's recovery timeline, reused for the Follow-up section
  const topFirstAid = firstAid?.find(f =>
    f.disease?.toLowerCase().trim() === diseases[0]?.name?.toLowerCase().trim()
  ) || firstAid?.[0];

  const hasRecommendations = prediction?.drug_interactions?.filter(Boolean).length > 0 || prediction?.health_literacy?.simple_summary;
  const hasEmergencyActions = prediction?.allergy_warnings?.filter(Boolean).length > 0 || prediction?.when_to_hospital || prediction?.health_literacy?.key_warning_signs?.length > 0;

  function exportPDF() {
    const visitData = {
      ...currentVisit,
      symptoms:         currentVisit.symptoms || [],
      pulse:            currentVisit.pulse,
      spo2:             currentVisit.spo2,
      temperature:      currentVisit.temperature,
      blood_pressure:   currentVisit.blood_pressure,
      respiratory_rate: currentVisit.respiratory_rate,
    };
    generateMedicalReport({
      patient,
      visit:   visitData,
      results: { ...prediction },
      triage,
      news2,
    });
  }

  const s = {
    card:      { background: "var(--surface)", borderRadius: 16, border: "1px solid var(--border)", padding: 22, marginBottom: 16 },
    h1:        { fontSize: 26, fontWeight: 800, marginBottom: 6, color: "var(--text)" },
    h2:        { fontSize: 16, fontWeight: 700, marginBottom: 14, color: "var(--text)" },
    grid2:     { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 16 },
    alert:     (color) => ({ background: color + "12", border: `1px solid ${color}44`, borderRadius: 12, padding: "12px 16px", marginBottom: 10, color }),
    tag:       (color) => ({ display: "inline-block", padding: "3px 10px", borderRadius: 20, fontSize: 11, fontWeight: 700, background: color + "22", color, marginRight: 6, marginBottom: 4 }),
    actionRow: { display: "flex", gap: 10, flexWrap: "wrap", marginTop: 4 },
    btn:       { height: 40, padding: "0 20px", borderRadius: 10, border: "1px solid var(--border)", cursor: "pointer", fontWeight: 700, fontSize: 13, background: "transparent", color: "var(--text)" },
    sectionHeader: (first) => ({ fontSize: 12, fontWeight: 800, color: "var(--accent)", textTransform: "uppercase", letterSpacing: "1px", margin: first ? "0 0 12px" : "28px 0 12px" }),
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <div style={s.h1}>Results & Clinical Assessment</div>
        <div style={s.actionRow}>
          <button style={s.btn} onClick={exportPDF}>📄 Export PDF</button>
          <button style={s.btn} onClick={() => nav("/history")}>📋 View History</button>
        </div>
      </div>

      {/* ── Emergency Actions ────────────────────────────────────────────── */}
      {hasEmergencyActions && (
        <>
          <div style={s.sectionHeader(true)}>Emergency Actions</div>

          {prediction?.allergy_warnings?.filter(Boolean).length > 0 && (
            <div style={s.alert("#dc2626")}>
              <strong>🚨 Allergy Alert:</strong>
              <ul style={{ margin: "6px 0 0", paddingLeft: 20 }}>
                {prediction.allergy_warnings.map((a, i) => <li key={i} style={{ fontSize: 13 }}>{a}</li>)}
              </ul>
            </div>
          )}

          {(prediction?.when_to_hospital || prediction?.health_literacy?.key_warning_signs?.length > 0) && (
            <div style={{ ...s.alert("#dc2626"), fontSize: 14, borderWidth: 2 }}>
              <div style={{ fontWeight: 800, fontSize: 15, marginBottom: 10 }}>🚨 Red Flags — Seek Urgent Medical Care</div>
              {prediction?.when_to_hospital && (
                <div style={{ marginBottom: prediction?.health_literacy?.key_warning_signs?.length > 0 ? 12 : 0 }}>
                  {prediction.when_to_hospital}
                </div>
              )}
              {prediction?.health_literacy?.key_warning_signs?.length > 0 && (
                <div>
                  {prediction.health_literacy.key_warning_signs.map((w, i) => (
                    <div key={i} style={{ fontSize: 13, marginBottom: 4, display: "flex", alignItems: "flex-start", gap: 6 }}>
                      <span>⚠</span><span>{w}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </>
      )}

      {/* ── Clinical Assessment ─────────────────────────────────────────── */}
      <div style={hasEmergencyActions ? s.sectionHeader() : s.sectionHeader(true)}>Clinical Assessment</div>

      {triage?.clinical_concern === "HIGH" && (
        <div role="alert" style={{ background: "#dc262612", border: "2px solid #dc262655", borderRadius: 16, padding: "18px 22px", marginBottom: 16 }}>
          <div style={{ fontSize: 18, fontWeight: 900, color: "#dc2626", marginBottom: 6 }}>{"⚠"} {concern.label}</div>
          <div style={{ fontSize: 15, fontWeight: 700, color: "var(--text)" }}>{triage.recommended_next_action}</div>
        </div>
      )}

      {alerts?.map((a, i) => (
        <div key={i} style={s.alert(a.severity === "CRITICAL" || a.severity === "HIGH" ? "#dc2626" : "#f59e0b")}>
          <strong>{a.title}</strong>
          <div style={{ fontSize: 12, marginTop: 3 }}>{a.message}</div>
        </div>
      ))}

      {/* Card 1 - NEWS2 Clinical Score */}
      <div style={s.card}>
        <div style={s.h2}>NEWS2 Clinical Score</div>
        <div style={{ fontSize: 11, color: "var(--muted)", marginBottom: 10, lineHeight: 1.5 }}>
          Scored using the Royal College of Physicians NEWS2 chart (2017), SpO2 Scale 1. Guideline-referenced and software-tested;
          not clinician-reviewed or prospectively validated in MediAlert.
        </div>
        {!news2 || news2.score_status === "NOT_APPLICABLE" ? (
          <div style={{ padding: "12px 14px", borderRadius: 10, background: "#d9780612", border: "1px solid #d9780644", fontSize: 13, lineHeight: 1.6 }}>
            <strong>NEWS2 not calculated.</strong> {news2?.applicability_note || "NEWS2 is intended for adults aged 16 and over."}
          </div>
        ) : news2.score_status === "NO_DATA" ? (
          <div style={{ fontSize: 13, color: "var(--muted)" }}>No vital signs entered, so NEWS2 cannot be calculated. This is not a low score.</div>
        ) : (
          <>
            <div style={{ display: "flex", alignItems: "baseline", gap: 10, flexWrap: "wrap", marginBottom: 8 }}>
              <span style={{ fontSize: 36, fontWeight: 900, color: N2_CATEGORY_COLOR[news2.aggregate_category] || "var(--text)" }}>
                {news2.score_is_minimum ? "≥ " : ""}{news2.news2_score}
              </span>
              <span style={{ fontSize: 14, color: "var(--muted)" }}>/ max 20</span>
              <span style={s.tag(N2_CATEGORY_COLOR[news2.aggregate_category] || "#64748b")}>{N2_CATEGORY_TEXT[news2.aggregate_category] || news2.aggregate_category}</span>
            </div>
            {!news2.is_complete && (
              <div style={{ padding: "10px 14px", borderRadius: 10, background: "#d9780612", border: "1px solid #d9780644", fontSize: 13, marginBottom: 10, lineHeight: 1.6 }}>
                <strong>Incomplete NEWS2.</strong> Missing: {(news2.missing_parameters || []).map(p => p.replace(/_/g, " ")).join(", ")}.
                The score shown is a minimum; missing values were not counted as normal.
              </div>
            )}
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                <thead>
                  <tr style={{ textAlign: "left", color: "var(--muted)" }}>
                    <th style={{ padding: "4px 8px" }}>Parameter</th><th style={{ padding: "4px 8px" }}>Value</th><th style={{ padding: "4px 8px" }}>Points</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(news2.parameter_scores || {}).map(([p, pts]) => (
                    <tr key={p} style={{ borderTop: "1px solid var(--border)" }}>
                      <td style={{ padding: "6px 8px", textTransform: "capitalize" }}>{p.replace(/_/g, " ")}</td>
                      <td style={{ padding: "6px 8px" }}>{valueText(p, news2)}</td>
                      <td style={{ padding: "6px 8px", fontWeight: 700 }}>{pts ?? "missing"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {news2.single_parameter_escalation && (
              <div style={{ marginTop: 10, fontSize: 13, fontWeight: 600, color: "#d97706" }}>
                {"⚠"} One parameter scored 3 - RCP guidance calls for urgent clinical review even if the total is low.
              </div>
            )}
            <div style={{ marginTop: 10, fontSize: 13, lineHeight: 1.6 }}>{news2.escalation_recommendation}</div>
          </>
        )}
        <div style={{ marginTop: 12, padding: "10px 14px", borderRadius: 10, background: "var(--stat-bg)", fontSize: 12, lineHeight: 1.6, color: "var(--muted)" }}>
          <strong>Limitations:</strong> NEWS2 is not intended for children under 16 and is not suitable for assessing pregnant women.
          {(!news2?.pregnancy_status || news2.pregnancy_status === "not_collected")
            ? " Pregnancy status was not collected for this assessment, so this score must not be treated as applicable to every patient."
            : news2.pregnancy_status === "yes" ? " You reported being pregnant, so NEWS2 was not calculated."
            : news2.pregnancy_status === "unsure" ? " You were not sure about pregnancy, so treat this score with caution and ask a clinician."
            : " You reported not being pregnant (self-reported, not verified)."}
          {" "}SpO2 Scale 2 is disabled in this release.
          {news2?.clinician_review_required && " Clinician review is recommended (incomplete data, or age 16-17 / not recorded)."}
        </div>
      </div>

      {/* Card 2 - Triage Category */}
      <div style={s.card}>
        <div style={s.h2}>Triage Category</div>
        {triageStyle ? (
          <div style={{ display: "inline-block", padding: "8px 20px", borderRadius: 10, background: triageStyle.color, color: "#fff", fontWeight: 900, fontSize: 18, marginBottom: 12 }}>
            {triageStyle.icon} {triageStyle.text}
          </div>
        ) : (
          <div style={{ display: "inline-block", padding: "8px 16px", borderRadius: 10, border: "2px dashed #64748b", color: "var(--text)", fontWeight: 800, fontSize: 16, marginBottom: 12 }}>
            Not classified - clinician review required
          </div>
        )}
        <div style={{ fontSize: 13, marginBottom: 8, lineHeight: 1.6 }}>{triage?.triage_reason}</div>
        <div style={{ fontSize: 13, fontWeight: 700, color: concern.color, marginBottom: 8 }}>Clinical concern: {concern.label}</div>
        <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 10 }}>{triage?.recommended_next_action}</div>
        {triage?.missing_information?.length > 0 && (
          <div style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.6 }}>
            <strong>Missing or limited information:</strong>
            <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
              {triage.missing_information.map((m, i) => <li key={i}>{m}</li>)}
            </ul>
          </div>
        )}
        <div style={{ marginTop: 10, fontSize: 11, color: "var(--muted)", lineHeight: 1.5 }}>
          A triage colour appears only when a clinician-approved rule set assigns one. No such rule set is active by default,
          and a low NEWS2 never overrides warning signs. MediAlert never assigns BLACK.
        </div>
      </div>

      {/* Card 3 - Clinical Warning Signs */}
      <div style={s.card}>
        <div style={s.h2}>Clinical Warning Signs</div>
        {warningSigns.length === 0 && (!triage?.contributing_vitals || triage.contributing_vitals.length === 0) ? (
          <div style={{ fontSize: 13, color: "var(--muted)" }}>No warning sign was identified from the symptoms entered. This does not rule out a serious condition.</div>
        ) : (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {warningSigns.map((w, i) => (
              <div key={"s" + i} style={{ padding: "8px 14px", borderRadius: 10, background: "#dc262612", border: "1px solid #dc262633", fontSize: 13 }}>
                <span style={{ color: "#dc2626", fontWeight: 700 }}>{"⚠"} </span>
                {String(w.symptom || "").replace(/_/g, " ")}
                <span style={{ color: "var(--muted)", fontSize: 11 }}> - {String(w.concern || "").toLowerCase()}</span>
              </div>
            ))}
            {(triage?.contributing_vitals || []).filter(v => v.reason).map((v, i) => (
              <div key={"v" + i} style={{ padding: "8px 14px", borderRadius: 10, background: "#dc262612", border: "1px solid #dc262633", fontSize: 13 }}>
                <span style={{ color: "#dc2626", fontWeight: 700 }}>{"⚡"} </span>{v.reason}
              </div>
            ))}
          </div>
        )}
        <div style={{ marginTop: 12, fontSize: 11, color: "var(--muted)", lineHeight: 1.5 }}>
          Warning signs are precautionary rules carried over from earlier MediAlert versions. They are unvalidated and pending clinician review.
        </div>
      </div>

      {/* ── Possible Conditions ──────────────────────────────────────────── */}
      <div style={s.sectionHeader()}>Possible Conditions</div>
      <div style={s.card}>
        <div style={s.h2}>
          🔬 Possible Conditions to Consider
          <span style={{ fontSize: 12, fontWeight: 400, color: "var(--muted)", marginLeft: 8 }}>
            (Click each to expand — First Aid shown for all)
          </span>
        </div>
        {diseases.length === 0 && (
          <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.6, padding: "8px 0" }}>
            {prediction?.message || "No predictions available."}
          </div>
        )}
        {diseases.length === 0 && prediction?.ai_suggestions?.items?.length > 0 && (
          <div style={{ marginTop: 14, padding: "14px 16px", borderRadius: 12, border: "1px dashed #f59e0b99", background: "#f59e0b0d" }}>
            <div style={{ fontWeight: 800, fontSize: 14, color: "#d97706", marginBottom: 4 }}>
              🤖 AI-suggested possibilities
            </div>
            <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 10 }}>
              Not from this system's validated condition list.
            </div>
            {prediction.ai_suggestions.items.map((it, i) => (
              <div key={i} style={{ padding: "10px 12px", borderRadius: 10, background: "var(--surface)", border: "1px solid var(--border)", marginBottom: 8 }}>
                <div style={{ fontWeight: 700, fontSize: 14, color: "var(--text)" }}>{it.name}</div>
                <div style={{ fontSize: 13, color: "var(--muted)", lineHeight: 1.5, marginTop: 2 }}>{it.reason}</div>
              </div>
            ))}
            <div style={{ fontSize: 12, fontWeight: 600, color: "#d97706", lineHeight: 1.5, marginTop: 6 }}>
              ⚠ {prediction.ai_suggestions.disclaimer || "AI suggestions are informational only and have not been clinically validated. Consult a qualified healthcare professional."}
            </div>
          </div>
        )}
        {diseases.map((d, i) => (
          <DiseaseCard key={i} disease={d} firstAid={firstAid} rank={i} />
        ))}
      </div>

      {/* ── Recommendations ──────────────────────────────────────────────── */}
      {hasRecommendations && (
        <>
          <div style={s.sectionHeader()}>Recommendations</div>

          {prediction?.drug_interactions?.filter(Boolean).length > 0 && (
            <div style={s.alert("#f59e0b")}>
              <strong>💊 Drug Interaction Warning:</strong>
              <ul style={{ margin: "6px 0 0", paddingLeft: 20 }}>
                {prediction.drug_interactions.map((d, i) => <li key={i} style={{ fontSize: 13 }}>{d}</li>)}
              </ul>
            </div>
          )}

          {prediction?.health_literacy?.simple_summary && (
            <div style={{
              ...s.card,
              background: "linear-gradient(135deg, #1e3a8a15, #2563eb08)",
              border: "1px solid #2563eb44",
            }}>
              <div style={{ fontWeight: 800, fontSize: 15, color: "#60a5fa", marginBottom: 10, display: "flex", alignItems: "center", gap: 8 }}>
                📚 Educational Recommendation
              </div>
              <div style={{ fontSize: 14, lineHeight: 1.8, color: "var(--text)", fontWeight: 500 }}>
                {prediction.health_literacy.simple_summary}
              </div>
            </div>
          )}
        </>
      )}

      {/* ── Follow-up ────────────────────────────────────────────────────── */}
      <div style={s.sectionHeader()}>Follow-up</div>
      <div style={s.card}>
        {topFirstAid?.recovery_timeline ? (
          <div style={{ marginBottom: 14, padding: "10px 14px", background: "#16a34a10", border: "1px solid #16a34a33", borderRadius: 10, fontSize: 13, color: "#16a34a" }}>
            ⏱ Expected recovery for {diseases[0]?.name}: {topFirstAid.recovery_timeline}
          </div>
        ) : (
          <div style={{ fontSize: 13, color: "var(--muted)", marginBottom: 14 }}>
            No specific recovery timeline available for this assessment.
          </div>
        )}
        <div style={{ fontSize: 13, color: "var(--text)", marginBottom: 14, lineHeight: 1.6 }}>
          Track vitals and symptoms over time by logging a follow-up visit. This helps flag any deterioration early.
        </div>
        <button style={s.btn} onClick={() => nav("/history")}>📅 Log Follow-up in History</button>
      </div>

    </div>
  );
}
