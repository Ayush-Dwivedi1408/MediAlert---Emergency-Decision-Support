import { useNavigate } from "react-router-dom";
import { useStore } from "../store";

// Same vibrant palette as App.jsx / AdminLayout.jsx. Emergency colours (red/amber/green) are not touched.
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

export default function EmergencyGuideLayout({ children }) {
  const { dark } = useStore();
  const navigate = useNavigate();

  return (
    <>
      <style>{dark ? DARK : LIGHT}</style>
      <style>{`
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { background: var(--bg); font-family: 'Inter', system-ui, -apple-system, sans-serif; }
        button { font-family: inherit; }
        button:hover { opacity: 0.88; }
        a { text-decoration: none; }
      `}</style>
      <div style={{
        minHeight: "100vh", color: "var(--text)", backgroundColor: "var(--bg)",
        backgroundImage:
          "radial-gradient(900px 480px at 88% -8%, var(--page-glow-2), transparent 70%), " +
          "radial-gradient(800px 440px at -6% -4%, var(--page-glow-1), transparent 70%)",
        backgroundAttachment: "fixed",
      }}>
        <header style={{
          background: "var(--surface)", borderBottom: "1px solid var(--border)", padding: "0 24px",
          display: "flex", alignItems: "center", justifyContent: "space-between", height: 56,
          boxShadow: "0 1px 0 0 var(--border), 0 8px 24px -16px var(--accent)",
        }}>
          <div onClick={() => navigate("/emergency-guide")} style={{ cursor: "pointer", display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ fontSize: 16 }}>🏥</span>
            <span className="gradient-text" style={{ fontWeight: 800, fontSize: 16, whiteSpace: "nowrap" }}>
              MediAlert — Emergency Guide
            </span>
          </div>
          <button onClick={() => navigate("/")} style={{
            padding: "8px 14px", borderRadius: 10, border: "1px solid var(--border)",
            background: "transparent", color: "var(--text)", cursor: "pointer", fontSize: 12,
          }}>
            ← Back to Login
          </button>
        </header>
        <main style={{ padding: 24, maxWidth: 900, margin: "0 auto" }}>
          {children}
        </main>
      </div>
    </>
  );
}
