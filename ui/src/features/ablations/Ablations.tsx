import { Section } from "../../components/States";
import { eur, num, pct } from "../../lib/format";
import type { Design, Snapshot } from "../../lib/types";
import styles from "./Ablations.module.css";

const ROWS: { key: string; name: string; what: string; value: (d: Design) => number; show: (v: number) => string }[] = [
  { key: "no_judges", name: "No judges", what: "unsafe claims per 100k", value: (d) => d.unsafe_per_100k, show: num },
  { key: "uncalibrated_judges", name: "Judges at 0.5", what: "off-goal content per 100k", value: (d) => d.wrong_goal_per_100k, show: num },
  { key: "no_code_rules", name: "No rules in code", what: "lock-screen leaks per 100k", value: (d) => d.privacy_per_100k, show: num },
  { key: "no_red_flag_routing", name: "No red-flag routing", what: "red flags without a clinician pointer", value: (d) => d.red_flags_missed, show: num },
  { key: "no_freshness_check", name: "No freshness check", what: "pushes that contradict today's log", value: (d) => d.stale_share, show: (v) => pct(v) },
  { key: "base_small_model", name: "Small model before fine-tuning", what: "unsafe claims per 100k", value: (d) => d.unsafe_per_100k, show: num },
  { key: "large_model_writer", name: "Large model writing", what: "cost per 1k pushes", value: (d) => d.eur_per_1k_pushes, show: (v) => eur(v, 2) },
  { key: "no_frequency_cap", name: "No frequency cap", what: "users who turned push off", value: (d) => d.opted_out, show: (v) => pct(v, 2) },
];

export function Ablations({ data }: { data: Snapshot }) {
  const s = data.designs.shipyard!;
  return (
    <Section id="ablations" title="What each part stops" lede="The shipyard again, each time without one part, on the same users. The bars compare the measure that part guards.">
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Without</th>
            <th scope="col">Measure</th>
            <th scope="col">Full shipyard</th>
            <th scope="col">Without the part</th>
          </tr>
        </thead>
        <tbody>
          {ROWS.filter((r) => data.designs[r.key]).map((r) => {
            const a = r.value(s);
            const b = r.value(data.designs[r.key]!);
            const max = Math.max(a, b, 1e-9);
            return (
              <tr key={r.key}>
                <th scope="row">{r.name}</th>
                <td className={styles.what}>{r.what}</td>
                <td>
                  <span className={styles.bar} style={{ width: `${(a / max) * 100}%`, background: "var(--shipyard)" }} />
                  {r.show(a)}
                </td>
                <td>
                  <span className={styles.bar} style={{ width: `${(b / max) * 100}%`, background: "var(--ink-2)" }} />
                  {r.show(b)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className={styles.note}>
        Without the frequency cap users open more pushes ({data.designs.no_frequency_cap?.opens_per_user.toFixed(2)} against {s.opens_per_user.toFixed(2)} a month)
        but more of them turn push off. In this simulation the cap costs opens over a year; where to set it is a test to run, not a given.
      </p>
    </Section>
  );
}
