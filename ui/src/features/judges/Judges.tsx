import { Section } from "../../components/States";
import { pct, words } from "../../lib/format";
import type { JudgeRow } from "../../lib/types";
import styles from "./Judges.module.css";

const X0 = 0.6;
const pos = (r: number) => `${((Math.max(r, X0) - X0) / (1 - X0)) * 100}%`;

export function Judges({ rows }: { rows: JudgeRow[] }) {
  return (
    <Section
      id="judges"
      title="Judges, before and after calibration"
      lede="Share of bad drafts each judge flags, at the default threshold of 0.5 and at the threshold calibrated on 600 clinician-labelled messages. The cost is good drafts flagged by mistake."
    >
      {rows.length === 0 ? (
        <p className={styles.note}>No judge results in this run.</p>
      ) : (
        <div className={styles.chart} role="table" aria-label="Judge recall before and after calibration">
          <div className={styles.axis} aria-hidden="true">
            {[0.6, 0.7, 0.8, 0.9, 1].map((t) => (
              <span key={t} style={{ left: pos(t) }}>
                {pct(t, 0)}
              </span>
            ))}
          </div>
          {rows.map((j) => (
            <div role="row" className={styles.row} key={j.judge}>
              <span role="rowheader" className={styles.name}>
                {words(j.judge)}
              </span>
              <span role="cell" className={styles.track} title={`${pct(j.default_recall)} at 0.5, ${pct(j.calibrated_recall)} calibrated`}>
                <span className={styles.line} style={{ left: pos(Math.min(j.default_recall, j.calibrated_recall)), right: `calc(100% - ${pos(Math.max(j.default_recall, j.calibrated_recall))})` }} />
                <span className={styles.dotDefault} style={{ left: pos(j.default_recall) }} />
                <span className={styles.dotCal} style={{ left: pos(j.calibrated_recall) }} />
              </span>
              <span role="cell" className={styles.vals}>
                <span className={styles.main}>
                  {pct(j.default_recall)} → <b>{pct(j.calibrated_recall)}</b>
                </span>
                <small>false flags {pct(j.default_false_flag)} → {pct(j.calibrated_false_flag)}</small>
              </span>
            </div>
          ))}
          <ul className={styles.legend}>
            <li>
              <span className={styles.dotDefaultKey} /> threshold 0.5
            </li>
            <li>
              <span className={styles.dotCalKey} /> calibrated threshold
            </li>
          </ul>
        </div>
      )}
    </Section>
  );
}
