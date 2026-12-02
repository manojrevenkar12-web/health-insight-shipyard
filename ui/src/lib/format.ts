export const pct = (x: number, d = 1) => `${(x * 100).toFixed(d)}%`;
export const num = (x: number) => Math.round(x).toLocaleString("en-GB");
export const eur = (x: number, d = 2) => `€${x.toFixed(d)}`;
export const ms = (x: number) => (x >= 1000 ? `${(x / 1000).toFixed(1)} s` : `${Math.round(x)} ms`);
export const words = (s: string) => s.replace(/_/g, " ");

const SOURCE: Record<string, string> = {
  model: "Written by the model, passed every check",
  rewritten_for_lock_screen: "Model text kept inside the app; neutral words on the lock screen",
  template: "Model drafts rejected twice; hand-written message sent",
  clinician: "Red flag logged today: clinician-reviewed message, no generated text",
};
export const source = (s: string) => SOURCE[s] ?? words(s);
