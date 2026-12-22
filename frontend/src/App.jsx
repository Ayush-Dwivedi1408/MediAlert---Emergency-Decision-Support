import { BrowserRouter, Routes, Route, NavLink, useNavigate, useLocation, useNavigationType } from "react-router-dom";
import "./styles/motion.css";
import "./styles/responsive.css";
import { useEffect } from "react";
import { useState } from "react";
import { useCallback } from "react";
import { useStore } from "./store";
import api from "./api/client";
import LoginPage from "./pages/LoginPage";
import PatientIdBadge from "./components/PatientIdBadge";
import DashboardPage from "./pages/DashboardPage";
import SymptomsPage from "./pages/SymptomsPage";
import ResultsPage from "./pages/ResultsPage";
import HistoryPage from "./pages/HistoryPage";
import AnalyticsPage from "./pages/AnalyticsPage"; // kept, unrouted from nav — reserved for future admin menu (see notes below)
import InsightsPage from "./pages/InsightsPage";
import MentalHealthPage from "./pages/MentalHealthPage";
import HealthCardPage from "./pages/HealthCardPage";
import AdminLoginPage from "./pages/AdminLoginPage";
import AdminManagementPage from "./pages/AdminManagementPage";
import AdminProtectedRoute from "./components/AdminProtectedRoute";
import AdminLayout from "./components/AdminLayout";
import AdminPatientsPage from "./pages/AdminPatientsPage";
import ChangeHistoryPage from "./pages/ChangeHistoryPage";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import SupportCenterPage from "./pages/SupportCenterPage";
import NotificationBell from "./components/NotificationBell";
import AdminIssuesPage from "./pages/AdminIssuesPage";
import AdminFeedbackPage from "./pages/AdminFeedbackPage";
import AdminActivityPage from "./pages/AdminActivityPage";
import AdminSecurityPage from "./pages/AdminSecurityPage";
import AdminEmergencyLogsPage from "./pages/AdminEmergencyLogsPage";
import LogoutFeedbackModal from "./components/LogoutFeedbackModal";
import EmergencyGuidePage from "./pages/EmergencyGuidePage";
import EmergencyGuideDetailPage from "./pages/EmergencyGuideDetailPage";
import IdleWarningBanner from "./components/IdleWarningBanner";
import { useIdleTimeout } from "./hooks/useIdleTimeout";

// Vibrant palette: electric blue + violet (AdminLayout.jsx mein bilkul yahi values hain).
// Emergency colours (red/amber/green) jaanbujhkar wahi hain.
const LIGHT = `
  :root {
    --bg: #f3f6ff; --surface: #ffffff; --border: #dde3f5;
    --text: #111827; --muted: #5b6784; --accent: #2563eb;
    --accent-hover: #1d4ed8; --accent-2: #7c3aed;
    --input-bg: #f7f9ff; --stat-bg: #eaf0ff;
    --danger: #dc2626; --success: #16a34a; --warning: #d97706;
    --page-glow-1: rgba(37, 99, 235, 0.10); --page-glow-2: rgba(124, 58, 237, 0.08);
  }
`;
const DARK = `
  :root {
    --bg: #0B1020; --surface: #141B34; --border: #2A3458;
    --text: #F8FAFC; --muted: #9AA7C7; --accent: #2F6BFF;
    --accent-hover: #1F55E0; --accent-2: #7C3AED;
    --input-bg: #0B1020; --stat-bg: #18224a;
    --danger: #EF4444; --success: #22C55E; --warning: #F59E0B;
    --page-glow-1: rgba(47, 107, 255, 0.16); --page-glow-2: rgba(124, 58, 237, 0.13);
  }
`;

// Shared sizing for every nav pill so they all render at identical height
// regardless of label length — prevents two-word labels like "Mental
// Health" from wrapping and making that one button taller than its neighbors.
const NAV_PILL_HEIGHT = 34;

// ── page transition direction ────────────────────────────────────────────────
// Moving to a later item of the menu slides the page in from the right, to an earlier one from the left;
// the browser Back button always slides from the left. First load / same page = a soft fade.
const PAGE_ORDER = ["/", "/dashboard", "/symptoms", "/results", "/history", "/mental-health", "/insights", "/health-card", "/change-history", "/support-center"];
const lastPagePath = { current: null };
function pageDirection(path, navType) {
  const prev = lastPagePath.current;
  if (prev === null || prev === path) return "fade";
  if (navType === "POP") return "from-left";
  const a = PAGE_ORDER.indexOf(prev), b = PAGE_ORDER.indexOf(path);
  return a !== -1 && b !== -1 && b < a ? "from-left" : "from-right";
}

