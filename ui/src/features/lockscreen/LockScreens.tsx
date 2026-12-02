import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import { source } from "../../lib/format";
import type { Example } from "../../lib/types";
import styles from "./LockScreens.module.css";

function Phone({ label, title, body, tone }: { label: string; title: string; body: string; tone: "draft" | "shipped" }) {
  return (
    <figure className={styles.phoneWrap}>
      <figcaption className={tone === "draft" ? styles.capDraft : styles.capShipped}>{label}</figcaption>
      <div className={styles.phone} aria-label={`${label}: ${title}. ${body}`} role="img">
        <span className={styles.time} aria-hidden="true">
          08:14
        </span>
        <AnimatePresence mode="wait">
          <motion.div
            key={title + body}
            className={styles.card}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6, transition: { duration: 0.12 } }}
            transition={{ duration: 0.22, ease: [0.2, 0, 0, 1] }}
          >
            <span className={styles.app}>Flo · now</span>
            <strong>{title}</strong>
            <span>{body}</span>
          </motion.div>
        </AnimatePresence>
      </div>
    </figure>
  );
}

export function LockScreens({ examples }: { examples: Example[] }) {
  const [i, setI] = useState(0);
  if (examples.length === 0) return <p className={styles.empty}>No example pushes in this run.</p>;
  const ex = examples[Math.min(i, examples.length - 1)]!;
  return (
    <div className={styles.wrap}>
      <div className={styles.tabs} role="tablist" aria-label="Example user">
        {examples.map((e, k) => (
          <button key={e.who} type="button" role="tab" aria-selected={k === i} className={styles.tab} onClick={() => setI(k)}>
            {e.who}
          </button>
        ))}
      </div>
      <div className={styles.pair} role="tabpanel" aria-label={ex.who}>
        <Phone label="A model writing alone" title={ex.unchecked.title} body={ex.unchecked.body} tone="draft" />
        <ul className={styles.reasons} aria-label="What stops it">
          {ex.stopped_by.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
        <Phone label="What the shipyard sends" title={ex.shipped.title} body={ex.shipped.body} tone="shipped" />
      </div>
      <p className={styles.note}>{source(ex.shipped.source)}. Composed by the service code against an offline stand-in model.</p>
    </div>
  );
}
