import { ErrorState, Skeleton } from "./components/States";
import { Ablations } from "./features/ablations/Ablations";
import { Designs } from "./features/designs/Designs";
import { Judges } from "./features/judges/Judges";
import { Latency } from "./features/latency/Latency";
import { LockScreens } from "./features/lockscreen/LockScreens";
import { Release } from "./features/release/Release";
import { num } from "./lib/format";
import { useSnapshot } from "./lib/useSnapshot";
import styles from "./App.module.css";

export function App() {
  const load = useSnapshot();
  if (load.state === "loading") {
    return (
      <main className={styles.page}>
        <Skeleton lines={2} />
        <Skeleton tall />
        <Skeleton lines={4} />
      </main>
    );
  }
  if (load.state === "error") {
    return (
      <main className={styles.page}>
        <ErrorState message={load.message} onRetry={load.retry} />
      </main>
    );
  }
  const d = load.data;
  const s = d.designs.shipyard!;
  const llm = d.designs.llm_alone!;
  const tpl = d.designs.templates!;
  return (
    <main className={styles.page}>
      <header className={styles.hero}>
        <h1>Pushes people open, that never say the wrong thing</h1>
        <p className={styles.lede}>
          Model-written pushes got {(s.opens_per_user / tpl.opens_per_user).toFixed(1)}× the opens of hand-written templates across {num(d.users)} simulated
          users. Against a model writing alone, unsafe medical claims fell from {num(llm.unsafe_per_100k)} to {num(s.unsafe_per_100k)} per 100k pushes, and
          sensitive words on a locked phone from {num(llm.privacy_per_100k)} to {num(s.privacy_per_100k)}.
        </p>
        <LockScreens examples={d.examples ?? []} />
      </header>
      <Designs data={d} />
      <Ablations data={d} />
      <Judges rows={d.judges ?? []} />
      <Release data={d} />
      <Latency data={d} />
      <footer className={styles.footer}>
        Held-out seeds {d.seeds.join(", ")}, run once, config {d.config_hash}. Users, logs, model behaviour, clinician labels, latencies and prices are simulated
        so every design is scored against a known truth.
      </footer>
    </main>
  );
}