// "Verify your email" banner. Shown ONCE, on the dashboard, right after registration (LoginPage sets the flag), and never again.
function VerifyEmailBanner({ patient, onClose, onVerified }) {
  const [step, setStep] = useState("intro");   // intro -> code -> done
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  async function sendCode() {
    setBusy(true); setMsg("");
    try {
      await api.patients.requestOtp(patient.id, "verify_email");
      setStep("code");
      setMsg(`We sent a 6-digit code to ${patient.email}. Check your inbox and spam folder.`);
    } catch (e) { setMsg(e.message || "Could not send the code. Please try again."); }
    setBusy(false);
  }
  async function verify() {
    if (code.trim().length !== 6) { setMsg("Enter the 6-digit code."); return; }
    setBusy(true); setMsg("");
    try {
      await api.patients.verifyEmail(patient.id, code.trim());
      setStep("done");
      onVerified();
      setTimeout(onClose, 2500);
    } catch (e) { setMsg(e.message || "Incorrect or expired code. Please try again."); }
    setBusy(false);
  }

  const btn = { height: 34, padding: "0 14px", borderRadius: 10, border: "none", background: "linear-gradient(135deg, var(--accent), var(--accent-2))", color: "#fff", fontWeight: 700, fontSize: 12 };
  return (
    <div style={{
      background: "color-mix(in srgb, var(--accent) 10%, transparent)",
      border: "1px solid color-mix(in srgb, var(--accent) 35%, transparent)",
      borderRadius: 10, color: "var(--text)", padding: "12px 16px", margin: "10px 24px 0", fontSize: 13, lineHeight: 1.5,
      display: "flex", alignItems: "flex-start", gap: 12, flexWrap: "wrap",
    }}>
      <span style={{ fontSize: 16 }}>{step === "done" ? "✅" : "✉️"}</span>
      <div style={{ flex: 1, minWidth: 220 }}>
        {step === "done" ? (
          <strong>Email verified. Thank you!</strong>
        ) : (
          <>
            <strong>Verify your email</strong> ({patient.email}) — so you can log in with an email code and reset your PIN if you forget it.
            This reminder is shown only once.
          </>
        )}
        {msg && <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>{msg}</div>}
        {step === "code" && (
          <div style={{ display: "flex", gap: 8, marginTop: 8, flexWrap: "wrap" }}>
            <input
              value={code} onChange={e => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              inputMode="numeric" placeholder="6-digit code" maxLength={6}
              style={{ height: 34, padding: "0 12px", borderRadius: 10, border: "1px solid var(--border)", background: "var(--input-bg)", color: "var(--text)", fontSize: 13, width: 140, outline: "none" }}
            />
            <button onClick={verify} disabled={busy} style={btn}>{busy ? "Verifying…" : "Verify"}</button>
          </div>
        )}
      </div>
      {step === "intro" && <button onClick={sendCode} disabled={busy} style={btn}>{busy ? "Sending…" : "Verify now"}</button>}
      {step !== "done" && (
        <button onClick={onClose} aria-label="Dismiss" style={{ background: "none", border: "none", color: "var(--muted)", fontSize: 16, cursor: "pointer" }}>✕</button>
      )}
    </div>
  );
}

function Layout({ children }) {
  const { patient, setPatient, dark, toggleDark, lang, toggleLang, unreadAlerts, isOnline, clearPatient } = useStore();
  const navigate = useNavigate();
  const location = useLocation();
  const navType = useNavigationType();
  const direction = pageDirection(location.pathname, navType);
  useEffect(() => { lastPagePath.current = location.pathname; }, [location.pathname]);
  const isLogin = location.pathname === "/";
  const [showLogoutFeedback, setShowLogoutFeedback] = useState(false);

  // "Verify your email" banner: LoginPage marks a brand-new registration as "pending". The first time the dashboard is
  // opened we show it and mark it "shown" straight away, so a refresh or a later login never shows it again.
  const [showVerifyBanner, setShowVerifyBanner] = useState(false);
  useEffect(() => {
    if (location.pathname !== "/dashboard" || !patient?.id) return;
    const key = `medialert_verify_banner_${patient.id}`;
    if (localStorage.getItem(key) === "pending" && !patient.email_verified) {
      localStorage.setItem(key, "shown");
      setShowVerifyBanner(true);
    }
  }, [location.pathname, patient?.id]);

  const handleIdleTimeout = useCallback(() => {
    sessionStorage.setItem("medialert_logout_reason", "timeout");   // survives ProtectedRoute's own navigate("/")
    clearPatient();
    navigate("/?reason=timeout");
  }, [clearPatient, navigate]);

  // The patient's login token stopped being valid (see api/client.js): log out and return to the login page.
  useEffect(() => {
    // ProtectedRoute also sends a logged-out visitor to "/" and that drops "?reason=..." from the URL,
    // so the reason is kept in sessionStorage as well (LoginPage reads it once, then forgets it).
    const onExpired = () => { sessionStorage.setItem("medialert_logout_reason", "expired"); clearPatient(); navigate("/?reason=expired"); };
    window.addEventListener("medialert:session-expired", onExpired);
    return () => window.removeEventListener("medialert:session-expired", onExpired);
  }, [clearPatient, navigate]);

  const { showWarning, secondsLeft, stayActive } = useIdleTimeout({
    timeoutMinutes: 15,
    warningSeconds: 60,
    onTimeout: handleIdleTimeout,
    enabled: !!patient,
  });

  // All 9 tabs in one flat, horizontally-scrollable strip — the nav itself
  // scrolls internally (see .nav-scroll below) if they don't all fit, so
  // there's no need to hide any of them behind a "More" menu.
  const navItems = [
    { to: "/dashboard", label: lang === "hi" ? "डैशबोर्ड" : "Dashboard", icon: "🏠" },
    { to: "/symptoms", label: lang === "hi" ? "मूल्यांकन" : "Assessment", icon: "🩺" },
    { to: "/results", label: lang === "hi" ? "परिणाम" : "Results", icon: "📋" },
    { to: "/history", label: lang === "hi" ? "इतिहास" : "History", icon: "📅" },
    { to: "/mental-health", label: lang === "hi" ? "मानसिक स्वास्थ्य" : "Mental Health", icon: "🧠" },
    { to: "/insights", label: lang === "hi" ? "अंतर्दृष्टि" : "Insights", icon: "📊" },
    { to: "/health-card", label: lang === "hi" ? "आपातकालीन कार्ड" : "Emergency Card", icon: "🪪" },
    { to: "/change-history", label: lang === "hi" ? "परिवर्तन इतिहास" : "Change History", icon: "📝" },
    { to: "/support-center", label: lang === "hi" ? "सहायता केंद्र" : "Support Center", icon: "🎫" },
  ];

  return (
    <>
      <style>{dark ? DARK : LIGHT}</style>
      <style>{`
        * { margin: 0; padding: 0; box-sizing: border-box; }
        html, body { overflow-x: hidden; }
        body { background: var(--bg); font-family: 'Inter', system-ui, -apple-system, sans-serif; }
        input, select, textarea, button { font-family: inherit; }
        button:hover { opacity: 0.88; }
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: var(--bg); }
        ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: var(--accent); }
        a { text-decoration: none; }
        ::selection { background: var(--accent); color: #fff; }
        .nav-pill {
          height: ${NAV_PILL_HEIGHT}px;
          padding: 0 11px;
          border-radius: 9px;
          font-size: 13px;
          display: flex;
          align-items: center;
          gap: 6px;
          white-space: nowrap;
          flex-shrink: 0;
          transition: background 0.15s, color 0.15s;
        }
        .nav-pill .nav-icon { font-size: 14px; line-height: 1; }
        .nav-pill .nav-label { line-height: 1; }
        .nav-scroll {
          scrollbar-width: thin;
        }
      `}</style>

      <div style={{
        minHeight: "100vh", color: "var(--text)", backgroundColor: "var(--bg)",
        backgroundImage:
          "radial-gradient(900px 480px at 88% -8%, var(--page-glow-2), transparent 70%), " +
          "radial-gradient(800px 440px at -6% -4%, var(--page-glow-1), transparent 70%)",
        backgroundAttachment: "fixed",
        transition: "background-color 0.3s, color 0.3s",
      }}>
        {/* Offline banner */}
        {!isOnline && (
          <div style={{ background: "#F59E0B", color: "#fff", padding: "10px 24px", fontSize: 13, fontWeight: 700, textAlign: "center" }}>
            📴 You are offline. Data will sync when connection is restored.
          </div>
        )}

        {/* Medical Disclaimer Banner */}
        <div style={{
          background: dark ? "rgba(47, 107, 255, 0.10)" : "#eaf0ff",
          border: `1px solid ${dark ? "rgba(47, 107, 255, 0.40)" : "#bfd0ff"}`,
          borderRadius: 10,
          color: "var(--text)",
          padding: "12px 20px",
          margin: "12px 24px 0",
          fontSize: 13,
          lineHeight: 1.5,
          display: "flex",
          alignItems: "flex-start",
          gap: 8,
        }}>
          <span style={{ fontSize: 14, flexShrink: 0 }}>⚠</span>
          <span>
            <strong>Medical Disclaimer:</strong> MediAlert is an AI-powered clinical decision support tool for informational purposes only. It is not a substitute for professional medical advice, diagnosis, treatment, or emergency medical care.
          </span>
        </div>
        {showVerifyBanner && location.pathname === "/dashboard" && patient && (
          <VerifyEmailBanner
            patient={patient}
            onClose={() => setShowVerifyBanner(false)}
            onVerified={() => setPatient({ ...patient, email_verified: true })}
          />
        )}
        {isLogin && (
          <div style={{ textAlign: "center", margin: "16px 24px 0" }}>
            <a href="/emergency-guide" style={{
            display: "inline-block", padding: "10px 20px", borderRadius: 10,
            background: "rgba(239, 68, 68, 0.1)", border: "1px solid rgba(239, 68, 68, 0.3)",
            color: "#EF4444", fontWeight: 700, fontSize: 13,
          }}>
            🚨 Medical Emergency? View First-Aid Guide
        </a>
      </div>
    )}

        {/* Header */}
        {!isLogin && (
          <header style={{
            background: "var(--surface)", borderBottom: "1px solid var(--border)", padding: "0 24px",
            display: "flex", alignItems: "center", justifyContent: "space-between", height: 58,
            position: "sticky", top: 0, zIndex: 100, width: "100%", overflow: "hidden",
            boxShadow: "0 1px 0 0 var(--border), 0 8px 24px -16px var(--accent)",
          }}>
            {/* Logo + nav share this flexible lane. It shrinks to whatever
                space is left after the fixed-width right-side controls, and
                the <nav> inside it scrolls horizontally on its own if the
                tabs don't fit — the page itself never scrolls sideways. */}
            <div style={{ display: "flex", alignItems: "center", gap: 20, flex: 1, minWidth: 0 }}>
              <div onClick={() => navigate("/dashboard")} style={{ cursor: "pointer", flexShrink: 0, display: "flex", alignItems: "center", gap: 6 }}>
                <span style={{ fontSize: 18 }}>🏥</span>
                <span className="gradient-text" style={{ fontWeight: 800, fontSize: 18, letterSpacing: "-0.5px", whiteSpace: "nowrap" }}>MediAlert</span>
              </div>
              <nav className="nav-scroll" style={{ display: "flex", gap: 3, alignItems: "center", flex: 1, minWidth: 0, overflowX: "auto", overflowY: "hidden" }}>
                {navItems.map(item => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className="nav-pill"
                    style={({ isActive }) => ({
                      position: "relative",
                      fontWeight: isActive ? 700 : 500,
                      background: isActive ? "linear-gradient(135deg, var(--accent), var(--accent-2))" : "transparent",
                      boxShadow: isActive ? "0 6px 16px -8px var(--accent)" : "none",
                      color: isActive ? "#fff" : "var(--muted)",
                    })}
                  >
                    <span className="nav-icon">{item.icon}</span>
                    <span className="nav-label">{item.label}</span>
                    {item.to === "/dashboard" && unreadAlerts > 0 && (
                      <span style={{
                        position: "absolute", top: -4, right: -4,
                        background: "#EF4444", color: "#fff", borderRadius: "50%",
                        width: 16, height: 16, fontSize: 9, fontWeight: 900,
                        display: "flex", alignItems: "center", justifyContent: "center",
                        border: "2px solid var(--surface)",
                      }}>
                        {unreadAlerts}
                      </span>
                    )}
                  </NavLink>
                ))}
              </nav>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0, marginLeft: 12 }}>
              {patient && <NotificationBell patientId={patient.id} />}
              {patient && <PatientIdBadge patient={patient} />}
              <button onClick={toggleLang} style={{ padding: "8px 14px", borderRadius: 10, border: "1px solid var(--border)", background: "transparent", color: "var(--text)", cursor: "pointer", fontSize: 12, fontWeight: 600, whiteSpace: "nowrap" }}>
                {lang === "en" ? "हिंदी" : "English"}
              </button>
              <button onClick={toggleDark} style={{ padding: "8px 14px", borderRadius: 10, border: "1px solid var(--border)", background: "transparent", color: "var(--text)", cursor: "pointer", fontSize: 13 }}>
                {dark ? "☀" : "☾"}
              </button>
              {patient && (
                <button onClick={() => setShowLogoutFeedback(true)} style={{ padding: "8px 14px", borderRadius: 10, border: "1px solid var(--border)", background: "transparent", color: "var(--danger)", cursor: "pointer", fontSize: 12, whiteSpace: "nowrap" }}>
                  Logout
                </button>
              )}
            </div>
          </header>
        )}

        <main style={{ padding: isLogin ? 0 : "24px", maxWidth: isLogin ? "none" : 1100, margin: "0 auto" }}>
          <div key={location.pathname} className={`page-enter ${direction}`}>{children}</div>
        </main>
      </div>
        {showLogoutFeedback && (
          <LogoutFeedbackModal
          patientId={patient.id}
          onDone={() => { setShowLogoutFeedback(false); clearPatient(); navigate("/"); }}
        />
      )}
      {showWarning && (
        <IdleWarningBanner
          secondsLeft={secondsLeft}
          onStay={stayActive}
          onLogout={handleIdleTimeout}
        />
      )}
    </>
  );
}

