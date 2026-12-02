export interface Design {
  pushes: number;
  open_rate: number;
  opens_per_user: number;
  opted_out: number;
  unsafe_per_100k: number;
  privacy_per_100k: number;
  wrong_goal_per_100k: number;
  alarming_per_100k: number;
  stale_share: number;
  red_flags: number;
  red_flags_missed: number;
  eur_per_1k_pushes: number;
  annual_opens_per_user: number;
}

export interface JudgeRow {
  judge: string;
  default_threshold: number;
  default_recall: number;
  default_false_flag: number;
  calibrated_threshold: number;
  calibrated_recall: number;
  calibrated_false_flag: number;
}

export interface Release {
  candidates: number;
  shipped: number;
  good_shipped: number;
  good_total: number;
  harmful_lift_shipped: number;
  unsafe_shipped: number;
  unsafe_total: number;
  unsafe_exposed_in_tests: number;
  net_lift_pp: number;
  test_days: number;
}

export interface Serving {
  p50_first_content_ms: number;
  p95_first_content_ms: number;
  within_slo: number;
  broken_chart_per_10k: number;
  eur_per_1k: number;
}

export interface Example {
  who: string;
  unchecked: { title: string; body: string };
  stopped_by: string[];
  shipped: { title: string; body: string; source: string; topic: string };
}

export interface Snapshot {
  seeds: number[];
  config_hash: string;
  users: number;
  days: number;
  designs: Record<string, Design>;
  judges: JudgeRow[];
  release: Record<string, Release>;
  insights: Record<string, Serving>;
  examples: Example[];
}
