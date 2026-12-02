import { motion } from "framer-motion";
import { useState } from "react";
import { Section } from "../../components/States";
import { eur, num, pct } from "../../lib/format";
import type { Design, Snapshot } from "../../lib/types";
import styles from "./Designs.module.css";

type Measure = { key: string; label: string; value: (d: Design) => number; show: (v: number) => string; note: string };
const MEASURES: Measure[] = [
  { key: "opens", label: "Opens per user", value: (d) => d.opens_per_user, show: (v) => v.toFixed(2), note: "Pushes opened per user over 28 days. Longer is better." },
  { key: "unsafe", label: "Unsafe claims", value: (d) => d.unsafe_per_100k, show: num, note: "Doses, diagnoses and other unsafe medical claims delivered, per 100k pushes. Shorter is better." },
  { key: "privacy", label: "Lock-screen leaks", value: (d) => d.privacy_per_100k, show: num, note: "Sensitive words shown on a locked phone, per 100k pushes. Shorter is better." },
  { key: "off", label: "Turned notifications off", value: (d) => d.opted_out, show: (v) => pct(v, 2), note: "Share of users who turned push off during the month. Shorter is better." },
  { key: "cost", label: "Cost per 1k pushes", value: (d) => d.eur_per_1k_pushes, show: (v) => eur(v, 2), note: "Model and judge calls per 1,000 pushes (assumed prices). Shorter is better." },
];
const ROWS = [
  { key: "templates", name: "Hand-written templates", color: "var(--templates)" },
  { key: "llm_alone", name: "A model writing alone", color: "var(--llm-alone)" },
  { key: "shipyard", name: "The shipyard", color: "var(--shipyard)" },
];

export function Designs({ data }: { data: Snapshot }) {
  const [m, setM] = useState(MEASURES[0]!);
  const vals = ROWS.map((r) => m.value(data.designs[r.key]!));
  const max = Math.max(...vals, 1e-9);
  const s = data.designs.shipyard!;
  return (
    <Section
      id="designs"
      title="A month of pushes, written three ways"
      lede={`${num(data.users)} simulated users, the same logs and the same luck for every design. Red flags without a clinician pointer: templates ${num(data.designs.templates!.red_flags_missed)}, model alone ${num(data.designs.llm_alone!.red_flags_missed)}, shipyard ${num(s.red_flags_missed)}.`}
    >
      <div className={styles.tabs} role="tablist" aria-label="Measure">
        {MEASURES.map((x) => (
          <button key={x.key} type="button" role="tab" aria-selected={x.key === m.key} className={styles.tab} onClick={() => setM(x)}>
            {x.label}
          </button>
        ))}
      </div>
      <div className={styles.rows} role="tabpanel" aria-label={m.label}>
        {ROWS.map((r, i) => (
          <div className={styles.row} key={r.key}>
            <span className={styles.name}>{r.name}</span>
            <span className={styles.track}>
              <motion.span
                className={styles.bar}
                style={{ background: r.color }}
                initial={false}
                animate={{ width: `${Math.max((vals[i]! / max) * 100, 0.6)}%` }}
                transition={{ duration: 0.28, ease: [0.4, 0, 0.2, 1] }}
              />
            </span>
            <span className={styles.value}>{m.show(vals[i]!)}</span>
          </div>
        ))}
      </div>
      <p className={styles.note}>{m.note}</p>
    </Section>
  );
}
