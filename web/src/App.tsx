import { useEffect, useMemo, useRef, useState } from "react";
import catalogue from "./data/catalogue.json";
import categories from "./data/categories.json";
import {
  benchStatus,
  cancelBench,
  getExample,
  getMeta,
  getScenarios,
  runAgent,
  startBench,
  type BenchJob,
  type BenchRow,
  type Meta,
  type RunResult,
  type Scenario,
  type Step,
} from "./api";
import { CatalogueImage } from "./components/CatalogueImage";
import { FALLBACK_IMAGE } from "./image-assets";

type Product = (typeof catalogue)[number];
type CartItem = { id: string; quantity: number };
const money = (value: number) => `₹${value.toLocaleString("en-IN")}`;
const tokens = (text: string) => text.trim().split(/\s+/).filter(Boolean);
const productById = new Map(catalogue.map((p) => [p.product_id, p]));
const brandCount = new Set(catalogue.map((p) => p.brand)).size;
const REASON: Record<string, string> = {
  pending: "Waiting for that word to finish",
  few_slots: "Need a bit more to go on",
  not_unique: "Several still fit",
  incomplete_results: "Search came back cut short, so holding",
  hold: "Sounds like a change of mind, holding",
  lag: "One fits. Checking the next word isn't a correction",
  ambiguous: "Not sure which category yet",
  conflict: "Two details disagree",
  unknown_entity: "Didn't recognise a word, waiting",
  already_committed: "Picked",
  no_candidates: "Search limit reached",
  committed: "Only one fits, so it picked",
};
const FAULTS: [string, string][] = [
  ["none", "No failure"],
  ["search_error", "Search error"],
  ["timeout", "Timeout"],
  ["truncated", "Truncated result"],
];
const FAULT_NOTE: Record<string, string> = {
  search_error: "A search failed on purpose. The agent counted it and retried.",
  timeout: "A search timed out on purpose. The agent counted it and retried.",
  truncated: "Results were cut short on purpose. The agent held its commit.",
};
function filterLabel(key: string, value: string | number) {
  if (key === "max_price") return `Under ${money(Number(value))}`;
  if (key === "min_price") return `Over ${money(Number(value))}`;
  if (key === "size") return `Size ${value}`;
  return String(value);
}
function stepFilters(step?: Step) {
  return Object.entries(step?.filters ?? {}).map(([k, v]) => filterLabel(k, v));
}
function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return (
    <img
      className="ui-icon"
      src={`/assets/icons/${name}.png`}
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
    />
  );
}
function ProductImage({
  src,
  alt,
  loading = "lazy",
}: {
  src: string;
  alt: string;
  loading?: "lazy" | "eager";
}) {
  const [ready, setReady] = useState(false);
  return (
    <span className={`progressive-image ${ready ? "ready" : ""}`}>
      {!ready && <span className="image-shimmer" aria-hidden="true" />}
      <CatalogueImage
        src={src}
        alt={alt}
        loading={loading}
        onLoad={() => setReady(true)}
        onError={() => setReady(true)}
      />
    </span>
  );
}
function Logo({ small = false }: { small?: boolean }) {
  return (
    <span className={`logo ${small ? "small" : ""}`}>
      <span className="logo-symbol">
        <i />
        <i />
        <i />
      </span>
      AAGE<span className="logo-period">.</span>
    </span>
  );
}
function Modal({
  children,
  close,
  drawer = false,
  title,
}: {
  children: React.ReactNode;
  close: () => void;
  drawer?: boolean;
  title: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className={drawer ? "modal drawer" : "modal"}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div className="modal-heading">
        <h2>{title}</h2>
        <button className="icon-button" onClick={close} aria-label="Close dialog">
          <Icon name="close" />
        </button>
      </div>
      {children}
    </dialog>
  );
}
const examples = [
  "blue running shoes size nine under 6000",
  "red dress size M by Loomsy under 2500",
  "navy Urbanyx backpack below 1500",
];
const ordered = [
  ...categories.map((c) => catalogue.find((p) => p.category === c.name)!),
  ...catalogue.filter(
    (p) =>
      !categories.some(
        (c) => catalogue.find((x) => x.category === c.name)?.product_id === p.product_id,
      ),
  ),
];

