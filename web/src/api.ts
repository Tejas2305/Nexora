// Thin client for the Python server (app/server.py). Everything the interface shows about
// the agent comes from these calls; nothing is simulated in the browser.

export type Filters = Record<string, string | number>;

export type Step = {
  i: number;
  word: string;
  filters: Filters;
  excluded: Record<string, string[]>;
  confidence: number;
  commit: string | null;
  commit_title: string | null;
  candidates: number | null;
  reason: string | null;
  holding: boolean;
  hold_left: number;
  complete: boolean | null;
  searches: number;
  committed: string | null;
  category_any: string[] | null;
  ids: string[] | null;
};

export type RunResult = {
  steps: Step[];
  final: string | null;
  final_title: string | null;
  final_filters: Filters;
  final_excluded: Record<string, string[]>;
  mismatch: string[];
  searches: number;
  max_searches?: number;
  words: number;
  first_commit: number | null;
  words_saved: number;
  inject: string;
  injected: number;
};

export type Scenario = {
  id: string;
  title: string;
  text: string;
  target: string;
  target_title: string | null;
  inject: string;
  note: string;
};

export type Dataset = { key: string; name: string; note: string; n: number; path?: string };
export type Meta = {
  products: number;
  datasets: Dataset[];
  scoring: { W_CORRECT: number; W_EARLY: number; P_WRONG: number; P_WASTE: number; WASTE_CAP: number };
  config: { max_searches: number };
  inject_modes: string[];
};

export type Summary = {
  requests: number;
  accuracy: number;
  wrong_commits: number;
  requests_with_wrong_commit: number;
  early_words: number;
  early_share: number;
  oracle_share: number | null;
  searches: number;
  wasted: number;
  score: number;
};
export type TagRow = Summary & { tag: string };
export type BenchRow = {
  id: string;
  text: string;
  word_list: string[];
  tags: string[];
  words: number;
  target: string;
  target_title: string | null;
  final: string | null;
  final_title: string | null;
  correct: boolean;
  wrong_commits: number;
  first_commit: number | null;
  early_words: number;
  early_share: number;
  oracle_share: number | null;
  searches: number;
  wasted: number;
  score: number;
  [extra: string]: unknown;
};
export type BenchJob = {
  id: string;
  dataset: string;
  name: string;
  total: number;
  done: number;
  status: "running" | "baseline" | "done" | "cancelled" | "error";
  summary: Summary | null;
  running: Summary | null;
  baseline: Summary | null;
  by_tag: TagRow[] | null;
  baseline_by_tag: TagRow[] | null;
  filter_accuracy: { n: number; acc: Record<string, number> } | null;
  latency: { mean_ms: number; p95_ms: number; words: number } | null;
  error: string | null;
  rows: BenchRow[];
  elapsed: number;
};

async function call<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });
  if (!res.ok) throw new Error(`${path} failed (${res.status})`);
  return res.json() as Promise<T>;
}

export const runAgent = (words: string[], inject = "none", signal?: AbortSignal, maxSearches?: number) =>
  call<RunResult>("/run", { text: words.join(" "), words, inject, ...(maxSearches ? { max_searches: maxSearches } : {}) }, signal);
export const getMeta = () => call<Meta>("/meta");
export const getScenarios = () => call<Scenario[]>("/scenarios");
export const getExample = () =>
  call<{ id: string; text: string; words: string[]; target: string; target_title: string | null }>(
    "/example",
  );
export const startBench = (dataset: string, limit?: number) =>
  call<{ id: string; total: number }>("/bench/start", limit ? { dataset, limit } : { dataset });
export const cancelBench = (id: string) => call<{ ok: boolean }>("/bench/cancel", { id });
export const benchStatus = (id: string, since: number) =>
  call<BenchJob>(`/bench/status?id=${encodeURIComponent(id)}&since=${since}`);
