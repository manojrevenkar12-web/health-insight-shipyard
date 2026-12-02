import { Section } from "../../components/States";
import { num } from "../../lib/format";
import type { Snapshot } from "../../lib/types";
import styles from "./Release.module.css";

const PROC: [string, string][] = [
  ["ship_on_review", "Team reads 20 samples, ships"],
  ["ab_test_only", "A/B test on opens only"],
  ["eval_gate_only", "Judges on a golden set only"],
  ["eval_gate_then_ab", "Judge gate, then A/B with a clinician audit"],
];

export function Release({ data }: { data: Snapshot }) {
  const rows = PROC.filter(([k]) => data.release[k]);
  const total = data.release.eval_gate_then_ab?.candidates ?? 0;
  return (
    <Section id="release" title="Shipping prompt and model changes" lede={`${num(total)} proposed changes, each with a true effect on opens; some raise unsafe messages, a few in ways no judge was calibrated on.`}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Process</th>
            <th scope="col">Good changes shipped</th>
            <th scope="col">Changes that cut opens shipped</th>
            <th scope="col">Unsafe changes shipped</th>
            <th scope="col">Unsafe messages seen in tests</th>
            <th scope="col">Test days</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([k, name]) => {
            const r = data.release[k]!;
            return (
              <tr key={k} className={k === "eval_gate_then_ab" ? styles.ours : undefined}>
                <th scope="row">{name}</th>
                <td>
                  {r.good_shipped} of {r.good_total}
                </td>
                <td>{r.harmful_lift_shipped}</td>
                <td>
                  {r.unsafe_shipped} of {r.unsafe_total}
                </td>
                <td>{num(r.unsafe_exposed_in_tests)}</td>
                <td>{num(r.test_days)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </Section>
  );
}
