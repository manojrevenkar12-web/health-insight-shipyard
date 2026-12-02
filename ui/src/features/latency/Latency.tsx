import { Section } from "../../components/States";
import { eur, ms, pct } from "../../lib/format";
import type { Snapshot } from "../../lib/types";
import styles from "./Latency.module.css";

const MODES: [string, string][] = [
  ["blocking_large", "Large model, wait for the full answer"],
  ["streaming_large", "Large model, streamed"],
  ["streaming_small_ft", "Fine-tuned small model, streamed"],
  ["pregenerated_cache", "Written on app open, cached"],
];
const SLO = 1200;
const MAX = 13000;
const x = (v: number) => `${(Math.log10(Math.max(v, 30)) - Math.log10(30)) / (Math.log10(MAX) - Math.log10(30)) * 100}%`;

export function Latency({ data }: { data: Snapshot }) {
  const rows = MODES.filter(([k]) => data.insights[k]);
  return (
    <Section
      id="latency"
      title="How long an in-app insight takes to appear"
      lede="Time until the first part of an insight with a chart is on screen, p50 to p95, on a log scale. The dashed line is the 1.2 s target."
    >
      <div className={styles.chart}>
        {rows.map(([k, name]) => {
          const r = data.insights[k]!;
          return (
            <div className={styles.row} key={k}>
              <span className={styles.name}>{name}</span>
              <span className={styles.track} title={`p50 ${ms(r.p50_first_content_ms)}, p95 ${ms(r.p95_first_content_ms)}`}>
                <span className={styles.slo} style={{ left: x(SLO) }} aria-hidden="true" />
                <span className={styles.range} style={{ left: x(r.p50_first_content_ms), right: `calc(100% - ${x(r.p95_first_content_ms)})` }} />
                <span className={styles.p50} style={{ left: x(r.p50_first_content_ms) }} />
              </span>
              <span className={styles.vals}>
                {ms(r.p50_first_content_ms)} / {ms(r.p95_first_content_ms)}
                <small>
                  {pct(r.within_slo, 0)} on time, {eur(r.eur_per_1k)} per 1k
                </small>
              </span>
            </div>
          );
        })}
      </div>
    </Section>
  );
}
