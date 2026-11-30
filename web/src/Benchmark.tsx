import { useMemo, useState } from "react";
import type { BenchJob, BenchRow, Meta, Summary, TagRow } from "./api";

type Props = {
  meta: Meta | null;
  datasetKey: string;
  setDatasetKey: (key: string) => void;
  limit: number;
  setLimit: (n: number) => void;
  bench: BenchJob | null;
  onRun: () => void;
  onStop: () => void;
  onReplay: (row: BenchRow) => void;
};

const pct = (v: number, d = 1) => `${(v * 100).toFixed(d)}%`;
const FILTERS: [string, string, (r: BenchRow) => boolean][] = [
  ["all", "All", () => true],
  ["early", "Picked early", (r) => r.early_words > 0],
  ["end", "At the end", (r) => r.correct && r.early_words === 0 && !r.wrong_commits],
  ["wrong", "Wrong final", (r) => !r.correct],
  ["wc", "Wrong commit", (r) => r.wrong_commits > 0],
  ["waste", "Wasted search", (r) => r.wasted > 0],
];
const BINS: [string, (n: number) => boolean][] = [
  ["at end", (n) => n === 0],
  ["1", (n) => n === 1],
  ["2", (n) => n === 2],
  ["3", (n) => n === 3],
  ["4", (n) => n === 4],
  ["5", (n) => n === 5],
  ["6–7", (n) => n >= 6 && n <= 7],
  ["8+", (n) => n >= 8],
];
const TAG_NAME: Record<string, string> = {
  plain: "Clean requests",
  late_constraint: "Late constraints",
  correction: "Corrections",
  code_mixed: "Hinglish",
};
const tagName = (t: string) => TAG_NAME[t] ?? t.replaceAll("_", " ");

function Play() {
  return <img className="ui-icon" src="/assets/icons/play.png" width={16} height={16} alt="" aria-hidden="true" />;
}

function Breakdown({ rows, sum, base, S }: { rows: BenchRow[]; sum: Summary; base: Summary | null; S: Meta["scoring"] }) {
  const n = Math.max(1, rows.length);
  const A = {
    c: (100 * S.W_CORRECT * rows.filter((r) => r.correct).length) / n,
    e: (100 * S.W_EARLY * rows.reduce((a, r) => a + r.early_share, 0)) / n,
    w: (100 * S.P_WRONG * rows.reduce((a, r) => a + r.wrong_commits, 0)) / n,
    x: (100 * S.P_WASTE * rows.reduce((a, r) => a + Math.min(r.wasted, S.WASTE_CAP), 0)) / n,
  };
  const B = base
    ? {
        c: 100 * S.W_CORRECT * base.accuracy,
        e: 100 * S.W_EARLY * base.early_share,
        w: (100 * S.P_WRONG * base.wrong_commits) / base.requests,
        x: 100 * S.P_WASTE * base.wasted,
      }
    : null;
  const max = 100 * (S.W_CORRECT + S.W_EARLY);
  const w = (v: number) => `${(100 * Math.max(0, v)) / max}%`;
  const bar = (P: typeof A, label: string, total: number) => {
    const neg = P.w + P.x;
    return (
      <div className="brk-row" key={label}>
        <b>{label}</b>
        <div className="brk-bar">
          <span className="seg-c" style={{ left: 0, width: w(P.c) }} title={`Correct final answers: ${P.c.toFixed(2)} pts`} />
          <span className="seg-e" style={{ left: w(P.c), width: w(P.e) }} title={`Earliness: ${P.e.toFixed(2)} pts`} />
          {neg > 0.0001 && (
            <span
              className="seg-w"
              style={{ left: w(P.c + P.e - neg), width: w(neg) }}
              title={`Penalties: −${P.w.toFixed(2)} wrong commits, −${P.x.toFixed(2)} wasted searches`}
            />
          )}
        </div>
        <b className="brk-total">{total.toFixed(1)}</b>
      </div>
    );
  };
  return (
    <>
      <div className="brk-legend">
        <span><i className="seg-c" />Correct answers</span>
        <span><i className="seg-e" />Earliness</span>
        <span><i className="seg-w" />Penalties (taken back)</span>
      </div>
      {bar(A, "Nexora", sum.score)}
      {B && base && bar(B, "Baseline", base.score)}
      <div className="brk-axis">
        {[0, 25, 50, 75, max].map((t) => (
          <span key={t}>{t}</span>
        ))}
      </div>
      <p className="brk-eq">
        {A.c.toFixed(2)} correct + {A.e.toFixed(2)} early − {A.w.toFixed(2)} wrong − {A.x.toFixed(2)} wasted ={" "}
        <b>{(A.c + A.e - A.w - A.x).toFixed(2)}</b>
      </p>
      <p className="subtle">
        Maximum is {max}: every answer right and committed on the first word. The baseline only answers at the
        end, so it can't earn earliness.
      </p>
    </>
  );
}

