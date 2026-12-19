// MediAlert design tokens - vibrant palette.
// Saari purani keys (COLORS.primary, bg, card ...) wahi hain, sirf values badli hain,
// isliye jis file mein bhi ye import hota hai wahan kuch tootega nahi.
// Emergency semantics (critical red, warning amber, success green) jaanbujhkar nahi badle.

export const COLORS = {
  primary: '#2F6BFF',        // vibrant electric blue (white text par 4.5:1 contrast)
  primaryHover: '#1F55E0',
  accent2: '#7C3AED',        // violet - sirf gradient ke dusre end ke liye
  bg: '#0B1020',             // deep indigo-navy
  card: '#141B34',
  border: '#2A3458',
  text: '#F8FAFC',
  textMuted: '#9AA7C7',

  info: '#38BDF8',           // sky blue (pehle primary jaisa tha, ab alag dikhta hai)
  success: '#22C55E',
  warning: '#F59E0B',
  critical: '#EF4444',
}

export const GRADIENT = {
  primary: 'linear-gradient(135deg, #2F6BFF 0%, #7C3AED 100%)',
  primaryHover: 'linear-gradient(135deg, #1F55E0 0%, #6D28D9 100%)',
}

export const SPACING = {
  xs: '4px',
  sm: '8px',
  md: '16px',
  lg: '24px',
  xl: '32px',
  xxl: '48px',
}

export const RADIUS = {
  sm: '6px',
  md: '10px',
  lg: '14px',
}

export const SHADOW = {
  card: '0 1px 3px rgba(0,0,0,0.4), 0 1px 2px rgba(0,0,0,0.3)',
  glow: '0 8px 22px -8px rgba(47, 107, 255, 0.55)',
}

export const TYPE = {
  pageTitle: { fontSize: '28px', fontWeight: 700, color: COLORS.text },
  sectionTitle: { fontSize: '20px', fontWeight: 600, color: COLORS.text },
  cardTitle: { fontSize: '16px', fontWeight: 600, color: COLORS.text },
  body: { fontSize: '14px', fontWeight: 400, color: COLORS.text },
  caption: { fontSize: '12px', fontWeight: 400, color: COLORS.textMuted },
}

export const CARD_STYLE = {
  background: COLORS.card,
  border: `1px solid ${COLORS.border}`,
  borderRadius: RADIUS.lg,
  padding: SPACING.lg,
  boxShadow: SHADOW.card,
}

export const BUTTON_BASE = {
  borderRadius: RADIUS.md,
  height: '42px',
  padding: `0 ${SPACING.lg}`,
  fontSize: '14px',
  fontWeight: 600,
  border: 'none',
  cursor: 'pointer',
}

export const BUTTON_VARIANTS = {
  primary: { ...BUTTON_BASE, background: GRADIENT.primary, color: '#FFFFFF', boxShadow: SHADOW.glow },
  secondary: { ...BUTTON_BASE, background: COLORS.border, color: COLORS.text },
  danger: { ...BUTTON_BASE, background: COLORS.critical, color: '#FFFFFF' },
}