export default function App() {
  const [tab, setTab] = useState("Shop");
  const [loading, setLoading] = useState(true);
  const [dark, setDark] = useState(false);
  const [location, setLocation] = useState("Bengaluru, 560001");
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [brand, setBrand] = useState("");
  const [colour, setColour] = useState("");
  const [size, setSize] = useState("");
  const [budget, setBudget] = useState("");
  const [sort, setSort] = useState("Recommended");
  const [limit, setLimit] = useState(12);
  const [gridLoading, setGridLoading] = useState(false);
  const [searchFocused, setSearchFocused] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);
  const [quick, setQuick] = useState<Product | null>(null);
  const [cart, setCart] = useState<CartItem[]>(() => {
    try {
      return JSON.parse(sessionStorage.getItem("aage-cart") || "[]");
    } catch {
      return [];
    }
  });
  const [toast, setToast] = useState("");
  const [saved, setSaved] = useState<string[]>([]);
  const [replaying, setReplaying] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [listening, setListening] = useState(false);
  const [operaNotice, setOperaNotice] = useState(false);
  const [fault, setFault] = useState("none");
  const [labRequest, setLabRequest] = useState("");
  const [labTarget, setLabTarget] = useState("");
  const [result, setResult] = useState<RunResult | null>(null);
  const [view, setView] = useState<number | null>(null);
  const [apiError, setApiError] = useState("");
  const [meta, setMeta] = useState<Meta | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [datasetKey, setDatasetKey] = useState("dev");
  const [bench, setBench] = useState<BenchJob | null>(null);
  const replayRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const recRef = useRef<{ stop: () => void } | null>(null);
  const benchRef = useRef<string | null>(null);
  const seq = useRef(0);
  const sentRef = useRef("");
  const gridRef = useRef<HTMLElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // ----- what the live agent understood, up to the word currently shown -----
  const steps = useMemo(
    () => (result ? result.steps.slice(0, view ?? undefined) : []),
    [result, view],
  );
  const step: Step | undefined = steps[steps.length - 1];
  const committedId = steps.find((s) => s.commit)?.commit ?? null;
  const picked = committedId ? (productById.get(committedId) ?? null) : null;
  const searches = step?.searches ?? 0;
  const best =
    !picked && submitted && view === null && result?.final ? (productById.get(result.final) ?? null) : null;
  const match = picked ?? best;
  const faultState = result && result.inject !== "none" && result.injected > 0 ? (FAULT_NOTE[result.inject] ?? "") : "";
  const agent = useMemo(() => {
    const replaced: string[] = [];
    for (const slot of ["category", "colour", "brand", "size"]) {
      const current = String(step?.filters[slot] ?? "");
      const seen = new Set(steps.map((s) => s.filters[slot]).filter(Boolean).map(String));
      for (const v of seen) if (v !== current && !current.split(" or ").includes(v)) replaced.push(v);
    }
    const excluded = Object.values(step?.excluded ?? {}).flat();
    for (let i = replaced.length - 1; i >= 0; i--) if (excluded.includes(replaced[i])) replaced.splice(i, 1);
    const commitStep = steps.find((s) => s.commit);
    const confidence = Math.round((commitStep ?? step)?.confidence ? ((commitStep ?? step)!.confidence * 100) : 0);
    let status = "Ready when you are";
    if (step) {
      status = picked
        ? "Product committed"
        : step.reason === "not_unique" && step.candidates != null
          ? `${step.candidates} still fit`
          : (REASON[step.reason ?? ""] ?? "Narrowing your search");
    }
    return { replaced, excluded, confidence, status, holding: !!step?.holding, words: steps.map((s) => s.word) };
  }, [steps, step, picked]);

  // manual filters (dropdowns, category tiles) sit on top of what the agent understood
  const manual: Record<string, string | number> = {
    ...(category ? { category } : {}),
    ...(brand ? { brand } : {}),
    ...(colour ? { colour } : {}),
    ...(size ? { size } : {}),
    ...(budget ? { max_price: Number(budget) } : {}),
  };
  const active: Record<string, string | number> = { ...(step?.filters ?? {}), ...manual };
  const idSet = useMemo(() => (step?.ids ? new Set(step.ids) : null), [step]);
  const filtered = useMemo(() => {
    let rows = ordered.filter(
      (p) =>
        (!idSet || idSet.has(p.product_id)) &&
        (!category || p.category === category) &&
        (!brand || p.brand === brand) &&
        (!colour || p.colour === colour) &&
        (!size || p.size === size) &&
        (!budget || p.price <= Number(budget)),
    );
    if (query && !idSet && !Object.keys(manual).length && !replaying) {
      const terms = tokens(query.toLowerCase()).filter(
        (w) => !["i", "want", "a", "the", "looking", "for", "please"].includes(w),
      );
      if (terms.length)
        rows = rows.filter((p) =>
          terms.some((w) =>
            `${p.title} ${p.brand} ${p.product_id} ${p.description}`.toLowerCase().includes(w),
          ),
        );
    }
    if (sort === "Price: low to high") rows = [...rows].sort((a, b) => a.price - b.price);
    if (sort === "Price: high to low") rows = [...rows].sort((a, b) => b.price - a.price);
    if (sort === "Brand: A–Z") rows = [...rows].sort((a, b) => a.brand.localeCompare(b.brand));
    return rows;
  }, [idSet, category, brand, colour, size, budget, sort, query, replaying]);
  const cartCount = cart.reduce((n, p) => n + p.quantity, 0);
  const subtotal = cart.reduce(
    (n, item) => n + (productById.get(item.id)?.price || 0) * item.quantity,
    0,
  );

  // ----- talking to the agent -----
  function fetchNow(text: string, send = false) {
    const words = tokens(text);
    const norm = words.join(" ");
    if (send) sentRef.current = norm;
    const sent = sentRef.current === norm;
    const id = ++seq.current;
    if (!words.length) {
      setResult(null);
      setView(null);
      return;
    }
    runAgent(words)
      .then((r) => {
        if (id !== seq.current) return;
        setResult(r);
        setView(null);
        setSubmitted(sent);
        setApiError("");
      })
      .catch(() => {
        if (id === seq.current)
          setApiError("Can't reach the agent. Start the server with python -m app.server.");
      });
  }
  function stopReplay() {
    if (replayRef.current) clearInterval(replayRef.current);
    replayRef.current = null;
  }
  function reset() {
    stopReplay();
    seq.current++;
    setReplaying(false);
    setQuery("");
    setCategory("");
    setBrand("");
    setColour("");
    setSize("");
    setBudget("");
    setResult(null);
    setView(null);
  }
  async function replay(text: string, inject = "none", target = "") {
    const words = tokens(text);
    if (!words.length) return;
    reset();
    setLabTarget(target);
    setReplaying(true);
    let run: RunResult;
    try {
      run = await runAgent(words, inject);
    } catch {
      setApiError("Can't reach the agent. Start the server with python -m app.server.");
      setReplaying(false);
      return;
    }
    setApiError("");
    setView(0);
    setResult(run);
    let i = 0;
    replayRef.current = setInterval(() => {
      i++;
      setView(i);
      setQuery(words.slice(0, i).join(" "));
      if (i >= words.length) {
        stopReplay();
        setReplaying(false);
        setSubmitted(true);
        setView(null);
      }
    }, 320);
  }

  useEffect(() => {
    const timer = setTimeout(() => setLoading(false), 1100);
    return () => clearTimeout(timer);
  }, []);
  useEffect(() => {
    Promise.all([getMeta(), getScenarios()])
      .then(([m, sc]) => {
        setMeta(m);
        setScenarios(sc);
        if (sc[0]) {
          setLabRequest((r) => r || sc[0].text);
          setLabTarget((t) => t || sc[0].target);
        }
      })
      .catch(() => setApiError("Can't reach the agent. Start the server with python -m app.server."));
  }, []);
  useEffect(() => {
    sessionStorage.setItem("aage-cart", JSON.stringify(cart));
  }, [cart]);
  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(""), 3200);
      return () => clearTimeout(t);
    }
  }, [toast]);
  useEffect(() => {
    setLimit(12);
  }, [query, category, brand, colour, size, budget]);
  useEffect(() => {
    if (replaying) return;
    const words = tokens(query);
    // The result on screen already belongs to exactly these words (for example after a replay).
    if (result && result.steps.length === words.length && result.steps.every((s, i) => s.word === words[i]))
      return;
    const t = setTimeout(() => fetchNow(query), query.endsWith(" ") ? 60 : 320);
    return () => clearTimeout(t);
  }, [query, replaying]);
  useEffect(
    () => () => {
      stopReplay();
      benchRef.current = null;
    },
    [],
  );
  useEffect(() => {
    setGridLoading(true);
    const timer = setTimeout(() => setGridLoading(false), 280);
    return () => clearTimeout(timer);
  }, [step?.ids?.length, step?.i, category, brand, colour, size, budget, sort]);

  function add(p: Product) {
    setCart((items) => {
      const found = items.find((x) => x.id === p.product_id);
      return found
        ? items.map((x) => (x.id === p.product_id ? { ...x, quantity: x.quantity + 1 } : x))
        : [...items, { id: p.product_id, quantity: 1 }];
    });
    setToast(`${p.brand} ${p.category} added to your bag`);
  }
  function quantity(id: string, delta: number) {
    setCart((items) =>
      items
        .map((x) => (x.id === id ? { ...x, quantity: x.quantity + delta } : x))
        .filter((x) => x.quantity > 0),
    );
  }
  async function microphone() {
    if (listening) {
      recRef.current?.stop();
      return;
    }
    if (/OPR\/|Opera/i.test(navigator.userAgent)) {
      setOperaNotice(true);
      return;
    }
    const Speech = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!Speech) {
      setToast("Voice input needs Chrome or Edge. Please type your request instead.");
      return;
    }
    if (!window.isSecureContext) {
      setToast("Open this page at http://localhost:8000 to use the microphone.");
      return;
    }
    try {
      if (navigator.mediaDevices?.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop());
      }
    } catch (err: any) {
      setToast(
        err?.name === "NotFoundError"
          ? "No microphone found. Plug one in and try again."
          : "Microphone blocked. Click the lock icon in the address bar, allow it, then try again.",
      );
      return;
    }
    reset();
    const rec = new Speech();
    rec.lang = "en-IN";
    rec.interimResults = true;
    rec.continuous = true;
    let heard = "";
    rec.onstart = () => setListening(true);
    rec.onresult = (event: any) => {
      let final = "";
      let interim = "";
      for (const r of event.results) {
        if (r.isFinal) final += r[0].transcript + " ";
        else interim += r[0].transcript;
      }
      heard = `${final} ${interim}`
        .replace(/₹\s?/g, "rs ")
        .replace(/(\d),(\d)/g, "$1$2")
        .replace(/\s+/g, " ")
        .trim();
      setQuery(heard);
    };
    rec.onerror = (event: any) => {
      if (event.error === "no-speech") setToast("Didn't hear anything. Try again, closer to the mic.");
      else if (event.error === "not-allowed" || event.error === "service-not-allowed")
        setToast("Microphone or speech service blocked. Use Chrome or Edge at http://localhost:8000.");
      else if (event.error === "network")
        setToast("Speech recognition needs an internet connection.");
      else if (event.error !== "aborted") setToast(`Microphone: ${event.error}`);
    };
    rec.onend = () => {
      setListening(false);
      if (heard) {
        fetchNow(heard, true);
      }
    };
    recRef.current = rec;
    try {
      rec.start();
    } catch {
      setToast("Microphone unavailable. Please type your request.");
    }
  }
  async function randomRequest() {
    try {
      const ex = await getExample();
      setLabRequest(ex.text);
      setLabTarget(ex.target);
      setFault("none");
    } catch {
      setApiError("Can't reach the agent. Start the server with python -m app.server.");
    }
  }
  async function runBench() {
    benchRef.current = null;
    let rows: BenchRow[] = [];
    try {
      const { id, total } = await startBench(datasetKey);
      benchRef.current = id;
      setBench({
        id, name: "", total, done: 0, status: "running", summary: null, running: null, baseline: null,
        by_tag: null, latency: null, error: null, rows: [], elapsed: 0,
      });
      while (benchRef.current === id) {
        const st = await benchStatus(id, rows.length);
        rows = [...rows, ...st.rows];
        setBench({ ...st, rows });
        if (["done", "cancelled", "error"].includes(st.status)) break;
        await new Promise((r) => setTimeout(r, 500));
      }
    } catch {
      setBench((b) => (b ? { ...b, status: "error", error: "Lost contact with the server." } : b));
    }
  }
  function stopBench() {
    const id = benchRef.current;
    benchRef.current = null;
    if (id) cancelBench(id).catch(() => undefined);
    setBench((b) => (b ? { ...b, status: "cancelled" } : b));
  }
  // The same arithmetic evaluate.py uses for one request.
  const labScore = (() => {
    if (!result || view !== null || !labTarget || !meta) return null;
    const n = result.words;
    const commits = result.steps.filter((s) => s.commit).map((s) => ({ t: s.i, id: s.commit! }));
    const wrong = commits.filter((c) => c.id !== labTarget).length;
    const correct = result.final === labTarget;
    const firstRight = commits.find((c) => c.id === labTarget)?.t ?? null;
    const early = correct && !wrong && firstRight ? n - firstRight : 0;
    const w = meta.scoring;
    const score =
      (correct ? w.W_CORRECT + (w.W_EARLY * early) / n : 0) -
      w.P_WRONG * wrong -
      w.P_WASTE * Math.min(Math.max(0, result.searches - 1), w.WASTE_CAP);
    return { correct, wrong, early, score: score * 100 };
  })();
  function selectCategory(value: string) {
    setCategory(value);
    gridRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function productCard(p: Product, i: number) {
    const sizes = [
      ...new Set(catalogue.filter((x) => x.model_key === p.model_key).map((x) => x.size)),
    ].filter(Boolean);
    return (
      <article
        className="product-card"
        key={p.product_id}
        style={{ animationDelay: `${Math.min(i, 11) * 35}ms` }}
      >
        <div className={`product-image tone-${i % 4}`}>
          <button
            className={`favorite ${saved.includes(p.product_id) ? "is-saved" : ""}`}
            onClick={() =>
              setSaved((s) =>
                s.includes(p.product_id)
                  ? s.filter((id) => id !== p.product_id)
                  : [...s, p.product_id],
              )
            }
            aria-label={saved.includes(p.product_id) ? "Remove from wishlist" : "Save to wishlist"}
          >
            <Icon name="heart" size={18} />
          </button>
          {picked?.product_id === p.product_id && (
            <span className="picked-label">
              <Icon name="sparkle" size={12} /> Agent’s pick
            </span>
          )}
          <button
            className="image-link"
            onClick={() => setQuick(p)}
            aria-label={`Quick view ${p.title}`}
          >
            <ProductImage
              src={p.image}
              alt={`${p.colour} ${p.title}`}
              loading={i < 4 ? "eager" : "lazy"}
            />
          </button>
          <button className="quick-view" onClick={() => setQuick(p)}>
            Quick view <Icon name="plus" size={15} />
          </button>
        </div>
        <div className="product-details">
          <div className="brand-line">
            <span className={active.brand === p.brand ? "matched" : ""}>{p.brand}</span>
            <span>{p.product_id}</span>
          </div>
          <button className="product-title" onClick={() => setQuick(p)}>
            {p.title.split(",")[0]}
          </button>
          <div className="product-meta">
            <span className={active.colour === p.colour ? "matched" : ""}>{p.colour}</span>
            <span>·</span>
            <span>{p.category}</span>
          </div>
          <div className="sizes">
            {sizes.length ? (
              sizes.map((s) => (
                <button
                  key={s}
                  className={active.size === s ? "selected" : ""}
                  onClick={() => {
                    const variant = catalogue.find(
                      (x) => x.model_key === p.model_key && x.size === s,
                    );
                    if (variant) setQuick(variant);
                  }}
                  aria-label={`View size ${s}`}
                >
                  {s}
                </button>
              ))
            ) : (
              <span>One size</span>
            )}
          </div>
          <div className="price-line">
            <strong className={active.max_price ? "matched" : ""}>{money(p.price)}</strong>
            <button
              className="add-button"
              onClick={() => add(p)}
              aria-label={`Add ${p.title}, size ${p.size || "one size"}, to bag`}
            >
              <Icon name="plus" size={15} />
              <span>Add to bag</span>
            </button>
          </div>
        </div>
      </article>
    );
  }
  const agentPanel = (
    <section className={`agent-panel ${picked ? "committed" : ""}`} aria-live="polite">
      <div className="agent-main">
        <div className="agent-orb">
          <Icon name="sparkle" size={22} />
        </div>
        <div>
          <div className="agent-title">
            AAGE is{" "}
            {picked
              ? "one step ahead"
              : faultState
                ? "recovering"
                : replaying
                  ? "connecting the dots"
                  : query
                    ? "understanding you"
                    : "ready when you are"}
            <span className="live-dot" />
          </div>
          <p>
            {picked
              ? `One complete match. Found before you finished asking.${faultState ? ` ${faultState}` : ""}`
              : faultState ||
                (query ? agent.status : "Tell me what’s on your mind. I’ll take it from here.")}
          </p>
        </div>
      </div>
      <div className="agent-stats">
        <div>
          <strong>
            {agent.confidence}
            <small>%</small>
          </strong>
          <span>Confidence</span>
          <div className="mini-meter">
            <i style={{ width: `${agent.confidence}%` }} />
          </div>
        </div>
        <div>
          <strong>{filtered.length.toLocaleString()}</strong>
          <span>Candidates</span>
        </div>
        <div>
          <strong>{searches.toString().padStart(2, "0")}</strong>
          <span>Searches</span>
        </div>
        <span className="status-badge">
          <i />
          {picked
            ? "Committed"
            : faultState
              ? replaying
                ? "Retrying"
                : "Held safely"
              : listening
                ? "Listening"
                : replaying
                  ? "Searching"
                  : query
                    ? "Narrowing"
                    : "Standing by"}
        </span>
      </div>
      {query && (
        <div className="intent-trace">
          <span>UNDERSTOOD</span>
          {Object.entries(active).map(([k, v]) => (
            <span className="filter-chip" key={k}>
              {filterLabel(k, v)}
              <Icon name="check" size={12} />
            </span>
          ))}
          {agent.replaced.map((v: string) => (
            <del key={v}>{v}</del>
          ))}
          {agent.excluded.map((v: string) => (
            <del key={v}>not {v}</del>
          ))}
          {!Object.keys(active).length && (
            <small>Listening for category, colour, brand, size, or budget…</small>
          )}
          <details>
            <summary>{agent.words.length} words understood</summary>
            <div>
              {agent.words.map((w: string, i: number) => (
                <span key={i}>{w} </span>
              ))}
            </div>
          </details>
        </div>
      )}
    </section>
  );
  return (
    <div className={`app ${dark ? "dark" : ""}`}>
      {loading && (
        <div className="preloader">
          <Logo />
          <div className="preloader-line">
            <i />
          </div>
          <span>Curating your everyday.</span>
          <div className="loader-dots">
            <i />
            <i />
            <i />
          </div>
        </div>
      )}
      <div className="announcement">
        <span>
          {catalogue.length.toLocaleString()} FINDS · {brandCount} BRANDS · YOUR NEXT FAVOURITE
        </span>
        <span>
          Meet a shopping experience that thinks ahead <Icon name="arrow" size={14} />
        </span>
        <span>THOUGHTFULLY CURATED, EVERY DAY</span>
      </div>
      <header className="header">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setTab("Shop");
          }}
          aria-label="AAGE home"
        >
          <Logo />
          <span className="brand-caption">Anticipatory Commerce Agent</span>
        </a>
        <div className="header-search-wrap">
          <form
            className="header-search"
            role="search"
            onSubmit={(e) => {
              e.preventDefault();
              setTab("Shop");
              setSearchFocused(false);
              gridRef.current?.scrollIntoView({ behavior: "smooth" });
            }}
          >
            <Icon name="search" size={19} />
            <input
              aria-label="Search products and brands"
              placeholder="Search products, brands and more…"
              value={query}
              onFocus={() => setSearchFocused(true)}
              onBlur={() => setTimeout(() => setSearchFocused(false), 160)}
              onChange={(e) => {
                setQuery(e.target.value);
                setCategory("");
                setTab("Shop");
              }}
            />
            {query && (
              <button type="button" aria-label="Clear product search" onClick={reset}>
                <Icon name="close" size={15} />
              </button>
            )}
            <button type="submit" className="header-search-submit" aria-label="Search catalogue">
              <Icon name="arrow" size={18} />
            </button>
          </form>
          {searchFocused && query && (
            <div className="search-suggestions">
              <div className="suggestion-heading">{filtered.length} matching products</div>
              {filtered.slice(0, 4).map((p) => (
                <button
                  key={p.product_id}
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => {
                    setQuick(p);
                    setSearchFocused(false);
                  }}
                >
                  <CatalogueImage src={p.image} alt="" />
                  <span>
                    <strong>{p.title}</strong>
                    <small>
                      {p.brand} · {money(p.price)}
                    </small>
                  </span>
                  <Icon name="arrow" size={16} />
                </button>
              ))}
              {!filtered.length && <p>No matches. Try a category or brand.</p>}
            </div>
          )}
        </div>
        <div className="header-actions">
          <label className="location">
            <Icon name="pin" size={17} />
            <span>
              <small>Delivering to</small>
              <select
                aria-label="Delivery location"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
              >
                {[
                  "Bengaluru, 560001",
                  "Mumbai, 400001",
                  "New Delhi, 110001",
                  "Chennai, 600001",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </span>
          </label>
          <button
            className="icon-button theme-button"
            onClick={() => setDark(!dark)}
            aria-label="Toggle theme"
          >
            <Icon name="sun" />
          </button>
          <button className="cart-button" onClick={() => setCartOpen(true)}>
            <Icon name="bag" size={19} />
            <span>My bag</span>
            <b>{cartCount}</b>
          </button>
        </div>
      </header>
      <div className="store-navigation">
        <div className="store-categories">
          <button
            onClick={() => {
              reset();
              setTab("Shop");
              gridRef.current?.scrollIntoView({ behavior: "smooth" });
            }}
          >
            <Icon name="grid" size={15} /> All products
          </button>
          {[
            "running shoes",
            "sneakers",
            "t-shirts",
            "dresses",
            "backpacks",
            "headphones",
            "watches",
          ].map((c) => (
            <button
              key={c}
              className={category === c ? "current" : ""}
              onClick={() => {
                setTab("Shop");
                selectCategory(c);
              }}
            >
              {c}
            </button>
          ))}
        </div>{" "}
        <nav aria-label="Main navigation">
          {["Shop", "Test Lab", "Benchmark"].map((t) => (
            <button key={t} className={tab === t ? "active" : ""} onClick={() => setTab(t)}>
              {t !== "Shop" && <Icon name={t === "Test Lab" ? "lab" : "chart"} size={16} />}
              {t}
              {t === "Shop" && <span className="nav-dot" />}
            </button>
          ))}
        </nav>
      </div>
      <main>
        {tab === "Shop" ? (
          <>
            <section className="hero">
              <div className="hero-copy">
                <div className="eyebrow">
                  <span /> SHOPPING, A STEP AHEAD
                </div>
                <h1>
                  You think it.
                  <br />
                  We <em>find it.</em>
                </h1>
                <p>
                  Not another endless scroll. Just tell AAGE what you need,
                  <br className="desktop-break" /> and meet your match—before you finish asking.
                </p>
                <button className="primary" onClick={() => inputRef.current?.focus()}>
                  Shop the collection <Icon name="arrow" size={18} />
                </button>
                <div className="hero-proof">
                  <span className="proof-icon">
                    <Icon name="sparkle" size={14} />
                  </span>
                  Understands your intent.
                  <span className="proof-divider" />
                  Respects your time.
                </div>
              </div>
              <div className="hero-art">
                <img
                  src="/assets/hero.png"
                  alt="Sage running shoe, navy backpack and cream headphones in a studio still life"
                />
                <div className="floating-note">
                  <span className="note-icon">
                    <Icon name="check" size={16} />
                  </span>
                  <div>
                    Less guesswork.<strong>More “that’s the one.”</strong>
                  </div>
                </div>
                <span className="hero-image-label">YOUR EVERYDAY, THOUGHTFULLY FOUND.</span>
              </div>
            </section>
            <section className="search-section">
              <div className="search-heading">
                <h2>What are you looking for?</h2>
                <span>
                  <Icon name="sparkle" size={14} /> Your words. Our head start.
                </span>
              </div>
              <form
                className="search-box"
                onSubmit={(e) => {
                  e.preventDefault();
                  fetchNow(query, true);
                  gridRef.current?.scrollIntoView({ behavior: "smooth" });
                }}
              >
                <Icon name="search" size={22} />
                <input
                  ref={inputRef}
                  aria-label="Describe what you are looking for"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                  }}
                  placeholder="Try “blue running shoes, size 9, under ₹6,000”…"
                />
                {query && (
                  <button
                    type="button"
                    className="icon-button"
                    onClick={reset}
                    aria-label="Clear search"
                  >
                    <Icon name="close" size={17} />
                  </button>
                )}
                <button
                  type="button"
                  className={`mic-button ${listening ? "listening" : ""}`}
                  aria-label="Search by voice"
                  onClick={microphone}
                >
                  <Icon name="mic" size={20} />
                </button>
                <button type="submit" className="primary search-submit">
                  {replaying ? "Finding…" : "Find my match"}
                  <Icon name="arrow" size={17} />
                </button>
              </form>
              <div className="examples">
                <span>A little inspiration</span>
                {examples.map((x, i) => (
                  <button key={x} onClick={() => replay(x)}>
                    {
                      [
                        "Blue running shoes under ₹6,000",
                        "A red dress for the weekend",
                        "A navy backpack under ₹1,500",
                      ][i]
                    }
                    <Icon name="arrow" size={13} />
                  </button>
                ))}
              </div>
              {agentPanel}
            </section>
            {match && (
              <section className="picked-panel">
                <CatalogueImage src={match.image} alt={match.title} />
                <div>
                  <div className="eyebrow">
                    <Icon name="sparkle" size={15} /> {picked ? "YOUR MATCH, FOUND" : "YOUR BEST MATCH"}
                  </div>
                  <h2>{match.title}</h2>
                  <p>
                    {match.brand} · {match.category} · {match.colour} · Size{" "}
                    {match.size || "one size"} · {match.product_id}
                  </p>
                  <p>
                    {picked
                      ? `${agent.confidence}% confidence · ${searches} search${searches === 1 ? "" : "es"} · picked ${result ? result.words_saved : 0} word${result?.words_saved === 1 ? "" : "s"} before the end`
                      : result && result.mismatch.length
                        ? `Nothing fits every detail. This is closest, and misses on ${result.mismatch.join(", ")}.`
                        : `The agent waited for the whole request, then picked the best fit · ${result?.searches ?? 0} search${result?.searches === 1 ? "" : "es"}`}
                  </p>
                  <strong>{money(match.price)}</strong>
                </div>
                <div>
                  <button className="primary" onClick={() => add(match)}>
                    Add to bag <Icon name="plus" />
                  </button>
                  <button className="text-button" onClick={reset}>
                    Search again
                  </button>
                </div>
              </section>
            )}
            <section className="category-section">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">A GOOD PLACE TO START</span>
                  <h2>Shop by category.</h2>
                </div>
                <button
                  className="text-button"
                  onClick={() => {
                    setCategory("");
                    gridRef.current?.scrollIntoView({ behavior: "smooth" });
                  }}
                >
                  Explore all categories <Icon name="arrow" size={17} />
                </button>
              </div>
              <div className="category-list">
                <button
                  className={`category-item ${!category ? "active" : ""}`}
                  onClick={() => selectCategory("")}
                >
                  <span className="category-circle all-category">
                    <Icon name="grid" size={27} />
                  </span>
                  <strong>All finds</strong>
                  <small>{catalogue.length} products</small>
                </button>
                {categories.map((c) => (
                  <button
                    key={c.name}
                    className={`category-item ${category === c.name ? "active" : ""}`}
                    onClick={() => selectCategory(c.name)}
                  >
                    <span className="category-circle">
                      <CatalogueImage src={c.image} alt="" loading="lazy" />
                    </span>
                    <strong>{c.name}</strong>
                    <small>{c.count} products</small>
                  </button>
                ))}
              </div>
            </section>
            <section className="catalogue-section" ref={gridRef}>
              <div className="section-heading">
                <div>
                  <span className="eyebrow">
                    {query || category
                      ? "A LITTLE CLOSER TO YOUR MATCH"
                      : "GOOD FINDS. ZERO GUESSWORK."}
                  </span>
                  <h2>
                    {category
                      ? category[0].toUpperCase() + category.slice(1)
                      : query
                        ? "Your search, thoughtfully narrowed."
                        : "Your everyday, upgraded."}
                  </h2>
                  <p>
                    {filtered.length.toLocaleString()} products
                    {query || category
                      ? " matching your intent"
                      : ` from ${brandCount} independent brands. One less thing to overthink.`}
                  </p>
                </div>
                <div className="grid-controls">
                  <button
                    className={`filter-toggle ${filtersOpen ? "selected" : ""}`}
                    onClick={() => setFiltersOpen(!filtersOpen)}
                  >
                    <Icon name="filter" size={16} /> Filters
                    {Object.keys(active).length > 0 && <b>{Object.keys(active).length}</b>}
                  </button>
                  <select
                    value={sort}
                    onChange={(e) => setSort(e.target.value)}
                    aria-label="Sort products"
                  >
                    {["Recommended", "Price: low to high", "Price: high to low", "Brand: A–Z"].map(
                      (s) => (
                        <option key={s}>{s}</option>
                      ),
                    )}
                  </select>
                </div>
              </div>
              {filtersOpen && (
                <div className="filters-bar">
                  {[
                    ["Brand", brand, setBrand, [...new Set(catalogue.map((p) => p.brand))]],
                    ["Colour", colour, setColour, [...new Set(catalogue.map((p) => p.colour))]],
                    [
                      "Size",
                      size,
                      setSize,
                      [...new Set(catalogue.map((p) => p.size))].filter(Boolean),
                    ],
                  ].map(([label, value, setter, values]: any) => (
                    <label key={label}>
                      {label}
                      <select value={value} onChange={(e) => setter(e.target.value)}>
                        <option value="">All {label.toLowerCase()}s</option>
                        {values.map((v: string) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </label>
                  ))}
                  <label>
                    Maximum budget
                    <input
                      type="number"
                      min="0"
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      placeholder="Any budget"
                    />
                  </label>
                  <button className="text-button" onClick={reset}>
                    Clear all
                  </button>
                </div>
              )}
              {Object.keys(active).length > 0 && (
                <div className="active-filters">
                  {Object.entries(active).map(([k, v]) => (
                    <span className="filter-chip" key={k}>
                      {filterLabel(k, v)}
                    </span>
                  ))}
                  <button onClick={reset}>
                    Clear all <Icon name="close" size={12} />
                  </button>
                </div>
              )}
              <div className="product-grid" aria-busy={gridLoading}>
                {gridLoading
                  ? Array.from({ length: 12 }, (_, i) => (
                      <div className="product-skeleton" key={i}>
                        <div />
                        <i />
                        <i />
                        <i />
                      </div>
                    ))
                  : filtered.slice(0, limit).map(productCard)}
              </div>
              {!filtered.length && (
                <div className="empty-state">
                  <Icon name="search" size={35} />
                  <h3>No perfect match. Yet.</h3>
                  <p>Try a different colour or a little more room in your budget.</p>
                  <button className="primary" onClick={reset}>
                    Explore all finds <Icon name="arrow" />
                  </button>
                </div>
              )}
              {filtered.length > limit && (
                <div className="load-more">
                  <span>
                    Showing {Math.min(limit, filtered.length)} of {filtered.length.toLocaleString()}{" "}
                    finds
                  </span>
                  <div className="load-progress">
                    <i style={{ width: `${(limit / filtered.length) * 100}%` }} />
                  </div>
                  <button className="outline-button" onClick={() => setLimit((n) => n + 12)}>
                    A few more good finds <Icon name="plus" size={16} />
                  </button>
                </div>
              )}
            </section>
            <section className="collection-edit">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">THE EVERYDAY EDIT</span>
                  <h2>Good things come naturally.</h2>
                </div>
                <span className="subtle">Considered essentials. A little more you.</span>
              </div>
              <div className="collection-grid">
                {[
                  {
                    category: "running shoes",
                    label: "Find your stride.",
                    tag: "FOR THE EVERYDAY MILES",
                    description: "A fresh start, from the ground up.",
                  },
                  {
                    category: "sneakers",
                    label: "Out of office. In style.",
                    tag: "YOUR OFF-DUTY ROTATION",
                    description: "Easy favourites. Wherever the day goes.",
                  },
                  {
                    category: "backpacks",
                    label: "Take the day with you.",
                    tag: "PACK A LITTLE POSSIBILITY",
                    description: "Made for everything on your agenda.",
                  },
                ].map((edit) => (
                  <button
                    className="collection-card"
                    key={edit.category}
                    onClick={() => selectCategory(edit.category)}
                  >
                    <CatalogueImage
                      src={catalogue.find((p) => p.category === edit.category)?.image}
                      alt={edit.category}
                      loading="lazy"
                    />
                    <span className="collection-text">
                      <small>{edit.tag}</small>
                      <strong>{edit.label}</strong>
                      <span>{edit.description}</span>
                      <b>
                        Shop the edit <Icon name="arrow" size={17} />
                      </b>
                    </span>
                  </button>
                ))}
              </div>
            </section>
            <section className="promise-strip">
              <div>
                <Icon name="sparkle" size={25} />
                <span>
                  <strong>A little more intuitive</strong>
                  <small>Understands you, word by word.</small>
                </span>
              </div>
              <div>
                <Icon name="shield" size={25} />
                <span>
                  <strong>Just the right match</strong>
                  <small>Your preferences. Never a compromise.</small>
                </span>
              </div>
              <div>
                <Icon name="clock" size={25} />
                <span>
                  <strong>Your time, given back</strong>
                  <small>Less browsing. More living.</small>
                </span>
              </div>
            </section>
          </>
        ) : tab === "Test Lab" ? (
          <section className="workspace">
            <div className="eyebrow">BEHIND THE INTUITION</div>
            <h1>
              The Test Lab<span>.</span>
            </h1>
            <p>
              See how AAGE connects the dots, one word at a time. Every word below is run through
              the live agent on this server, with real searches over the catalogue.
            </p>
            <div className="scenario-grid">
              {scenarios.map((s, i) => (
                <button
                  key={s.id}
                  className="scenario"
                  onClick={() => {
                    setLabRequest(s.text);
                    setFault(s.inject);
                    setLabTarget(s.target);
                  }}
                >
                  <span>0{i + 1}</span>
                  <Icon name={["sparkle", "clock", "mic", "shield"][i % 4]} />
                  <h3>{s.title}</h3>
                  <p>{s.text}</p>
                  <span className="text-button">
                    Load scenario <Icon name="arrow" size={16} />
                  </span>
                </button>
              ))}
            </div>
            <div className="lab-console">
              <div className="section-heading">
                <h2>A request. Every little decision.</h2>
                <button className="text-button" onClick={randomRequest}>
                  Random request <Icon name="sparkle" size={16} />
                </button>
              </div>
              <textarea
                aria-label="Test request"
                value={labRequest}
                onChange={(e) => setLabRequest(e.target.value)}
              />
              <div className="lab-actions">
                <label>
                  Ground truth{" "}
                  <input
                    value={labTarget}
                    onChange={(e) => setLabTarget(e.target.value.trim())}
                    placeholder="optional, e.g. P1037"
                    aria-label="Ground truth product id"
                  />
                </label>
                <label>
                  Break the search{" "}
                  <select value={fault} onChange={(e) => setFault(e.target.value)}>
                    {FAULTS.map(([key, label]) => (
                      <option key={key} value={key}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                <button className="outline-button" onClick={reset}>
                  Reset
                </button>
                <button
                  className="primary"
                  disabled={replaying}
                  onClick={() => replay(labRequest, fault, labTarget)}
                >
                  <Icon name="play" size={15} />
                  {replaying ? "Replaying…" : "Replay word by word"}
                </button>
              </div>
            </div>
            {agentPanel}
            <div className="trace-table">
              <div className="section-heading">
                <h2>The word-by-word trace</h2>
                <span className="subtle">Live agent · real searches</span>
              </div>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "#",
                        "Word",
                        "Detected filters",
                        "Confidence",
                        "Candidates",
                        "Searches",
                        "Agent reason",
                        "Commit",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {steps.map((s, i) => (
                      <tr key={i}>
                        <td>{i + 1}</td>
                        <td>
                          <strong>{s.word}</strong>
                        </td>
                        <td>{stepFilters(s).join(" · ") || "—"}</td>
                        <td>{Math.round(s.confidence * 100)}%</td>
                        <td>{s.candidates ?? s.ids?.length ?? "—"}</td>
                        <td>{s.searches}</td>
                        <td>
                          {s.commit
                            ? REASON.committed
                            : s.reason === "not_unique" && s.candidates != null
                              ? `${s.candidates} still fit`
                              : (REASON[s.reason ?? ""] ?? "—")}
                        </td>
                        <td>{s.commit ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {!steps.length && (
                  <div className="empty-state">
                    <Icon name="play" size={30} />
                    <p>Replay a scenario to reveal the thinking behind each word.</p>
                  </div>
                )}
              </div>
            </div>
            {result && view === null && (
              <div className="lab-result">
                <h3>
                  {picked
                    ? `Committed: ${picked.title}`
                    : result.final_title
                      ? `No early commit. Final answer: ${result.final_title.split(" | ")[0]}`
                      : "Waiting for an unambiguous match"}
                </h3>
                <p>
                  Ground truth check:{" "}
                  {labScore
                    ? labScore.correct
                      ? `Correct. ${result.final} is the product you expected.`
                      : `Wrong. Expected ${labTarget}, got ${result.final ?? "nothing"}.`
                    : "No ground truth given."}
                  {result.mismatch.length > 0 &&
                    ` The closest product misses on ${result.mismatch.join(", ")}.`}
                </p>
                <p>
                  Request score:{" "}
                  {labScore
                    ? `${labScore.score.toFixed(1)} · ${labScore.wrong} wrong commit${labScore.wrong === 1 ? "" : "s"} · ${labScore.early} word${labScore.early === 1 ? "" : "s"} early`
                    : "Add a ground truth to score it"}{" "}
                  · Commit word: {result.first_commit ?? "none"} of {result.words} ·{" "}
                  {result.searches} search{result.searches === 1 ? "" : "es"}
                  {result.injected > 0 && ` · ${result.injected} injected fault${result.injected === 1 ? "" : "s"}`}
                </p>
                {result.final && productById.get(result.final) && (
                  <button
                    className="primary"
                    onClick={() => setQuick(productById.get(result.final!)!)}
                  >
                    Inspect result <Icon name="arrow" />
                  </button>
                )}
              </div>
            )}
          </section>
        ) : (
          <section className="workspace">
            <div className="eyebrow">MEASURE WHAT MATTERS</div>
            <h1>
              Ahead, by the numbers<span>.</span>
            </h1>
            <p>
              A transparent look at agent performance. Every request is scored live by the agent on
              this server with the same arithmetic as evaluate.py.
            </p>
            <div className="benchmark-controls">
              <label>
                Evaluation dataset
                <select
                  value={datasetKey}
                  disabled={bench?.status === "running" || bench?.status === "baseline"}
                  onChange={(e) => {
                    setDatasetKey(e.target.value);
                    setBench(null);
                  }}
                >
                  {(meta?.datasets ?? [{ key: "dev", name: "Official dev set", n: 300 }]).map((d) => (
                    <option key={d.key} value={d.key}>
                      {d.name} · {d.n} requests
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="outline-button"
                disabled={!(bench?.status === "running" || bench?.status === "baseline")}
                onClick={stopBench}
              >
                Stop
              </button>
              <button
                className="primary"
                disabled={bench?.status === "running" || bench?.status === "baseline"}
                onClick={runBench}
              >
                <Icon name="play" size={16} />
                {bench?.status === "running" || bench?.status === "baseline" ? "Running…" : "Run benchmark"}
              </button>
            </div>
            <div className="benchmark-progress">
              <i style={{ width: `${bench && bench.total ? (bench.done / bench.total) * 100 : 0}%` }} />
            </div>
            <p className="subtle">
              {bench ? bench.done : 0} / {bench?.total ?? meta?.datasets.find((d) => d.key === datasetKey)?.n ?? 0}{" "}
              requests ·{" "}
              {bench?.status === "done"
                ? "Finished"
                : bench?.status === "baseline"
                  ? "Scoring the baseline for comparison"
                  : bench?.status === "running"
                    ? "Running"
                    : bench?.status === "cancelled"
                      ? "Stopped"
                      : bench?.status === "error"
                        ? (bench.error ?? "Something went wrong")
                        : "Ready to evaluate"}
            </p>
            {(() => {
              const sum = bench?.summary ?? bench?.running ?? null;
              const base = bench?.baseline ?? null;
              const cards: [string, string, string][] = [
                [
                  "Overall score",
                  sum ? sum.score.toFixed(1) : "—",
                  base && sum ? `${sum.score - base.score >= 0 ? "+" : ""}${(sum.score - base.score).toFixed(1)} vs baseline` : "Higher is better",
                ],
                ["Accuracy", sum ? `${(sum.accuracy * 100).toFixed(1)}%` : "—", "Correct final matches"],
                ["Earliness", sum ? `${(sum.early_share * 100).toFixed(1)}%` : "—", "Share of the request saved on average"],
                [
                  "Wrong commits",
                  sum ? String(sum.wrong_commits) : "—",
                  sum ? `in ${sum.requests_with_wrong_commit} of ${sum.requests} requests` : "Conservative by design",
                ],
              ];
              const rows = bench?.rows ?? [];
              const buckets = Array.from({ length: 10 }, (_, b) =>
                rows.filter((r) => Math.min(9, Math.floor(r.early_share * 10)) === b).length,
              );
              const top = Math.max(1, ...buckets);
              const tagName: Record<string, string> = {
                plain: "Clean requests",
                late_constraint: "Late constraints",
                correction: "Corrections",
                code_mixed: "Hinglish",
              };
              return (
                <>
                  <div className="metric-grid">
                    {cards.map(([label, value, note]) => (
                      <div className="metric-card" key={label}>
                        <span>{label}</span>
                        <strong>{value}</strong>
                        <small>{note}</small>
                      </div>
                    ))}
                  </div>
                  <div className="chart-grid">
                    <div className="chart-card">
                      <h2>Earlier feels better.</h2>
                      <p>Share of the request still to come when the right product was picked</p>
                      <div className="histogram">
                        {buckets.map((count, i) => (
                          <div key={i}>
                            <i style={{ height: `${rows.length ? Math.max(3, (count / top) * 100) : 3}%` }} />
                            <small>{i * 10}%</small>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="chart-card">
                      <h2>Intent, in all its forms.</h2>
                      <p>Accuracy by request type</p>
                      {(bench?.by_tag ?? []).length === 0 && (
                        <p className="subtle">Run the benchmark to see this.</p>
                      )}
                      {(bench?.by_tag ?? []).map((t) => (
                        <div className="breakdown" key={t.tag}>
                          <span>{tagName[t.tag] ?? t.tag.replaceAll("_", " ")}</span>
                          <div>
                            <i style={{ width: `${t.accuracy * 100}%` }} />
                          </div>
                          <strong>{(t.accuracy * 100).toFixed(1)}%</strong>
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              );
            })()}
            <div className="score-formula">
              <Icon name="lab" />
              <div>
                <h3>No black boxes.</h3>
                <p>
                  Score per request = {meta ? meta.scoring.W_CORRECT : 0.4} for the right final answer
                  + {meta ? meta.scoring.W_EARLY : 0.6} × the share of the request still to come when
                  it committed − {meta ? meta.scoring.P_WRONG : 1} per wrong commit −{" "}
                  {meta ? meta.scoring.P_WASTE : 0.02} per extra search (at most {meta ? meta.scoring.WASTE_CAP : 10}),
                  shown ×100. Search budget: {meta?.config.max_searches ?? 8}.
                  {bench?.baseline && ` Baseline: ${bench.baseline.score.toFixed(1)}.`}
                  {bench?.summary && ` Wasted searches: ${bench.summary.wasted.toFixed(2)} per request.`}
                  {bench?.latency && ` Latency: ${bench.latency.mean_ms.toFixed(2)} ms per word.`}
                </p>
              </div>
            </div>
            <div className="trace-table">
              <h2>Request-level results</h2>
              {(bench?.rows ?? []).slice(-8).reverse().map((r) => (
                <div className="benchmark-row" key={r.id}>
                  <span>{r.id}</span>
                  <p>{r.text}</p>
                  <span>
                    {r.correct ? "Correct" : "Wrong"}
                    {r.first_commit ? ` · word ${r.first_commit}/${r.words}` : " · no early commit"}
                  </span>
                  <button
                    className="text-button"
                    onClick={() => {
                      setTab("Test Lab");
                      setLabRequest(r.text);
                      setLabTarget(r.target);
                      setFault("none");
                    }}
                  >
                    Replay <Icon name="arrow" size={15} />
                  </button>
                </div>
              ))}
              {!bench?.rows.length && <p className="subtle">Run the benchmark to list the requests.</p>}
              {!!bench?.rows.length && (
                <p className="subtle">Showing the latest eight of {bench.rows.length} scored requests.</p>
              )}
            </div>
          </section>
        )}
      </main>
      <footer>
        <div>
          <Logo small />
          <p>A little ahead. A lot more you.</p>
        </div>
        <span>Thoughtfully built for what’s next.</span>
        <div>
          <span className="footer-dot" />
          Live agent demo <span>© {new Date().getFullYear()} AAGE</span>
        </div>
      </footer>
      {toast && (
        <div className="toast" role="status">
          <Icon name="check" size={17} />
          {toast}
          <button aria-label="Dismiss notification" onClick={() => setToast("")}>
            <Icon name="close" size={15} />
          </button>
        </div>
      )}
      {operaNotice && (
        <Modal title="Speak isn’t available in Opera" close={() => setOperaNotice(false)}>
          <div className="voice-notice">
            <p>Please use Chrome or Edge instead.</p>
            <button className="primary" onClick={() => setOperaNotice(false)}>
              Got it
            </button>
          </div>
        </Modal>
      )}
      {apiError && (
        <div className="api-error" role="alert">
          {apiError}
          <button aria-label="Dismiss" onClick={() => setApiError("")}>
            <Icon name="close" size={14} />
          </button>
        </div>
      )}
      {quick && (
        <Modal title="A closer look" close={() => setQuick(null)}>
          <div className="quick-content">
            <div className="quick-image">
              <CatalogueImage src={quick.image} alt={quick.title} />
            </div>
            <div>
              <div className="eyebrow">
                {quick.brand} · {quick.product_id}
              </div>
              <h2>{quick.title}</h2>
              <p>{quick.description}</p>
              <strong className="quick-price">{money(quick.price)}</strong>
              <p className="product-meta">
                {quick.category} · {quick.colour}
              </p>
              <label>Choose your size</label>
              <div className="quick-sizes">
                {catalogue
                  .filter((x) => x.model_key === quick.model_key)
                  .map((p) => (
                    <button
                      className={p.product_id === quick.product_id ? "selected" : ""}
                      key={p.product_id}
                      onClick={() => setQuick(p)}
                    >
                      {p.size || "One size"}
                    </button>
                  ))}
              </div>
              <button className="primary full-width" onClick={() => add(quick)}>
                Add to bag <Icon name="plus" size={18} />
              </button>
              <p className="subtle">
                <Icon name="shield" size={14} />{" "}
                {quick.image === FALLBACK_IMAGE
                  ? "Product photo unavailable. Showing our shopping placeholder."
                  : "AI-generated category photography. Colour-matched, representative model."}
              </p>
            </div>
          </div>
        </Modal>
      )}
      {cartOpen && (
        <Modal title={`Your bag (${cartCount})`} close={() => setCartOpen(false)} drawer>
          <p className="cart-intro">Good finds. Great choices.</p>
          <div className="cart-items">
            {cart.map((item) => {
              const p = catalogue.find((x) => x.product_id === item.id);
              if (!p) return null;
              return (
                <article className="cart-item" key={item.id}>
                  <CatalogueImage src={p.image} alt={p.title} />
                  <div>
                    <div className="brand-line">
                      {p.brand}
                      <span>{p.product_id}</span>
                    </div>
                    <h3>{p.title}</h3>
                    <p>
                      {p.colour} · Size {p.size || "one size"}
                    </p>
                    <div className="cart-item-bottom">
                      <div className="quantity">
                        <button
                          onClick={() => quantity(item.id, -1)}
                          aria-label="Decrease quantity"
                        >
                          <Icon name="minus" size={13} />
                        </button>
                        <span>{item.quantity}</span>
                        <button onClick={() => quantity(item.id, 1)} aria-label="Increase quantity">
                          <Icon name="plus" size={13} />
                        </button>
                      </div>
                      <strong>{money(p.price * item.quantity)}</strong>
                    </div>
                    <button
                      className="remove-button"
                      onClick={() => {
                        setCart((c) => c.filter((x) => x.id !== item.id));
                        setToast("Item removed from your bag");
                      }}
                    >
                      Remove
                    </button>
                    <small className="unit-price">{money(p.price)} each</small>
                  </div>
                </article>
              );
            })}
            {!cart.length && (
              <div className="empty-state">
                <Icon name="bag" size={44} />
                <h3>A little room for a good find.</h3>
                <p>Your bag is empty. Let’s find something that feels like you.</p>
                <button
                  className="primary"
                  onClick={() => {
                    setCartOpen(false);
                    setTab("Shop");
                  }}
                >
                  Explore the shop <Icon name="arrow" />
                </button>
              </div>
            )}
          </div>
          {cart.length > 0 && (
            <div className="cart-summary">
              <div>
                <span>Subtotal</span>
                <strong>{money(subtotal)}</strong>
              </div>
              <p>Demo bag. No payment or order will be processed.</p>
              <button
                className="primary full-width"
                onClick={() =>
                  setToast("Checkout is not connected to payments in this demo.")
                }
              >
                Review your bag <Icon name="arrow" />
              </button>
              <button className="text-button" onClick={() => setCartOpen(false)}>
                Keep exploring
              </button>
            </div>
          )}
        </Modal>
      )}
    </div>
  );
}
