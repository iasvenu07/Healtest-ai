"use client";
import { useState, useEffect, useRef } from "react";
import examples from "./samples.json";
import {
  Activity,
  LayoutDashboard,
  Layers,
  HeartPulse,
  FileChartColumn,
  Settings,
  BookOpen,
  ChevronDown,
  ChevronRight,
  ArrowRight,
  Plus,
  Play,
  Timer,
  CheckCircle2,
  WandSparkles,
  FlaskConical,
  Boxes,
  ArrowUpRight,
  ArrowDownRight,
  CalendarDays,
  Bell,
  X,
  Menu,
  Download,
  RefreshCw,
  Search,
  GitBranch,
  ShieldCheck,
  PanelLeft,
  Sparkles,
  CircleX,
  Clock3,
} from "lucide-react";
type Fix = { old: string; selector: string; state: string; confidence: number };
type Run = {
  generated?: boolean;
  id: number;
  name: string;
  url: string;
  status: string;
  date: number;
  duration: number;
  changes: Fix[];
};
const nav = [
  "Overview",
  "Test suites",
  "Test runs",
  "Healing queue",
  "Reports",
  "Settings",
  "Quick guide",
];
const icons = [
  LayoutDashboard,
  Layers,
  Play,
  HeartPulse,
  FileChartColumn,
  Settings,
  BookOpen,
];
const names = examples.map((run) => run.name);
const colors = ["#6554ee", "#12ab83", "#9361eb", "#ed9051"];
const day = 86400000;
function samples(): Run[] {
  const now = Date.now();
  return examples.map((run) => ({
    ...run,
    url: "https://shop.example.com",
    date: now - run.minutesAgo * 60000,
  }));
}
function SampleDownload({
  id,
  compact = false,
}: {
  id: number;
  compact?: boolean;
}) {
  return (
    <a
      href={`./samples/healtest-sample-${id}.xlsx`}
      download
      className={compact ? "link" : "primary"}
      onClick={(e) => e.stopPropagation()}
    >
      <Download />
      {compact ? "Excel" : "Download Excel"}
    </a>
  );
}
function SampleDetails({ run, review }: { run: Run; review: () => void }) {
  const data = examples.find((item) => item.id === run.id)!;
  const repair = run.changes[0];
  return (
    <div className="sample-details">
      <div className="row">
        <strong>Step results</strong>
        <small>Sample run · {data.steps.length} steps</small>
      </div>
      <ol>
        {data.steps.map((step, index) => {
          const Icon =
            step.status === "Failed"
              ? CircleX
              : step.status === "Healed"
                ? WandSparkles
                : CheckCircle2;
          return (
            <li key={index}>
              <span
                className={"step-icon " + step.status}
                aria-label={step.status}
                title={step.status}
              >
                <Icon />
              </span>
              <div>
                {step.label}
                <code>{step.selector}</code>
              </div>
              <small>{fmt(step.duration)}</small>
            </li>
          );
        })}
      </ol>
      {data.failure && (
        <div className="failure-note">
          <strong>Assertion failed</strong>
          <p>{data.failure}</p>
        </div>
      )}
      {repair && (
        <div className="repair-note">
          <strong>
            Locator repaired · {Math.round(repair.confidence * 100)}% confidence
          </strong>
          <p>
            <code>{repair.old}</code> → <code>{repair.selector}</code>
          </p>
          <p>Review status · {repair.state}</p>
        </div>
      )}
      <div className="actions">
        <SampleDownload id={data.id} />
        {repair?.state === "Pending" && (
          <button className="outline" onClick={review}>
            Review repair <ArrowRight />
          </button>
        )}
      </div>
    </div>
  );
}
function fmt(n: number) {
  return n >= 60
    ? Math.floor(n / 60) + "m " + Math.floor(n % 60) + "s"
    : n + "s";
}
function ago(t: number) {
  let m = Math.floor((Date.now() - t) / 60000);
  return m < 1
    ? "Just now"
    : m < 60
      ? m + " min ago"
      : m < 1440
        ? Math.floor(m / 60) + " hr ago"
        : new Date(t).toLocaleDateString();
}
function Spark({ i, data }: { i: number; data: number[] }) {
  const max = Math.max(1, ...data),
    min = Math.min(...data);
  const path = data
    .map(
      (n, j) =>
        (j ? "L" : "M") +
        (j * 100) / (data.length - 1) +
        " " +
        (32 - (27 * (n - min)) / (max - min || 1)),
    )
    .join(" ");
  return (
    <svg width="90" height="42" viewBox="0 0 100 40">
      <defs>
        <linearGradient id={"s" + i} x2="0" y2="1">
          <stop stopColor={colors[i]} stopOpacity=".21" />
          <stop offset="1" stopColor={colors[i]} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={path + " L100 40 H0Z"} fill={"url(#s" + i + ")"} />
      <path
        d={path}
        stroke={colors[i]}
        strokeWidth="2.3"
        fill="none"
        strokeLinejoin="round"
      />
    </svg>
  );
}
function Chart({ values, labels }: { values: number[]; labels: string[] }) {
  const [hover, set] = useState(-1);
  const max = Math.max(
    4,
    Math.ceil(Math.max(...values) / 4 / (Math.max(...values) > 100 ? 10 : 1)) *
      4 *
      (Math.max(...values) > 100 ? 10 : 1),
  );
  const y = (n: number) => 174 - (170 * n) / max;
  const step = 600 / (values.length - 1);
  let d = "M0 " + y(values[0]);
  values.slice(1).forEach((v, i) => {
    let x = (i + 0.5) * step;
    d += " C" + [x, y(values[i]), x, y(v), (i + 1) * step, y(v)].join(" ");
  });
  return (
    <div className="graph" onMouseLeave={() => set(-1)}>
      {[4, 3, 2, 1, 0].map((n) => (
        <div className="gridline" key={n} style={{ top: (4 - n) * 25 + "%" }}>
          <span>{(max * n) / 4}</span>
        </div>
      ))}
      <svg viewBox="0 0 600 178" preserveAspectRatio="none">
        <defs>
          <linearGradient id="fill" x2="0" y2="1">
            <stop stopColor="#7963ff" stopOpacity=".32" />
            <stop offset="1" stopColor="#7963ff" stopOpacity=".015" />
          </linearGradient>
        </defs>
        <path d={d + " V178 H0 Z"} fill="url(#fill)" />
        <path
          d={d}
          fill="none"
          stroke="#6754f5"
          strokeWidth="3"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      {values.map((v, i) => (
        <div
          key={i}
          className={
            i === 0
              ? "point first"
              : i === values.length - 1
                ? "point last"
                : "point"
          }
          style={{
            left: (i * 100) / (values.length - 1) + "%",
            width:
              (i === 0 || i === values.length - 1 ? 50 : 100) /
                (values.length - 1) +
              "%",
          }}
          onMouseEnter={() => set(i)}
        >
          {(values.length <= 7 || i % 5 == 0 || i == values.length - 1) && (
            <small>{labels[i]}</small>
          )}
          {(values.length <= 7 || hover == i) && (
            <i style={{ top: 100 - (v / max) * 100 + "%" }} />
          )}
          {hover == i && <b>{v} runs</b>}
        </div>
      ))}
    </div>
  );
}
const pagesDemo = process.env.NEXT_PUBLIC_PAGES_DEMO === "true";
export default function Page() {
  const [tab, T] = useState(0),
    [modal, M] = useState(""),
    [all, A] = useState<Run[]>([]),
    [example, E] = useState<Run[]>([]),
    [demo, D] = useState(true),
    [days, N] = useState(7),
    [error, err] = useState(""),
    [busy, B] = useState(false),
    [selected, S] = useState<any>(),
    [query, Q] = useState(""),
    [account, user] = useState<any>(null),
    [signup, register] = useState(false),
    [target, setTarget] = useState("https://demo.healtest.test/login"),
    [ai, AI] = useState(false),
    [menu, U] = useState(false),
    [tick, H] = useState(0);
  const url = "https://demo.healtest.test/login";
  async function api(path: string, body?: any, token?: string) {
    const res = await fetch("/api/" + path, {
      method: body ? "POST" : "GET",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: "Bearer " + token } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 401) {
      M("Unlock workspace");
      user(null);
      A([]);
      S(null);
      AI(false);
      D(true);
      register(false);
      Q("");
      setTarget(url);
      if (path === "runs" && !account) return null;
    }
    const data = await res.json().catch(() => {
      throw Error(
        "The server returned an unexpected response. Check the API connection and retry.",
      );
    });
    if (!res.ok)
      throw Error(
        typeof data.detail == "string" ? data.detail : "Check your input.",
      );
    return data;
  }
  async function attempt(fn: () => Promise<void>) {
    B(true);
    err("");
    try {
      await fn();
    } catch (e: any) {
      err(e.message);
    } finally {
      B(false);
    }
  }
  async function load(first = false, token?: string) {
    let data = await api("runs", null, token);
    if (!data) return false;
    A(data.runs);
    AI(data.ai);
    user(data.account);
    if (first) D(!data.runs.length);
    return true;
  }
  async function refreshPlan() {
    user(await api("billing/refresh", {}));
  }
  // Reuse the listener when posting so the current tab never reloads itself.
  const sessionChannel = useRef<BroadcastChannel | null>(null);
  function notifyTabs() {
    sessionChannel.current?.postMessage("changed");
  }
  useEffect(() => {
    H(Date.now());
    E(samples());
    const billing = new URLSearchParams(location.search).get("billing");
    if (!pagesDemo && billing) {
      T(5);
      history.replaceState(null, "", location.pathname);
    }
    const channel =
      !pagesDemo && "BroadcastChannel" in window
        ? new BroadcastChannel("healtest-session")
        : null;
    sessionChannel.current = channel;
    if (channel) channel.onmessage = () => location.reload();
    if (!pagesDemo)
      attempt(async () => {
        if ((await load(true)) && billing === "return") await refreshPlan();
      });
    const id = setInterval(() => H(Date.now()), 30000);
    return () => {
      clearInterval(id);
      sessionChannel.current = null;
      channel?.close();
    };
  }, []);
  useEffect(() => {
    if (!modal) return;
    const previous = document.activeElement;
    const dialog = document.querySelector<HTMLElement>(".dialog")!;
    const close = (event: KeyboardEvent) => {
      if (event.key === "Tab") {
        const controls = Array.from(
          dialog.querySelectorAll<HTMLElement>(
            "button:enabled, input:enabled, select:enabled, textarea:enabled, a[href], summary",
          ),
        ).filter((el) => el.getClientRects().length);
        const first = controls[0],
          last = controls[controls.length - 1];
        if (
          !first ||
          !dialog.contains(document.activeElement) ||
          (event.shiftKey
            ? document.activeElement === first
            : document.activeElement === last)
        ) {
          event.preventDefault();
          (event.shiftKey ? last : first)?.focus();
        }
      }
      if (event.key === "Escape" && modal !== "Unlock workspace" && !busy) {
        M("");
        err("");
      }
    };
    document.addEventListener("keydown", close);
    dialog
      .querySelector<HTMLElement>(
        'button[aria-label="Close"], input[name=email]',
      )
      ?.focus({ preventScroll: true });
    return () => {
      document.removeEventListener("keydown", close);
      if (previous instanceof HTMLElement)
        previous.focus({ preventScroll: true });
    };
  }, [modal, busy]);
  function go(i: number) {
    window.scrollTo(0, 0);
    T(i);
    Q("");
    M("");
    U(false);
    err("");
  }
  const runs = demo ? example : all;
  const pending = runs
    .flatMap((r) => r.changes.map((f, j) => ({ f, j, r })))
    .filter((x) => x.f.state == "Pending");
  const midnight = new Date(tick).setHours(0, 0, 0, 0);
  const dates = Array.from(
    { length: days },
    (_, i) => midnight - (days - 1 - i) * day,
  );
  const groups = dates.map((t) =>
    runs.filter((r) => r.date >= t && r.date < t + day),
  );
  const visible = groups.flat();
  const values = demo
    ? days == 7
      ? [108, 174, 139, 226, 181, 249, 207]
      : dates.map((_, i) => Math.round(120 + 3 * i + 48 * Math.sin(i * 2.15)))
    : groups.map((g) => g.length);
  const total = values.reduce((a, b) => a + b, 0);
  const counts = ["Passed", "Healed", "Failed"].map((s, i) =>
    demo
      ? Math.round(total * [0.856, 0.112, 0.032][i])
      : visible.filter((r) => r.status == s).length,
  );
  counts[0] = total - counts[1] - counts[2];
  const pct = (v: number) => (total ? +((v * 100) / total).toFixed(1) : 0);
  const stats = [
    total.toLocaleString("en-US"),
    total ? pct(total - counts[2]) + "%" : "—",
    counts[1],
    demo
      ? "1m 42s"
      : total
        ? fmt(
            Math.round(
              (visible.reduce((a, r) => a + r.duration, 0) / total) * 10,
            ) / 10,
          )
        : "—",
  ];
  const month = all.filter(
    (r) =>
      new Date(r.date).toISOString().slice(0, 7) ==
      new Date().toISOString().slice(0, 7),
  );
  const suites = runs.filter(
    (r, i) => runs.findIndex((s) => s.name == r.name && r.url == s.url) == i,
  );
  function open(r: Run) {
    attempt(async () => {
      S(demo ? { ...r, sample: true } : await api("runs/" + r.id));
      M("Run details");
    });
  }
  function run(path: string, body: any = {}) {
    attempt(async () => {
      let id = await api(path, body);
      await load();
      D(false);
      S({ ...(await api("runs/" + id)), id });
      M("Run details");
    });
  }
  function review(id: number, j: number, state: string) {
    attempt(async () => {
      if (demo)
        E(
          example.map((r) =>
            r.id == id
              ? {
                  ...r,
                  changes: r.changes.map((f, index) =>
                    index === j ? { ...f, state } : f,
                  ),
                }
              : r,
          ),
        );
      else {
        await api("review/" + id + "/" + j + "/" + state, {});
        await load();
      }
    });
  }
  const create = pagesDemo ? (
    tab === 4 ? (
      <button className="primary" onClick={() => go(2)}>
        <Play />
        View test runs
      </button>
    ) : (
      <button className="primary" onClick={() => go(4)}>
        <FileChartColumn />
        View reports
      </button>
    )
  ) : (
    <button
      className="primary"
      onClick={() => {
        setTarget(url);
        M("New test suite");
      }}
    >
      <Plus size={18} /> New test suite
    </button>
  );
  const filtered = (tab == 1 ? suites : tab ? runs : runs.slice(0, 5)).filter(
    (r) => r.name.toLowerCase().includes(query.trim().toLowerCase()),
  );
  const table = (
    <section className="run-table">
      <div className="row pad">
        <h2>{tab ? nav[tab] : "Recent test runs"}</h2>
        {!tab ? (
          <button className="link" onClick={() => go(2)}>
            View all <ArrowRight />
          </button>
        ) : (
          <label className="search">
            <Search />
            <input
              placeholder="Search suites"
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
          </label>
        )}
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Test suite",
                "Status",
                "Duration",
                "Started",
                tab == 4 ? "Report" : "Run ID",
                "",
              ].map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((r, i) => (
              <tr key={r.id} onClick={() => open(r)}>
                <td>
                  <button>
                    <span
                      className={"tile t" + (names.indexOf(r.name) + 1 || 1)}
                    >
                      <FlaskConical />
                    </span>
                    {r.name}
                  </button>
                </td>
                <td>
                  <span className={"pill " + r.status}>
                    {r.status == "Passed" ? (
                      <CheckCircle2 />
                    ) : r.status == "Failed" ? (
                      <CircleX />
                    ) : (
                      <WandSparkles />
                    )}
                    {r.status}
                  </span>
                </td>
                <td>{fmt(r.duration)}</td>
                <td>{ago(r.date)}</td>
                <td>
                  {tab == 4 && demo ? (
                    <SampleDownload id={r.id} compact />
                  ) : tab == 4 ? (
                    <a
                      href={"/api/reports/" + r.id}
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Download /> Excel
                    </a>
                  ) : (
                    "#" + r.id
                  )}
                </td>
                <td>
                  <ChevronRight />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!!runs.length && !filtered.length && (
        <div className="pad row">
          No matching suites.
          <button className="link" onClick={() => Q("")}>
            Clear search
          </button>
        </div>
      )}
      {!runs.length && (
        <p className="pad">Create your first suite to see results here.</p>
      )}
    </section>
  );
  return (
    <div className={menu ? "expanded" : ""}>
      <aside inert={!!modal}>
        <div className="brand">
          <span>
            <Activity size={24} strokeWidth={2.7} />
          </span>
          HealTest <em>AI</em>
        </div>
        <button
          className="workspace"
          onClick={() => (pagesDemo ? go(5) : M("Workspace"))}
        >
          <span>
            <Boxes />
          </span>
          <div>
            {demo ? "Demo workspace" : "My workspace"}
            <small>{demo ? "Sample data" : "Live data"}</small>
          </div>
          <ChevronDown />
        </button>
        <small className="label">WORKSPACE</small>
        {nav.map((n, i) => (
          <button
            key={n}
            className={"nav " + (tab == i ? "active" : "")}
            onClick={() => go(i)}
          >
            {(() => {
              let Icon = icons[i];
              return <Icon />;
            })()}
            {n}
            {i == 3 && !!pending.length && <b>{pending.length}</b>}
          </button>
        ))}
        <div className="spacer" />
        <button className="user" onClick={() => go(5)}>
          <span>QA</span>
          <div>
            {account?.email?.split("@")[0].slice(0, 14) || "QA Engineer"}
            <small>
              {pagesDemo
                ? "Sample account"
                : account?.pro
                  ? "Pro account"
                  : "Free account"}
            </small>
          </div>
          <Settings />
        </button>
      </aside>
      <main inert={!!modal}>
        <header>
          <button aria-label="Toggle navigation" onClick={() => U(!menu)}>
            <PanelLeft />
          </button>
          <i />
          Workspace <ChevronRight />
          <strong>{nav[tab]}</strong>
          <div className="spacer" />
          <button
            title="Pending reviews"
            className="bell"
            onClick={() => go(3)}
          >
            <Bell />
            {!!pending.length && <b />}
          </button>
        </header>
        <article>
          {pagesDemo && (
            <div className="pages-notice">
              <div>
                <strong>Interactive preview</strong>
                <p>
                  Explore eight sample runs, review locator repairs and download
                  Excel reports. Live tests require the server application.
                </p>
              </div>
              <button className="link" onClick={() => go(tab === 6 ? 3 : 6)}>
                {tab === 6 ? "Healing queue" : "Quick guide"}
                <ArrowRight />
              </button>
            </div>
          )}
          <div className="row heading">
            <div>
              <h1>{nav[tab]}</h1>
              <p>
                {
                  [
                    "Monitor your test runs and self-healing activity.",
                    demo
                      ? "Open a suite to inspect its sample results."
                      : "Open a suite to review its latest run or run it again.",
                    "Inspect execution history and individual test steps.",
                    "Review suggested locator changes before saving them.",
                    demo
                      ? "Inspect each sample run or download its Excel workbook."
                      : "Open a run to inspect its results or download an Excel workbook.",
                    "Manage your workspace and execution options.",
                    "Try a self-healing test in a few steps.",
                  ][tab]
                }
              </p>
            </div>
            <div className="actions">
              {!tab && (
                <label className="range">
                  <CalendarDays />
                  <select value={days} onChange={(e) => N(+e.target.value)}>
                    <option value={7}>Last 7 days</option>
                    <option value={30}>Last 30 days</option>
                  </select>
                  <ChevronDown />
                </label>
              )}
              {create}
            </div>
          </div>
          {error && !modal && <p className="error">{error}</p>}
          {!tab && (
            <>
              <div className="metrics">
                {stats.map((v, i) => {
                  const Icon = [Play, CheckCircle2, WandSparkles, Timer][i];
                  const series = groups.map(
                    (g) =>
                      [
                        g.length,
                        g.filter((r) => r.status != "Failed").length,
                        g.filter((r) => r.status == "Healed").length,
                        g.reduce((a, r) => a + r.duration, 0) / (g.length || 1),
                      ][i],
                  );
                  return (
                    <section key={i}>
                      <div className="metric">
                        <span
                          style={{
                            color: colors[i],
                            background: colors[i] + "16",
                          }}
                        >
                          <Icon />
                        </span>
                        {
                          [
                            "Total runs",
                            "Pass rate",
                            "Self-healed",
                            "Avg. duration",
                          ][i]
                        }
                      </div>
                      <div className="row">
                        <strong>{v}</strong>
                        <Spark
                          i={i}
                          data={
                            demo
                              ? [
                                  [1, 3, 2, 5, 4, 6, 5, 8, 7, 10, 9, 12],
                                  [3, 5, 4, 7, 6, 8, 6, 7, 10, 9, 11, 12],
                                  [2, 4, 3, 6, 5, 8, 7, 6, 10, 8, 9, 12],
                                  [10, 8, 9, 6, 7, 5, 7, 4, 5, 2, 4, 1],
                                ][i]
                              : series
                          }
                        />
                      </div>
                      {demo ? (
                        <small>
                          <b>
                            {i == 3 ? <ArrowDownRight /> : <ArrowUpRight />}
                            {["18.6%", "2.4%", "12.8%", "8.2%"][i]}
                          </b>{" "}
                          vs previous {days} days
                        </small>
                      ) : (
                        <small>Last {days} days</small>
                      )}
                    </section>
                  );
                })}
              </div>
              <div className="charts">
                <section>
                  <div className="row">
                    <h2>Test execution trend</h2>
                    <small>
                      <i className="dot" />
                      Test runs
                    </small>
                  </div>
                  <Chart
                    values={values}
                    labels={dates.map((t) =>
                      !tick
                        ? ""
                        : new Date(t).toLocaleDateString("en-US", {
                            month: "short",
                            day: "numeric",
                          }),
                    )}
                  />
                </section>
                <section>
                  <h2>Run breakdown</h2>
                  <div className="breakdown">
                    <div
                      className="donut"
                      style={{
                        background: total
                          ? "conic-gradient(#15b68b 0 " +
                            pct(counts[0]) +
                            "%,#8b63ef 0 " +
                            pct(total - counts[2]) +
                            "%,#f36b7b 0)"
                          : "#eee",
                      }}
                    >
                      <div>
                        <strong>{stats[0]}</strong>
                        <small>Total runs</small>
                      </div>
                    </div>
                    <div className="legend">
                      {counts.map((c, i) => (
                        <div key={i}>
                          <i
                            className="dot"
                            style={{
                              background: ["#15b68b", "#8b63ef", "#f36b7b"][i],
                            }}
                          />
                          {["Passed", "Healed", "Failed"][i]}
                          <b>{c.toLocaleString("en-US")}</b>
                        </div>
                      ))}
                    </div>
                  </div>
                </section>
              </div>
            </>
          )}
          {[0, 1, 2, 4].includes(tab) && table}
          {tab == 3 && (
            <section className="pad">
              {!pending.length
                ? "No pending changes."
                : pending.map(({ r, f, j }) => (
                    <div className="review" key={r.id + "-" + j}>
                      <h2>
                        {r.name} · #{r.id}
                      </h2>
                      <p>{Math.round(f.confidence * 100)}% confidence</p>
                      <pre>
                        {f.old} → {f.selector}
                      </pre>
                      <div className="actions">
                        {["Approved", "Rejected"].map((s, i) => (
                          <button
                            key={s}
                            className={i ? "outline" : "primary"}
                            disabled={busy}
                            onClick={() => review(r.id, j, s)}
                          >
                            {i ? "Reject" : "Approve"}
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
            </section>
          )}
          {tab == 5 && (
            <section className="pad">
              {pagesDemo ? (
                <>
                  <h2>Demo workspace</h2>
                  <p>
                    Review sample locator changes or reset the examples to try
                    them again.
                  </p>
                  <button
                    className="outline"
                    onClick={() => {
                      E(samples());
                      go(3);
                    }}
                  >
                    Reset sample repairs
                  </button>
                </>
              ) : (
                <>
                  {account && (
                    <>
                      <h2>Account and billing</h2>
                      <p>{account.email}</p>
                      <p>
                        <strong>{account.pro ? "Pro" : "Free"} plan</strong> ·{" "}
                        {account.status} · {account.used}
                        {account.limit != null ? " / " + account.limit : ""} run
                        attempts this month
                      </p>
                      {!account.billing && (
                        <p>
                          Subscriptions are disabled until Stripe is configured.
                          No payment is required.
                        </p>
                      )}
                      <div className="actions mb-6">
                        {account.billing &&
                          ["checkout", "portal"].map(
                            (action, i) =>
                              (i ? account.customer : !account.pro) && (
                                <button
                                  key={action}
                                  disabled={busy}
                                  className={i ? "outline" : "primary"}
                                  onClick={() =>
                                    attempt(async () => {
                                      const data = await api(
                                        "billing/session/" + action,
                                        {},
                                      );
                                      location.assign(data.url);
                                    })
                                  }
                                >
                                  {i ? "Manage billing" : "Upgrade to Pro"}
                                </button>
                              ),
                          )}
                        <button
                          className="outline"
                          disabled={busy}
                          onClick={() =>
                            attempt(
                              account.billing
                                ? refreshPlan
                                : async () => {
                                    await load();
                                  },
                            )
                          }
                        >
                          Refresh plan
                        </button>
                        <button
                          className="outline"
                          onClick={() =>
                            attempt(async () => {
                              await api("auth/logout", {});
                              notifyTabs();
                              location.replace("/");
                            })
                          }
                        >
                          Sign out
                        </button>
                      </div>
                    </>
                  )}
                  <h2>{demo ? "Demo" : "My"} workspace</h2>
                  <p>
                    {ai
                      ? "AI generation configured"
                      : "Offline login demo enabled"}{" "}
                    · {all.length} saved runs
                  </p>
                  <p>
                    This month in My workspace ·{" "}
                    {month.filter((r) => r.generated).length} suites generated ·{" "}
                    {month.reduce((n, r) => n + r.changes.length, 0)} locators
                    healed
                  </p>
                  <button
                    className="outline"
                    onClick={() => (pagesDemo ? go(5) : M("Workspace"))}
                  >
                    Switch workspace
                  </button>
                </>
              )}
            </section>
          )}
          {tab == 6 && (
            <section className="pad">
              {pagesDemo ? (
                <>
                  <h2>Try a locator repair</h2>
                  <p>
                    Open the healing queue and compare a missing selector with
                    its suggested replacement. Approve a change to clear it from
                    the queue or reject it to keep the original selector.
                  </p>
                  <p>
                    Open Test runs to inspect each step, then choose Download
                    Excel. The sample reports show the original execution
                    results. Review decisions reset when you refresh.
                  </p>
                  <button className="outline" onClick={() => go(3)}>
                    Open healing queue
                  </button>
                </>
              ) : (
                <>
                  <h2>Run the login or checkout demo</h2>
                  <p>
                    1. Choose New test suite and generate the included login
                    scenario.
                  </p>
                  <p>
                    2. Click Run again. The demo changes the sign-in button ID.
                  </p>
                  <p>
                    3. Review the replacement in Healing queue. Approval updates
                    the exported code and future replays of that run.
                  </p>
                  <p>4. Open Reports to download your workbook.</p>
                </>
              )}
            </section>
          )}
        </article>
      </main>
      {modal && (
        <div
          className="overlay"
          onClick={(e) => {
            if (
              e.target === e.currentTarget &&
              modal !== "Unlock workspace" &&
              !busy
            ) {
              M("");
              err("");
            }
          }}
        >
          <section
            className="dialog"
            role="dialog"
            aria-modal="true"
            aria-label={modal}
          >
            <div className="row">
              <h2>
                {modal == "Unlock workspace"
                  ? signup
                    ? "Create your account"
                    : "Sign in to HealTest AI"
                  : modal}
              </h2>
              {modal != "Unlock workspace" && (
                <button
                  aria-label="Close"
                  disabled={busy}
                  onClick={() => {
                    M("");
                    err("");
                  }}
                >
                  <X />
                </button>
              )}
            </div>
            {modal == "Workspace" &&
              [true, false].map((v) => (
                <button
                  key={String(v)}
                  className="outline"
                  onClick={() => {
                    D(v);
                    go(0);
                  }}
                >
                  {v
                    ? "Demo workspace · Sample data"
                    : "My workspace · " + all.length + " runs"}
                </button>
              ))}
            {modal == "Unlock workspace" && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  let data = Object.fromEntries(new FormData(e.currentTarget));
                  attempt(async () => {
                    await api(signup ? "auth/register" : "auth/login", data);
                    if (!(await load(true)))
                      throw Error(
                        "Session unavailable. Enable cookies and sign in again.",
                      );
                    notifyTabs();
                    register(false);
                    M("");
                  });
                }}
              >
                <label>
                  Email
                  <input
                    type="email"
                    name="email"
                    required
                    autoComplete="email"
                  />
                </label>
                <label>
                  Password
                  <input
                    type="password"
                    name="password"
                    required
                    minLength={10}
                    maxLength={256}
                    placeholder="At least 10 characters"
                    autoComplete={signup ? "new-password" : "current-password"}
                  />
                </label>
                {signup && (
                  <label>
                    Invitation code (if required)
                    <input type="password" name="invite" autoComplete="off" />
                  </label>
                )}
                <div className="actions">
                  <button className="primary" disabled={busy}>
                    {signup ? "Create account" : "Sign in"}
                  </button>
                  <button
                    type="button"
                    className="link"
                    onClick={() => {
                      register(!signup);
                      err("");
                    }}
                  >
                    {signup
                      ? "Already registered? Sign in"
                      : "Create an account"}
                  </button>
                </div>
              </form>
            )}
            {modal == "New test suite" && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  run(
                    "generate-suite",
                    Object.fromEntries(new FormData(e.currentTarget)),
                  );
                }}
              >
                <p>Results are saved in My workspace.</p>
                <label>
                  Suite name
                  <input
                    name="name"
                    defaultValue="User authentication"
                    required
                  />
                </label>
                <label>
                  Staging URL
                  <input
                    type="url"
                    name="url"
                    readOnly={!ai}
                    value={target}
                    onChange={(e) => setTarget(e.target.value)}
                    required
                  />
                </label>
                <label>
                  User story
                  {target === url ? (
                    <select name="story">
                      <option>
                        Verify that an invalid password displays an error.
                      </option>
                      <option>Verify successful sign in.</option>
                      <option>
                        Sign in, open checkout and verify the order
                        confirmation.
                      </option>
                    </select>
                  ) : (
                    <textarea
                      name="story"
                      readOnly={!ai}
                      defaultValue="Verify that an invalid password displays an error."
                      required
                    />
                  )}
                </label>
                <small>
                  {ai
                    ? "Use a staging host and synthetic data. Write one instruction per line. End each stage with a navigation action and the last with an assertion."
                    : "Offline demo · Configure OPENAI_API_KEY and STAGING_HOSTS for custom stories."}
                </small>
                <button className="primary" disabled={busy}>
                  <Sparkles />
                  {busy ? "Running…" : "Generate and run"}
                </button>
              </form>
            )}
            {modal == "Run details" && selected && (
              <>
                <h3>
                  {selected.name} · #{selected.id}
                </h3>
                <p>
                  {selected.status} · {fmt(selected.duration)} ·{" "}
                  {new Date(selected.date).toLocaleString()}
                </p>
                {selected.sample ? (
                  <SampleDetails run={selected} review={() => go(3)} />
                ) : (
                  <>
                    {selected.logs.map((l: any, i: number) => (
                      <div key={i} className="row">
                        <code>
                          Stage {l.stage} · {l.action} {l.selector}
                        </code>
                        {l.status}
                        {l.error && <pre>{l.error}</pre>}
                      </div>
                    ))}
                    {selected.image && (
                      <img
                        alt="Failure screenshot"
                        src={"data:image/png;base64," + selected.image}
                      />
                    )}
                    {selected.changes.some(
                      (change: Fix) => change.state === "Pending",
                    ) && (
                      <button className="link" onClick={() => go(3)}>
                        Review healing queue <ArrowRight />
                      </button>
                    )}
                    <details>
                      <summary>Python page object</summary>
                      <pre>{selected.code}</pre>
                      {selected.status != "Failed" && (
                        <a
                          download="test_suite.py"
                          href={
                            "data:text/plain;charset=utf-8," +
                            encodeURIComponent(selected.code)
                          }
                        >
                          Download Python
                        </a>
                      )}
                    </details>
                    <div className="actions">
                      <button
                        className="primary"
                        disabled={busy}
                        onClick={() => run("replay/" + selected.id)}
                      >
                        <Play />
                        {busy ? "Running…" : "Run again"}
                      </button>
                      <a
                        className="outline"
                        href={"/api/reports/" + selected.id}
                      >
                        <Download />
                        Excel report
                      </a>
                    </div>
                  </>
                )}
              </>
            )}
            {error && <p className="error">{error}</p>}
          </section>
        </div>
      )}
    </div>
  );
}