function TagTable({ job }: { job: BenchJob }) {
  const baseByTag = new Map((job.baseline_by_tag ?? []).map((t) => [t.tag, t]));
  const rows: TagRow[] = job.by_tag ?? [];
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Type</th>
            <th>n</th>
            <th>Accuracy</th>
            <th>Wrong</th>
            <th>Earliness</th>
            <th>Score vs baseline</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => {
            const b = baseByTag.get(t.tag);
            return (
              <tr key={t.tag}>
                <td>
                  <strong>{tagName(t.tag)}</strong>
                </td>
                <td>{t.requests}</td>
                <td>{pct(t.accuracy)}</td>
                <td className={t.wrong_commits ? "bad-text" : ""}>{t.wrong_commits}</td>
                <td>{t.early_words.toFixed(2)} words</td>
                <td>
                  <div className="minibar-row">
                    <span>{t.score.toFixed(1)}</span>
                    <div className="minibar">
                      <b style={{ width: `${Math.max(0, Math.min(100, t.score))}%` }} />
                      {b && <u style={{ left: `${Math.max(0, Math.min(100, b.score))}%` }} title={`baseline ${b.score.toFixed(1)}`} />}
                    </div>
                    <small>{b ? b.score.toFixed(1) : ""}</small>
                  </div>
                </td>
              </tr>
            );
          })}
          {!rows.length && (
            <tr>
              <td colSpan={6} className="subtle">
                Not available for a stopped run.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

function Requests({ rows, onReplay, job }: { rows: BenchRow[]; onReplay: (r: BenchRow) => void; job: BenchJob }) {
  const [filt, setFilt] = useState("all");
  const [tag, setTag] = useState("");
  const [find, setFind] = useState("");
  const [page, setPage] = useState(1);
  const tags = useMemo(() => [...new Set(rows.flatMap((r) => (r.tags.length ? r.tags : ["plain"])))].sort(), [rows]);
  const test = FILTERS.find((f) => f[0] === filt)![2];
  const q = find.trim().toLowerCase();
  const shown = rows.filter(
    (r) =>
      test(r) &&
      (!tag || (tag === "plain" ? !r.tags.length : r.tags.includes(tag))) &&
      (!q ||
        r.text.toLowerCase().includes(q) ||
        r.id.toLowerCase().includes(q) ||
        r.target.toLowerCase() === q ||
        String(r.final).toLowerCase() === q),
  );
  const per = 25;
  const pages = Math.max(1, Math.ceil(shown.length / per));
  const at = Math.min(page, pages);
  const slice = shown.slice((at - 1) * per, at * per);
  function download() {
    const keep = ["id", "tags", "words", "target", "final", "correct", "commits", "wrong_commits", "early_words", "early_share", "oracle_share", "searches", "wasted", "score", "filters_reported", "filters_gold"];
    const body = rows.map((r) => JSON.stringify(Object.fromEntries(keep.map((k) => [k, r[k]])))).join("\n") + "\n";
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([body], { type: "application/x-ndjson" }));
    a.download = `results_${job.dataset}.jsonl`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  return (
    <div className="trace-table">
      <div className="section-heading">
        <h2>
          Every request <span className="subtle">click one to replay it in the Test Lab</span>
        </h2>
      </div>
      <div className="req-tools">
        <div className="req-seg">
          {FILTERS.map(([key, label, fn]) => (
            <button
              key={key}
              className={filt === key ? "on" : ""}
              onClick={() => {
                setFilt(key);
                setPage(1);
              }}
            >
              {label} <em>{rows.filter(fn).length}</em>
            </button>
          ))}
        </div>
        <select
          value={tag}
          onChange={(e) => {
            setTag(e.target.value);
            setPage(1);
          }}
          aria-label="Request type"
        >
          <option value="">All types</option>
          {tags.map((t) => (
            <option key={t} value={t}>
              {tagName(t)}
            </option>
          ))}
        </select>
        <input
          value={find}
          onChange={(e) => {
            setFind(e.target.value);
            setPage(1);
          }}
          placeholder="Search text or product id"
          spellCheck={false}
          aria-label="Search requests"
        />
        <button className="outline-button" onClick={download}>
          Download log (.jsonl)
        </button>
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Id</th>
              <th>
                Request <span className="subtle">(green = word it committed on)</span>
              </th>
              <th>Target</th>
              <th>Final</th>
              <th>Commit</th>
              <th>Searches</th>
              <th>Score</th>
            </tr>
          </thead>
          <tbody>
            {slice.map((r) => (
              <tr className="click-row" key={r.id} onClick={() => onReplay(r)}>
                <td className="mono">{r.id}</td>
                <td className="req-text">
                  {r.word_list.map((w, i) => (
                    <span
                      key={i}
                      className={r.first_commit && i + 1 === r.first_commit ? "commit-word" : r.first_commit && i + 1 > r.first_commit ? "after-word" : ""}
                    >
                      {w}{" "}
                    </span>
                  ))}
                  {r.tags.length > 0 && <em className="tag-pill">{r.tags.map(tagName).join(", ")}</em>}
                </td>
                <td className="mono">{r.target}</td>
                <td className={`mono ${r.correct ? "ok-text" : "bad-text"}`}>
                  {r.correct ? "Correct" : "Wrong"} {r.final ?? "–"}
                </td>
                <td>
                  {r.first_commit ? `${r.first_commit}/${r.words}` : "–"}
                  {r.wrong_commits > 0 && <span className="bad-text"> wrong ×{r.wrong_commits}</span>}
                </td>
                <td>{r.searches}</td>
                <td className={r.score < 0 ? "bad-text" : ""}>{(100 * r.score).toFixed(1)}</td>
              </tr>
            ))}
            {!slice.length && (
              <tr>
                <td colSpan={7} className="subtle" style={{ textAlign: "center", padding: 24 }}>
                  No requests match.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="req-pager">
        <span className="subtle">
          {shown.length} request{shown.length === 1 ? "" : "s"} · page {at} of {pages}
        </span>
        <button className="outline-button" disabled={at <= 1} onClick={() => setPage(at - 1)}>
          Prev
        </button>
        <button className="outline-button" disabled={at >= pages} onClick={() => setPage(at + 1)}>
          Next
        </button>
      </div>
    </div>
  );
}

export function Benchmark({ meta, datasetKey, setDatasetKey, limit, setLimit, bench, onRun, onStop, onReplay }: Props) {
  const running = bench?.status === "running" || bench?.status === "baseline";
  const dataset = meta?.datasets.find((d) => d.key === datasetKey);
  const S = meta?.scoring ?? { W_CORRECT: 0.4, W_EARLY: 0.6, P_WRONG: 1, P_WASTE: 0.02, WASTE_CAP: 10 };
  const sum = bench?.status === "cancelled" ? bench.running : (bench?.summary ?? null);
  const base = bench?.status === "cancelled" ? null : (bench?.baseline ?? null);
  const rows = bench?.rows ?? [];
  const finished = !!bench && !running && !!sum && bench.status !== "error";
  const last = rows[rows.length - 1];
  const delta = (a: number, b: number, d: number) => {
    const x = a - b;
    return (
      <>
        <b className={x >= 0 ? "up" : "dn"}>
          {x >= 0 ? "+" : ""}
          {x.toFixed(d)}
        </b>{" "}
        vs baseline {b.toFixed(d)}
      </>
    );
  };
  const ok = rows.filter((r) => r.correct);
  const counts = BINS.map(([, fn]) => ok.filter((r) => fn(r.early_words)).length);
  const top = Math.max(1, ...counts);

  return (
    <section className="workspace">
      <div className="eyebrow">MEASURE WHAT MATTERS</div>
      <h1>
        Ahead, by the numbers<span>.</span>
      </h1>
      <p>Score a whole set, the way the organisers will.</p>
      <div className="benchmark-controls">
        <label>
          Request set
          <select value={datasetKey} disabled={running} onChange={(e) => setDatasetKey(e.target.value)}>
            {(meta?.datasets ?? [{ key: "dev", name: "Official dev set", n: 300, note: "" }]).map((d) => (
              <option key={d.key} value={d.key}>
                {d.name} · {d.n}
              </option>
            ))}
          </select>
        </label>
        <label>
          How many
          <select value={limit} disabled={running} onChange={(e) => setLimit(Number(e.target.value))}>
            <option value={0}>All</option>
            <option value={50}>First 50</option>
            <option value={100}>First 100</option>
          </select>
        </label>
        <button className="outline-button" disabled={!running} onClick={onStop}>
          Stop
        </button>
        <button className="primary" disabled={running} onClick={onRun}>
          <Play />
          {running ? "Running…" : "Run benchmark"}
        </button>
      </div>
      {dataset?.note && <p className="subtle">{dataset.note}</p>}

      {running && bench && (
        <div className="bench-progress-card">
          <div className="benchmark-progress">
            <i style={{ width: `${bench.total ? (bench.done / bench.total) * 100 : 0}%` }} />
          </div>
          <div className="prog-row">
            <span>
              <b>{bench.done}</b> of {bench.total} requests
            </span>
            {bench.running && (
              <span>
                score so far <b>{bench.running.score.toFixed(1)}</b> · wrong commits <b>{bench.running.wrong_commits}</b>
              </span>
            )}
            <span className="subtle">{bench.elapsed.toFixed(1)}s</span>
          </div>
          <div className="ticker">
            {bench.status === "baseline"
              ? "Agent done. Scoring the organisers' baseline on the same requests…"
              : last
                ? `${last.correct ? "Correct" : "Wrong"} · ${last.id}  ${last.text}`
                : "Starting…"}
          </div>
        </div>
      )}

      {!bench && (
        <div className="bench-empty">
          <h3>Nothing scored yet</h3>
          <p>
            Pick a set and press Run. It replays every request one word at a time through the agent and scores it
            with the same functions <code>evaluate.py</code> uses, then scores the organisers' baseline on the same
            requests.
          </p>
        </div>
      )}
      {bench?.status === "error" && <p className="bad-text">Benchmark failed: {bench.error}</p>}

      {finished && sum && bench && (
        <>
          <div className="metric-grid kpis">
            <div className="metric-card lead">
              <span>Score</span>
              <strong>{sum.score.toFixed(1)}</strong>
              <small>{base ? delta(sum.score, base.score, 1) : "baseline not run"}</small>
            </div>
            <div className="metric-card">
              <span>Accuracy</span>
              <strong>{pct(sum.accuracy)}</strong>
              <small>
                {base ? (
                  sum.accuracy >= base.accuracy ? (
                    <>
                      <b className="up">not below</b> baseline {pct(base.accuracy)}
                    </>
                  ) : (
                    <>
                      <b className="dn">BELOW</b> baseline {pct(base.accuracy)}
                    </>
                  )
                ) : (
                  "Correct final matches"
                )}
              </small>
            </div>
            <div className="metric-card">
              <span>Wrong commits</span>
              <strong>
                {sum.wrong_commits} <em>in {sum.requests_with_wrong_commit} req</em>
              </strong>
              <small>
                {sum.wrong_commits === 0 ? <b className="up">target is zero</b> : <b className="dn">each costs {S.P_WRONG} point</b>}
              </small>
            </div>
            <div className="metric-card">
              <span>Earliness</span>
              <strong>
                {sum.early_words.toFixed(2)} <em>words</em>
              </strong>
              <small>
                before the end on average · {pct(sum.early_share)} of the request
                {sum.oracle_share != null ? ` · best possible ${pct(sum.oracle_share)}` : ""}
              </small>
            </div>
            <div className="metric-card">
              <span>Searches per request</span>
              <strong>{sum.searches.toFixed(2)}</strong>
              <small>
                wasted {sum.wasted.toFixed(2)} · costs{" "}
                {((100 * S.P_WASTE * rows.reduce((a, r) => a + Math.min(r.wasted, S.WASTE_CAP), 0)) / Math.max(1, rows.length)).toFixed(2)} points
                {base ? ` · baseline ${base.searches.toFixed(2)}` : ""}
              </small>
            </div>
            {bench.latency && (
              <div className="metric-card">
                <span>Time per word</span>
                <strong>
                  {bench.latency.mean_ms.toFixed(2)} <em>ms</em>
                </strong>
                <small>
                  p95 {bench.latency.p95_ms.toFixed(2)} ms over {bench.latency.words.toLocaleString("en-IN")} words
                </small>
              </div>
            )}
          </div>

          <div className="chart-grid">
            <div className="chart-card">
              <h2>Where the score comes from</h2>
              <Breakdown rows={rows} sum={sum} base={base} S={S} />
            </div>
            <div className="chart-card">
              <h2>How early it picked</h2>
              <p>Correct requests, words left when it committed</p>
              <div className="histogram">
                {counts.map((c, i) => (
                  <div
                    key={i}
                    className={i === 0 ? "end" : ""}
                    title={`${c} request${c === 1 ? "" : "s"} (${((100 * c) / Math.max(1, ok.length)).toFixed(0)}%) ${
                      i === 0
                        ? "answered on the last word, no early commit"
                        : `committed ${BINS[i][0]} word${BINS[i][0] === "1" ? "" : "s"} before the end`
                    }`}
                  >
                    <b>{c}</b>
                    <i style={{ height: `${Math.max(3, (100 * c) / top)}%` }} />
                    <small>{BINS[i][0]}</small>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="chart-grid">
            <div className="chart-card">
              <h2>By request type</h2>
              <TagTable job={bench} />
              {bench.filter_accuracy && (
                <>
                  <p className="subtle" style={{ marginTop: 18 }}>
                    Filters it reported at the last word vs the gold ones ({bench.filter_accuracy.n} requests)
                  </p>
                  <div className="acc-pills">
                    {Object.entries(bench.filter_accuracy.acc).map(([k, v]) => (
                      <span className={v >= 0.999 ? "ok" : v >= 0.95 ? "n" : "hold"} key={k}>
                        {k.replace("_", " ")} {pct(v)}
                      </span>
                    ))}
                  </div>
                </>
              )}
            </div>
            <div className="chart-card how">
              <h2>How each request is scored</h2>
              <p>
                For each request, from <code>evaluate.py</code>:
              </p>
              <pre className="eq">
{`score = (${S.W_CORRECT} + ${S.W_EARLY} × words_left / words, if final is right)
      − ${S.P_WRONG} × wrong commits
      − ${S.P_WASTE} × searches after the first (max ${S.WASTE_CAP})`}
              </pre>
              <p>Earliness only counts if there were no wrong commits. The set score is the average × 100.</p>
              <p>
                A wrong commit costs {S.P_WRONG}. Committing one word earlier on a 14-word request gains about{" "}
                {(S.W_EARLY / 14).toFixed(3)}. So a pick only pays off when it is right about 96% of the time.
                That's why it picks only when exactly one product is left from a complete search, and the latest
                word can't be the start of a correction.
              </p>
              <p>
                Same numbers from the terminal:{" "}
                <code>
                  python evaluate.py --agent agent.py
                  {bench.dataset !== "dev" && dataset ? ` --data ${(dataset as { path?: string }).path ?? ""}` : ""}
                  {rows.length < bench.total ? ` --limit ${rows.length}` : limit ? ` --limit ${limit}` : ""}
                </code>
              </p>
            </div>
          </div>

          <Requests rows={rows} onReplay={onReplay} job={bench} />
        </>
      )}
    </section>
  );
}