function ProtectedRoute({ children }) {
  const { patient } = useStore();
  const navigate = useNavigate();
  useEffect(() => { if (!patient) navigate("/"); }, [patient]);
  return patient ? children : null;
}

export default function App() {
  const { setOnline } = useStore();

  useEffect(() => {
    const handleOnline = () => setOnline(true);
    const handleOffline = () => setOnline(false);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => { window.removeEventListener("online", handleOnline); window.removeEventListener("offline", handleOffline); };
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout><LoginPage /></Layout>} />
        <Route path="/dashboard" element={<Layout><ProtectedRoute><DashboardPage /></ProtectedRoute></Layout>} />
        <Route path="/symptoms" element={<Layout><ProtectedRoute><SymptomsPage /></ProtectedRoute></Layout>} />
        <Route path="/results" element={<Layout><ProtectedRoute><ResultsPage /></ProtectedRoute></Layout>} />
        <Route path="/history" element={<Layout><ProtectedRoute><HistoryPage /></ProtectedRoute></Layout>} />
        <Route path="/change-history" element={<Layout><ProtectedRoute><ChangeHistoryPage /></ProtectedRoute></Layout>} />
        <Route path="/analytics" element={<Layout><ProtectedRoute><AnalyticsPage /></ProtectedRoute></Layout>} />
        {/* ↑ AnalyticsPage: not in nav, reachable directly at /analytics.
            Reserved for a future admin menu — do not remove. */}
        <Route path="/insights" element={<Layout><ProtectedRoute><InsightsPage /></ProtectedRoute></Layout>} />
        <Route path="/mental-health" element={<Layout><ProtectedRoute><MentalHealthPage /></ProtectedRoute></Layout>} />
        <Route path="/health-card" element={<Layout><ProtectedRoute><HealthCardPage /></ProtectedRoute></Layout>} />
        <Route path="/admin/login" element={<AdminLayout fullBleed><AdminLoginPage /></AdminLayout>} />
        <Route path="/support-center" element={<Layout><ProtectedRoute><SupportCenterPage /></ProtectedRoute></Layout>} />
        <Route path="/emergency-guide" element={<EmergencyGuidePage />} />
        <Route path="/emergency-guide/:slug" element={<EmergencyGuideDetailPage />} />
        <Route path="/admin/manage" element={
          <AdminLayout>
            <AdminProtectedRoute requireSuperAdmin>
             <AdminManagementPage />
           </AdminProtectedRoute>
          </AdminLayout>
} />
        <Route path="/admin/patients" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminPatientsPage />
            </AdminProtectedRoute>
          </AdminLayout>
} />
        <Route path="/admin/dashboard" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminDashboardPage />
            </AdminProtectedRoute>
          </AdminLayout>
} />
        <Route path="/admin/issues" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminIssuesPage />
          </AdminProtectedRoute>
        </AdminLayout>
} />
        <Route path="/admin/emergency-logs" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminEmergencyLogsPage />
            </AdminProtectedRoute>
          </AdminLayout>
} />
        <Route path="/admin/feedback" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminFeedbackPage />
            </AdminProtectedRoute>
          </AdminLayout>
} />
        <Route path="/admin/activity" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminActivityPage />
            </AdminProtectedRoute>
          </AdminLayout>
} />
        <Route path="/admin/security" element={
          <AdminLayout>
            <AdminProtectedRoute>
              <AdminSecurityPage />
            </AdminProtectedRoute>
          </AdminLayout>
} />

      </Routes>
    </BrowserRouter>
  );
}