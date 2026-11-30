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
import { Benchmark } from "./Benchmark";
import { FALLBACK_IMAGE } from "./image-assets";

type Product = (typeof catalogue)[number];
type CartItem = { id: string; quantity: number };
type Check = {
  id: string;
  title: string;
  target: string;
  final: string | null;
  ok: boolean;
  firstCommit: number | null;
  words: number;
  searches: number;
  injected: number;
  inject: string;
};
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
const SLOT_NAME: Record<string, string> = {
  category: "category",
  colour: "colour",
  brand: "brand",
  size: "size",
  max_price: "budget",
  min_price: "min price",
};
// What a word changed: the filters it set or replaced, and anything it excluded.
function changedBy(prev: Step | undefined, step: Step) {
  const out: string[] = [];
  for (const k of Object.keys(SLOT_NAME)) {
    const now = step.filters[k];
    if (now != null && String(prev?.filters[k] ?? "") !== String(now)) out.push(SLOT_NAME[k]);
  }
  for (const k of Object.keys(step.excluded ?? {})) {
    const was = JSON.stringify(prev?.excluded?.[k] ?? []);
    if (was !== JSON.stringify(step.excluded[k])) out.push(`not ${SLOT_NAME[k] ?? k}`);
  }
  return out;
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
      Nexora<span className="logo-period">.</span>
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
      return JSON.parse(sessionStorage.getItem("nexora-cart") || "[]");
    } catch {
      return [];
    }
  });
  const [toast, setToast] = useState("");
  const [saved, setSaved] = useState<string[]>([]);
  const [replaying, setReplaying] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [showResults, setShowResults] = useState(false);
  const [listening, setListening] = useState(false);
  const [searchCap, setSearchCap] = useState(0);
  const [voice, setVoice] = useState<{ open: boolean; status: "idle" | "starting" | "listening" | "done" | "error"; final: string; interim: string; error: string }>(
    { open: false, status: "idle", final: "", interim: "", error: "" },
  );
  const barsRef = useRef<HTMLDivElement | null>(null);
  const audioRef = useRef<{ ctx: any; stream: MediaStream; raf: number } | null>(null);
  const silenceRef = useRef(0);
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
  const [benchLimit, setBenchLimit] = useState(0);
  const [bench, setBench] = useState<BenchJob | null>(null);
  const [checks, setChecks] = useState<Check[] | null>(null);
  const [checking, setChecking] = useState(false);
  const replayRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const recRef = useRef<{ stop: () => void } | null>(null);
  useEffect(() => {
    if (!voice.open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeVoice();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [voice.open]);
  const benchRef = useRef<string | null>(null);
  const seq = useRef(0);
  const sentRef = useRef("");
  const labOutRef = useRef<HTMLDivElement>(null);
  const gridRef = useRef<HTMLElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // ----- what the live agent understood, up to the word currently shown -----
  const steps = useMemo(
    () => (result ? result.steps.slice(0, view ?? undefined) : []),
    [result, view],
  );
  const step: Step | undefined = steps[steps.length - 1];
  const committedId = steps.find((s) => s.commit)?.commit ?? null;
  // Once the whole request is in, the final answer wins. If a later word changed the request after
  // an early pick, the early pick no longer stands and the Shop must agree with the Test Lab.
  const changedMind = view === null && !!committedId && !!result?.final && result.final !== committedId;
  const picked = committedId && !changedMind ? (productById.get(committedId) ?? null) : null;
  const searches = step?.searches ?? 0;
  const best =
    !picked && (submitted || changedMind) && view === null && result?.final
      ? (productById.get(result.final) ?? null)
      : null;
  const match = picked ?? best;
  const resultsMode = tab === "Shop" && showResults;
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
    setShowResults(false);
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
    setShowResults(true);
    setLabTarget(target);
    setReplaying(true);
    let run: RunResult;
    try {
      run = await runAgent(words, inject, undefined, searchCap || undefined);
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
    if (tab === "Test Lab" && scenarios.length && !checks && !checking) runChecks();
  }, [tab, scenarios]);
  useEffect(() => {
    sessionStorage.setItem("nexora-cart", JSON.stringify(cart));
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
  function stopAudio() {
    const a = audioRef.current;
    if (!a) return;
    cancelAnimationFrame(a.raf);
    a.stream.getTracks().forEach((t) => t.stop());
    a.ctx.close().catch(() => {});
    audioRef.current = null;
  }
  function closeVoice() {
    recRef.current?.stop();
    stopAudio();
    window.clearInterval(silenceRef.current);
    setListening(false);
    setVoice({ open: false, status: "idle", final: "", interim: "", error: "" });
  }
  function voiceFail(error: string) {
    stopAudio();
    window.clearInterval(silenceRef.current);
    setListening(false);
    setVoice({ open: true, status: "error", final: "", interim: "", error });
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
      voiceFail("Voice search needs Chrome or Edge. You can type your request instead.");
      return;
    }
    if (!window.isSecureContext) {
      voiceFail("Open this page on localhost or over https to use the microphone.");
      return;
    }
    setVoice({ open: true, status: "starting", final: "", interim: "", error: "" });
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      const AC = (window as any).AudioContext || (window as any).webkitAudioContext;
      const ctx = new AC();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 128;
      ctx.createMediaStreamSource(stream).connect(analyser);
      const data = new Uint8Array(analyser.frequencyBinCount);
      const state = { ctx, stream, raf: 0 };
      const tick = () => {
        analyser.getByteFrequencyData(data);
        const bars = barsRef.current?.children;
        if (bars) {
          for (let i = 0; i < bars.length; i++) {
            const v = data[Math.min(data.length - 1, 2 + i)] / 255;
            const idle = 0.2 + 0.1 * Math.sin(performance.now() / 230 + i * 0.6);
            (bars[i] as HTMLElement).style.setProperty("--lvl", String(Math.max(idle, Math.min(1, v * 2.2))));
          }
        }
        state.raf = requestAnimationFrame(tick);
      };
      audioRef.current = state;
      tick();
    } catch (err: any) {
      voiceFail(
        err?.name === "NotFoundError"
          ? "No microphone found. Plug one in and try again."
          : "The microphone is blocked. Allow it in the address bar, then try again.",
      );
      return;
    }
    reset();
    const rec = new Speech();
    rec.lang = "en-IN";
    rec.interimResults = true;
    rec.continuous = true;
    rec.maxAlternatives = 1;
    let heard = "";
    let lastHeard = 0;
    const startedAt = Date.now();
    const clean = (t: string) =>
      t.replace(/₹\s?/g, "rs ").replace(/(\d),(\d)/g, "$1$2").replace(/\s+/g, " ").trim();
    rec.onstart = () => {
      setListening(true);
      setVoice((v) => ({ ...v, status: "listening" }));
    };
    rec.onresult = (event: any) => {
      let fin = "";
      let interim = "";
      for (const r of event.results) {
        if (r.isFinal) fin += r[0].transcript + " ";
        else interim += r[0].transcript;
      }
      heard = clean(`${fin} ${interim}`);
      lastHeard = Date.now();
      setVoice((v) => ({ ...v, final: clean(fin), interim: clean(interim) }));
      setQuery(heard);
    };
    rec.onerror = (event: any) => {
      const e = event.error;
      if (e === "no-speech") voiceFail("I didn't hear anything. Try again, a little closer to the microphone.");
      else if (e === "not-allowed" || e === "service-not-allowed")
        voiceFail("Speech recognition is blocked. Allow the microphone and use Chrome or Edge.");
      else if (e === "network") voiceFail("Speech recognition needs an internet connection.");
      else if (e !== "aborted") voiceFail(`Microphone error: ${e}`);
    };
    rec.onend = () => {
      stopAudio();
      window.clearInterval(silenceRef.current);
      setListening(false);
      setVoice((v) => (v.status === "error" ? v : { ...v, status: heard ? "done" : "idle", open: !!heard }));
      if (heard) {
        setShowResults(true);
        fetchNow(heard, true);
        window.setTimeout(() => setVoice((v) => (v.status === "done" ? { ...v, open: false } : v)), 1600);
      }
    };
    recRef.current = rec;
    silenceRef.current = window.setInterval(() => {
      if (heard && Date.now() - lastHeard > 1700) rec.stop(); // the shopper has finished speaking
      else if (!heard && Date.now() - startedAt > 9000) rec.stop(); // nothing was said
    }, 250);
    try {
      rec.start();
    } catch {
      voiceFail("The microphone is unavailable. Please type your request.");
    }
  }
  async function runChecks() {
    if (checking || !scenarios.length) return;
    setChecking(true);
    const out: Check[] = [];
    try {
      for (const sc of scenarios) {
        const r = await runAgent(tokens(sc.text), sc.inject);
        out.push({
          id: sc.id,
          title: sc.title,
          target: sc.target,
          final: r.final,
          ok: r.final === sc.target,
          firstCommit: r.first_commit,
          words: r.words,
          searches: r.searches,
          injected: r.injected,
          inject: sc.inject,
        });
        setChecks([...out]);
      }
    } catch {
      setApiError("Can't reach the agent. Start the server with python -m app.server.");
    }
    setChecking(false);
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
      const { id, total } = await startBench(datasetKey, benchLimit || undefined);
      benchRef.current = id;
      setBench({
        id, dataset: datasetKey, name: "", total, done: 0, status: "running", summary: null, running: null,
        baseline: null, by_tag: null, baseline_by_tag: null, filter_accuracy: null, latency: null, error: null,
        rows: [], elapsed: 0,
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
    reset();
    if (value) {
      setCategory(value);
      setShowResults(true);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } else {
      gridRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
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
            Nexora is{" "}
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
          <strong>{filtered.length.toLocaleString()}</strong>
          <span>Candidates</span>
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
      {result && result.steps.length > 0 && (
        <div className="heard-row" aria-label="The request, word by word">
          {(() => {
            // Which filter each word belongs to. A word that continues a phrase ("pant" after "track")
            // carries the same label, so a two-word category is tagged on both words.
            let prevKeys: string[] = [];
            return result.steps.map((st, i) => {
              const heard = i < steps.length;
              const changed = heard ? changedBy(result.steps[i - 1], st) : [];
              let kinds = changed;
              if (heard && !changed.length && !st.holding && !st.commit) {
                const clean = st.word.toLowerCase().replace(/[^a-z0-9]/g, "");
                const carry = prevKeys.filter(
                  (k) => clean.length > 1 && String(st.filters[k] ?? "").toLowerCase().includes(clean),
                );
                kinds = carry.map((k) => SLOT_NAME[k]);
              }
              prevKeys = heard
                ? Object.keys(SLOT_NAME).filter((k) => kinds.includes(SLOT_NAME[k]) || kinds.includes(`not ${SLOT_NAME[k]}`))
                : [];
              const kind = !heard
                ? ""
                : st.commit
                  ? "pick"
                  : st.holding
                    ? "hold"
                    : kinds.some((k) => k.startsWith("not "))
                      ? "not"
                      : kinds[0]?.replace(" ", "-") ?? "";
              const label = !heard
                ? ""
                : st.commit
                  ? "picked"
                  : st.holding
                    ? "holding"
                    : kinds.join(" + ");
              const cls = [
                "heard-word",
                !heard ? "upcoming" : "",
                heard && i === steps.length - 1 ? "now" : "",
                kind ? `k-${kind}` : "",
              ]
                .filter(Boolean)
                .join(" ");
              return (
                <span className={cls} key={i}>
                  <b>{st.word}</b>
                  <small>{label || "\u00a0"}</small>
                </span>
              );
            });
          })()}
        </div>
      )}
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
            reset();
            setTab("Shop");
          }}
          aria-label="Nexora home"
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
              if (query.trim()) setShowResults(true);
              window.scrollTo({ top: 0, behavior: "smooth" });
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
                setShowResults(!!e.target.value.trim());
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
              window.scrollTo({ top: 0, behavior: "smooth" });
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
            <section className={`hero ${resultsMode ? "is-hidden" : ""}`}>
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
                  Not another endless scroll. Just tell Nexora what you need,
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
            <section className={`search-section ${resultsMode ? "is-hidden" : ""}`}>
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
                  if (query.trim()) setShowResults(true);
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
              >
                <Icon name="search" size={22} />
                <input
                  ref={inputRef}
                  aria-label="Describe what you are looking for"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setCategory("");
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
              {voice.open && (
                <div className={`voice-strip ${voice.status}`} role="status" aria-live="polite">
                  <div className="voice-orb" aria-hidden="true">
                    <span className="ring r1" />
                    <span className="ring r2" />
                    <Icon name="mic" size={22} />
                  </div>
                  <div className="voice-main">
                    <div className="voice-head">
                      <b>
                        {voice.status === "error"
                          ? "Voice search needs attention"
                          : voice.status === "starting"
                            ? "Allow the microphone to begin…"
                            : voice.status === "done"
                              ? "Got it. Finding your match…"
                              : "Nexora is listening"}
                      </b>
                      <span className="voice-lang">English (India) · Hinglish welcome</span>
                    </div>
                    {voice.status === "error" ? (
                      <p className="voice-error">{voice.error}</p>
                    ) : (
                      <>
                        <div className="voice-wave" ref={barsRef} aria-hidden="true">
                          {Array.from({ length: 36 }, (_, i) => (
                            <i key={i} />
                          ))}
                        </div>
                        <div className="voice-text">
                          {voice.final || voice.interim ? (
                            <>
                              <span>{voice.final}</span> <span className="interim">{voice.interim}</span>
                            </>
                          ) : (
                            <span className="placeholder">
                              Say “blue running shoes, size nine, under six thousand” or “kaali jeans size 32, do hazaar tak”
                            </span>
                          )}
                        </div>
                      </>
                    )}
                  </div>
                  <div className="voice-actions">
                    {voice.status === "listening" && (
                      <button type="button" className="primary" onClick={() => recRef.current?.stop()}>
                        Done speaking
                      </button>
                    )}
                    <button type="button" className="voice-cancel" onClick={closeVoice}>
                      {voice.status === "error" || voice.status === "done" ? "Close" : "Cancel"}
                    </button>
                  </div>
                </div>
              )}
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
              {query && agentPanel}
            </section>
            {resultsMode && (
              <section className="results-top">
                <button
                  className="text-button back-link"
                  onClick={() => {
                    reset();
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  <Icon name="arrow" size={16} /> Back to shop
                </button>
                {query && agentPanel}
              </section>
            )}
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
                      ? `Picked ${result ? result.words_saved : 0} word${result?.words_saved === 1 ? "" : "s"} before the end`
                      : changedMind
                        ? `It first picked ${committedId} at word ${result?.first_commit}, then a later word changed the request. This is its final answer${result && result.mismatch.length ? `, and it misses on ${result.mismatch.join(", ")}` : ""}.`
                      : result && result.mismatch.length
                        ? `Nothing fits every detail. This is closest, and misses on ${result.mismatch.join(", ")}.`
                        : "The agent waited for the whole request, then picked the best fit."}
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
            <section className={`category-section ${resultsMode ? "is-hidden" : ""}`}>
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
                      ? " matching your intent, each one checked against your filters"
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
            <section className={`collection-edit ${resultsMode ? "is-hidden" : ""}`}>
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
            <section className={`promise-strip ${resultsMode ? "is-hidden" : ""}`}>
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
              See how Nexora connects the dots, one word at a time. Every word below is run through
              the live agent on this server, with real searches over the catalogue.
            </p>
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
                <label>
                  Search budget{" "}
                  <select value={searchCap} onChange={(e) => setSearchCap(Number(e.target.value))} aria-label="Maximum searches per request">
                    <option value={0}>Default (6)</option>
                    {[1, 2, 3, 4].map((n) => (
                      <option key={n} value={n}>
                        Max {n} search{n > 1 ? "es" : ""}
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
                  onClick={() => {
                    replay(labRequest, fault, labTarget);
                    setTimeout(
                      () => labOutRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }),
                      200,
                    );
                  }}
                >
                  <Icon name="play" size={15} />
                  {replaying ? "Replaying…" : "Replay word by word"}
                </button>
              </div>
            </div>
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
            <div className="check-panel">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">IS IT WORKING?</span>
                  <h2>
                    {checks
                      ? `${checks.filter((c) => c.ok).length} of ${scenarios.length} scenarios correct`
                      : "Checking the scenarios…"}
                  </h2>
                </div>
                <button className="outline-button" disabled={checking} onClick={runChecks}>
                  {checking ? "Checking…" : "Run all checks"}
                </button>
              </div>
              <div className="check-list">
                {(checks ?? []).map((c) => (
                  <div className={`check-row ${c.ok ? "ok" : "bad"}`} key={c.id}>
                    <span className="check-mark">{c.ok ? "Correct" : "Wrong"}</span>
                    <strong>{c.title}</strong>
                    <span>
                      expected {c.target}, got {c.final ?? "nothing"}
                    </span>
                    <span>
                      {c.firstCommit
                        ? `picked at word ${c.firstCommit} of ${c.words} (${c.words - c.firstCommit} early)`
                        : "waited for the end"}
                    </span>
                    <span>
                      {c.searches} search{c.searches === 1 ? "" : "es"}
                      {c.injected ? ` · ${c.injected} injected fault${c.injected === 1 ? "" : "s"} survived` : ""}
                    </span>
                  </div>
                ))}
              </div>
            </div>
            <div ref={labOutRef}>{agentPanel}</div>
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
                        "Filters after this word",
                        "Matches",
                        "Conf.",
                        "Searches",
                        "Decision",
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
                        <td>{s.candidates ?? s.ids?.length ?? "—"}</td>
                        <td>{Math.round(s.confidence * 100)}%</td>
                        <td>{s.searches}</td>
                        <td>
                          {s.commit
                            ? `${REASON.committed} (${s.commit})`
                            : s.reason === "not_unique" && s.candidates != null
                              ? `${s.candidates} still fit`
                              : (REASON[s.reason ?? ""] ?? "—")}
                        </td>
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
            {result && view === null && (() => {
              const final = result.final ? productById.get(result.final) : undefined;
              const n = result.words;
              const wasted = Math.max(0, result.searches - 1);
              const w = meta?.scoring;
              return (
                <div className="lab-result">
                  <div className="vd-head">
                    <h3>Result</h3>
                    {labTarget ? (
                      labScore?.correct ? (
                        <span className="pill ok">Matches ground truth</span>
                      ) : (
                        <span className="pill bad">Expected {labTarget}</span>
                      )
                    ) : (
                      <span className="pill n">no ground truth given</span>
                    )}
                    {result.mismatch.length > 0 && (
                      <span className="pill hold">closest match, misses {result.mismatch.join(", ")}</span>
                    )}
                  </div>
                  <div className="vd-product">
                    {final && <CatalogueImage src={final.image} alt="" />}
                    <div>
                      <strong>{final?.title ?? "No product"}</strong>
                      <span>
                        {result.final ?? "–"}
                        {final ? ` · ${final.size ? `size ${final.size} · ` : ""}${money(final.price)}` : ""}
                      </span>
                    </div>
                  </div>
                  <div className="vd-grid">
                    <div>
                      <small>First commit</small>
                      <b>{result.first_commit ? `word ${result.first_commit}` : "none"}</b>
                    </div>
                    <div>
                      <small>Words before the end</small>
                      <b>
                        {result.words_saved} <em>of {n}</em>
                      </b>
                    </div>
                    <div>
                      <small>Searches</small>
                      <b>
                        {result.searches} <em>{wasted > 0 ? `${wasted} wasted` : "none wasted"}{searchCap ? ` · cap ${result.max_searches}` : ""}</em>
                      </b>
                    </div>
                    <div>
                      <small>Faults injected</small>
                      <b>{result.injected}</b>
                    </div>
                    {labScore && (
                      <div className="vd-score">
                        <small>Score for this request</small>
                        <b>
                          {labScore.score.toFixed(1)} <em>/ 100</em>
                        </b>
                      </div>
                    )}
                  </div>
                  {labScore && w && (
                    <p className="brk-eq">
                      {labScore.correct
                        ? `${w.W_CORRECT} correct + ${w.W_EARLY} × ${labScore.early}/${n} early`
                        : "0 (final answer wrong)"}
                      {labScore.wrong > 0 && ` − ${w.P_WRONG} × ${labScore.wrong} wrong commit${labScore.wrong > 1 ? "s" : ""}`}
                      {wasted > 0 && ` − ${w.P_WASTE} × ${Math.min(wasted, w.WASTE_CAP)} wasted search${wasted > 1 ? "es" : ""}`}
                      {` = ${(labScore.score / 100).toFixed(3)}`}
                    </p>
                  )}
                  {final && (
                    <button className="primary" onClick={() => setQuick(final)}>
                      Inspect result <Icon name="arrow" />
                    </button>
                  )}
                </div>
              );
            })()}
          </section>
        ) : (
          <Benchmark
            meta={meta}
            datasetKey={datasetKey}
            setDatasetKey={(k) => {
              setDatasetKey(k);
              setBench(null);
            }}
            limit={benchLimit}
            setLimit={setBenchLimit}
            bench={bench}
            onRun={runBench}
            onStop={stopBench}
            onReplay={(r) => {
              setTab("Test Lab");
              setLabRequest(r.text);
              setLabTarget(r.target);
              setFault("none");
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
          />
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
          Live agent demo <span>© {new Date().getFullYear()} Nexora</span>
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
