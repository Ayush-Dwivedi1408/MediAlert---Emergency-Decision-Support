import { useState, useEffect } from "react";
import { useStore } from "../store";
import api from "../api/client";

// Registered admin email: shown read-only, and changed ONLY through a verified flow:
// current password + a 6-digit code e-mailed to the NEW address. The old address stays registered until the code
// is confirmed, and receives a warning notice afterwards. Password-reset codes always go to this registered address.
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const fmt = (sec) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;

export default function AdminEmailSection() {
  const { adminToken, adminUser, setAdmin } = useStore();
  const [mode, setMode] = useState("view");   // view | enter | code
  const [newEmail, setNewEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [cooldown, setCooldown] = useState(0);
  const [left, setLeft] = useState(0);

  const running = cooldown > 0 || left > 0;
  useEffect(() => {
    if (!running) return undefined;
    const id = setInterval(() => {
      setCooldown(v => (v > 0 ? v - 1 : 0));
      setLeft(v => (v > 0 ? v - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, [running]);

  const s = {
    card:   { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 14, padding: 20, marginBottom: 16 },
    h3:     { fontSize: 15, fontWeight: 700, color: "var(--text)", marginBottom: 6 },
    note:   { fontSize: 12, color: "var(--muted)", marginBottom: 12, lineHeight: 1.5 },
    label:  { display: "block", fontSize: 12, fontWeight: 600, color: "var(--muted)", marginBottom: 6 },
    input:  { width: "100%", padding: "10px 12px", borderRadius: 10, border: "1px solid var(--border)", background: "var(--input-bg)", color: "var(--text)", fontSize: 14, marginBottom: 12, outline: "none", boxSizing: "border-box" },
    box:    { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, padding: "10px 12px", borderRadius: 10, border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)", fontSize: 14, marginBottom: 10 },
    badge:  { fontSize: 11, fontWeight: 700, color: "#22C55E", background: "#22C55E15", padding: "2px 8px", borderRadius: 20, whiteSpace: "nowrap" },
    btn:    { padding: "10px 18px", borderRadius: 10, border: "none", background: "var(--accent)", color: "#fff", fontSize: 13, fontWeight: 700, cursor: "pointer" },
    btn2:   { padding: "10px 18px", borderRadius: 10, border: "1px solid var(--border)", background: "transparent", color: "var(--text)", fontSize: 13, fontWeight: 600, cursor: "pointer" },
    err:    { background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)", color: "#EF4444", borderRadius: 10, padding: "8px 12px", fontSize: 13, marginBottom: 12 },
    ok:     { color: "#22C55E", fontSize: 13, marginBottom: 10 },
    row:    { display: "flex", gap: 8, flexWrap: "wrap" },
  };

  const email = adminUser?.email || "";

  function begin() { setMode("enter"); setNewEmail(""); setPassword(""); setCode(""); setError(""); setNotice(""); }

  async function sendCode() {
    const target = newEmail.trim().toLowerCase();
    if (!EMAIL_RE.test(target)) { setError("Please enter a valid email address"); return; }
    if (!password) { setError("Enter your current password to continue"); return; }
    setBusy(true); setError("");
    try {
      const res = await api.admin.emailChange.request(target, password);
      setNewEmail(target); setPassword(""); setCode(""); setCooldown(30); setLeft(res.expires_in_seconds || 300); setMode("code");
    } catch (e) {
      setError(e.message || "Could not send the code. Please try again.");
    }
    setBusy(false);
  }

  async function resend() {
    if (!password) { setMode("enter"); setError("Enter your current password again to request a new code"); return; }
    await sendCode();
  }

  async function confirm() {
    if (!code.trim()) { setError("Enter the 6-digit code from your email"); return; }
    setBusy(true); setError("");
    try {
      const res = await api.admin.emailChange.confirm(code.trim());
      setAdmin(adminToken, { ...adminUser, email: res.email });
      setMode("view"); setNotice("Your registered email was updated. A notice was sent to your previous address.");
    } catch (e) {
      setError(e.message || "Incorrect or expired code. Please try again.");
    }
    setBusy(false);
  }

  return (
    <div style={s.card}>
      <div style={s.h3}>Registered Email</div>
      <div style={s.note}>Password-reset codes are always sent to this address. Changing it needs your current password and a code sent to the new address.</div>
      {error && <div style={s.err}>{error}</div>}
      {notice && <div style={s.ok}>{notice}</div>}

      {mode === "view" && (
        <>
          <div style={s.box}><span>{email || "—"}</span><span style={s.badge}>✓ Registered</span></div>
          <button style={s.btn2} onClick={begin}>Change email</button>
        </>
      )}

      {mode === "enter" && (
        <>
          <label style={s.label}>New email address</label>
          <input style={s.input} type="email" autoComplete="off" placeholder="name@example.com" value={newEmail} onChange={e => setNewEmail(e.target.value)} />
          <label style={s.label}>Current password</label>
          <input style={s.input} type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} />
          <div style={s.row}>
            <button style={s.btn} onClick={sendCode} disabled={busy}>{busy ? "Sending..." : "Send code"}</button>
            <button style={s.btn2} onClick={() => { setMode("view"); setError(""); }}>Cancel</button>
          </div>
        </>
      )}

      {mode === "code" && (
        <>
          <div style={s.note}>We sent a code to <strong>{newEmail}</strong>. Your registered email changes only after you enter it.</div>
          <label style={s.label}>Verification code</label>
          <input
            style={{ ...s.input, textAlign: "center", letterSpacing: 6, fontSize: 18, fontWeight: 700 }}
            inputMode="numeric" maxLength={6} placeholder="6-digit code" value={code}
            onChange={e => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
          />
          <div style={s.note}>{left > 0 ? `Code expires in ${fmt(left)}` : "This code has expired. Please request a new one."}</div>
          <div style={s.row}>
            <button style={s.btn} onClick={confirm} disabled={busy || left === 0}>{busy ? "Verifying..." : "Confirm"}</button>
            <button style={s.btn2} onClick={resend} disabled={busy || cooldown > 0}>{cooldown > 0 ? `Resend in ${cooldown}s` : "Resend code"}</button>
            <button style={s.btn2} onClick={() => { setMode("view"); setError(""); }}>Cancel</button>
          </div>
        </>
      )}
    </div>
  );
}
