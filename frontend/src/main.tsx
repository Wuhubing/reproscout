import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowUpRight,
  BookOpen,
  Box,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleHelp,
  Clock3,
  Download,
  FileSearch,
  FileText,
  FlaskConical,
  FolderOpen,
  History,
  LayoutDashboard,
  ListChecks,
  LoaderCircle,
  MoreHorizontal,
  Play,
  Plus,
  Search,
  ShieldCheck,
  Square,
  Terminal,
  TriangleAlert,
  X,
} from "lucide-react";
import "./style.css";

type Data = Record<string, any>;
const READ_ONLY = import.meta.env.VITE_READ_ONLY === "true";
const BASE = import.meta.env.BASE_URL;
const LOCAL_GUIDE = "https://github.com/Wuhubing/reproscout/blob/main/docs/workspace-guide-v8.md";
function resource(path: string, image = false): string {
  if (!READ_ONLY) return "/api" + path;
  const [route, query] = path.split("?");
  if (route.endsWith("/export")) return BASE + "downloads/" + route.split("/")[2] + ".zip";
  if (route.endsWith("/evidence")) {
    const artifact = new URLSearchParams(query).get("artifact") || "";
    return BASE + "snapshot/runs/" + route.split("/")[2] + "/" + artifact + (image ? "" : ".json");
  }
  return BASE + "snapshot" + route + (route.startsWith("/runs/") && route.split("/").length === 3 ? "/details" : "") + ".json";
}
let csrf = "";
async function api(path: string, data?: any) {
  if (READ_ONLY && data !== undefined) throw new Error("Published workspace is read-only. Run ReproScout locally to make changes.");
  const response = await fetch(
    resource(path),
    data === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-ReproScout-CSRF": csrf,
          },
          body: JSON.stringify(data),
        },
  );
  if (response.status === 401) window.dispatchEvent(new Event("reproscout-login"));
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || "Request failed");
  return value;
}
const label = (s: string) => (s || "pending").replaceAll("_", " ");
const money = (v: number) => "$" + (v || 0).toFixed(4);
const active = (s: string) => ["starting", "running", "cancelling"].includes(s);
function Badge({ value }: { value: string }) {
  return (
    <span className={"badge " + value}>
      <span />
      {label(value)}
    </span>
  );
}
function IconButton({
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button className="icon-button" {...props}>
      {children}
    </button>
  );
}
function Empty({
  title,
  children,
}: {
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="empty">
      <FileSearch size={30} />
      <h3>{title}</h3>
      <p>{children}</p>
    </div>
  );
}
function Metric({
  title,
  value,
  caption,
  icon,
}: {
  title: string;
  value: React.ReactNode;
  caption: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="metric">
      <div className="metric-label">
        {title}
        {icon}
      </div>
      <strong>{value}</strong>
      <small>{caption}</small>
    </div>
  );
}

function useModalFocus(enabled: boolean) {
  useEffect(() => {
    if (!enabled) return;
    const previous = document.activeElement as HTMLElement | null;
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]');
    const handle = (event: KeyboardEvent) => {
      if (event.key !== "Tab" || !dialog) return;
      const items = [
        ...dialog.querySelectorAll<HTMLElement>(
          "button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), a[href]",
        ),
      ];
      const first = items[0],
        last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      }
      if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    };
    document.addEventListener("keydown", handle);
    return () => {
      document.removeEventListener("keydown", handle);
      previous?.focus();
    };
  }, [enabled]);
}

function SignIn({onLogin}: {onLogin: () => Promise<void>}) {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return <main className="signin"><section className="panel padded">
    <FlaskConical size={32}/><h1>Sign in to ReproScout</h1>
    <p>Upload original research code, run it in an isolated environment, and review the evidence in your private workspace.</p>
    <form onSubmit={async e => {e.preventDefault(); setBusy(true); setError(""); try {
      await api("/login", {code}); setCode(""); await onLogin();
    } catch (e) {setError((e as Error).message);} finally {setBusy(false);}}}>
      <label className="field">Workspace access code<input type="password" autoComplete="current-password" required value={code} onChange={e=>setCode(e.target.value)}/></label>
      <p className="fine-print">Ask the workspace operator for an invitation. This is not an OpenAI API key.</p>
      {error && <p role="alert">{error}</p>}
      <button className="button primary" disabled={busy || !code.trim()}>{busy ? "Signing in…" : "Sign in"}</button>
    </form>
  </section></main>;
}

function App() {
  const [loginRequired, setLoginRequired] = useState(false);
  const [boot, setBoot] = useState<Data | null>(null),
    [page, setPage] = useState("overview"),
    [selected, setSelected] = useState<string | null>(null),
    [detail, setDetail] = useState<Data | null>(null),
    [newRun, setNewRun] = useState(false),
    [project, setProject] = useState(""),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [search, setSearch] = useState("");
  useEffect(() => {
    const login = () => {setLoginRequired(true); setBoot(null); setDetail(null); setSelected(null); setNewRun(false);};
    window.addEventListener("reproscout-login", login);
    return () => window.removeEventListener("reproscout-login", login);
  }, []);
  async function refresh() {
    const b = await api("/bootstrap");
    csrf = b.csrf;
    setBoot(b);
  }
  async function selectRun(id: string) {
    setSelected(id);
    setPage("run");
    setDetail(null);
    try {
      setDetail(await api("/runs/" + id));
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    refresh().catch((e) => setError(e.message));
  }, []);
  useEffect(() => {
    if (READ_ONLY || loginRequired || boot?.study?.enabled) return;
    const timer = setInterval(async () => {
      try {
        const b = await api("/runs");
        setBoot((old) => (old ? { ...old, ...b } : old));
        if (selected) {
          setDetail(await api("/runs/" + selected));
        }
      } catch {}
    }, 2500);
    return () => clearInterval(timer);
  }, [selected, loginRequired, boot?.study?.enabled]);
  function navigate(next: string) {
    setSelected(null);
    setPage(next);
    setSearch("");
  }
  function openNew(id = "") {
    if (READ_ONLY) { window.open(LOCAL_GUIDE, "_blank", "noopener,noreferrer"); return; }
    setProject(id);
    setNewRun(true);
  }
  const online = Boolean(boot?.online);
  const runs: Data[] = boot?.runs || [],
    projects: Data[] = boot?.projects || [],
    lessons: Data[] = boot?.lessons || [];
  const pending = runs.filter(
    (r) =>
      r.outcome !== "completed" &&
      r.outcome !== "cancelled" &&
      r.status !== "cancelled" &&
      !active(r.status),
  );
  const filtered = runs.filter((r) =>
    (r.title + " " + r.task_id).toLowerCase().includes(search.toLowerCase()),
  );
  const jobActive = boot?.jobs.some((j: Data) => active(j.status));
  const sidebar = [
    ["overview", "Overview", LayoutDashboard],
    ["projects", "Projects", FolderOpen],
    ["runs", "Runs & reviews", ListChecks],
    ["lessons", "Lessons", BookOpen],
  ] as const;
  if (boot?.study?.enabled) return <StudyApp boot={boot} />;
  if (loginRequired) return <SignIn onLogin={async () => {await refresh(); setLoginRequired(false); setError(""); setPage("overview");}}/>;
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            navigate("overview");
          }}
        >
          <span className="brand-icon">
            <FlaskConical size={21} />
          </span>
          ReproScout<span className="version">0.10</span>
        </a>
        <div className="workspace-switch">
          <span className="workspace-avatar">R</span>
          <div>
            <b>Research workspace</b>
            <small>{READ_ONLY ? "Published evidence" : online ? "Private online workspace" : "Local environment"}</small>
          </div>
          <MoreHorizontal size={17} />
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav>
          {sidebar.map(([id, title, Icon]) => (
            <button
              key={id}
              className={
                page === id || (id === "runs" && page === "run")
                  ? "nav-item selected"
                  : "nav-item"
              }
              onClick={() => navigate(id)}
            >
              <Icon size={18} />
              {title}
              {id === "runs" && (
                <span className="nav-count">{runs.length}</span>
              )}
            </button>
          ))}
        </nav>
        <div className="nav-label second">REFERENCE</div>
        <a
          className="nav-item"
          href={online ? "https://wuhubing.github.io/reproscout/archive/experiments-v6.html" : BASE + "archive/experiments-v6.html"}
          target="_blank"
          rel="noreferrer"
        >
          <History size={18} />
          Experiment archive
          <ArrowUpRight size={14} />
        </a>
        <div className="sidebar-bottom">
          <div className="environment">
            <span className="status-light" />
            <div>
              <b>{READ_ONLY ? "Read-only website" : online ? "Online execution" : "Running locally"}</b>
              <small>{READ_ONLY ? "Execution requires local app" : "Author sandbox stays offline"}</small>
            </div>
          </div>
          <button className="help-link" onClick={() => navigate("help")}>
            <CircleHelp size={17} />
            Workspace guide
          </button>
          <div className="profile">
            <span>RS</span>
            <div>
              <b>{READ_ONLY ? "Public workspace" : online ? boot?.account : "Local researcher"}</b>
              <small>{READ_ONLY ? "Real retained evidence" : online ? "Signed-in researcher" : "No cloud account required"}</small>
            </div>
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumbs">
            Workspace
            <ChevronRight size={14} />
            <b>
              {page === "run"
                ? "Run details"
                : page === "help"
                  ? "Guide"
                  : sidebar.find((x) => x[0] === page)?.[1]}
            </b>
          </div>
          <div className="top-meta">
            <span className="local-pill">
              <ShieldCheck size={14} />
              Original-code execution
            </span>
            <span className="avatar">RS</span>
          </div>
        </header>
        <main>
          {online && <div className="callout compact"><ShieldCheck size={19}/><p>Private workspace · One server run at a time · Up to $0.10 per run. Monthly model reservations: {money(boot?.monthly_reserved_usd)} / {money(boot?.monthly_limit_usd)}. Reservations are conservative limits, not billed costs. <a href="https://wuhubing.github.io/reproscout/downloads/sklearn-diabetes-ols-102.zip">Download an importable example</a>.</p><button className="button" onClick={async () => {await api("/logout", {}); window.location.reload();}}>Sign out</button></div>}
          {READ_ONLY && <div className="callout compact"><ShieldCheck size={19}/><p>Published evidence workspace · Read-only. Explore real runs, inspect evidence, and download reports. Import, execution, and review editing require the <a href={LOCAL_GUIDE} target="_blank" rel="noreferrer">local app</a>. <a href={BASE + "downloads/sklearn-diabetes-ols-102.zip"}>Download example project</a>.</p></div>}
          {error && (
            <div className="toast error" role="alert">
              <TriangleAlert size={18} />
              <span>{error}</span>
              <IconButton
                aria-label="Dismiss error"
                onClick={() => setError("")}
              >
                <X size={16} />
              </IconButton>
            </div>
          )}
          {notice && (
            <div className="toast success" role="status">
              <CheckCircle2 size={18} />
              <span>{notice}</span>
              <IconButton
                aria-label="Dismiss notification"
                onClick={() => setNotice("")}
              >
                <X size={16} />
              </IconButton>
            </div>
          )}
          {!boot ? (
            <Empty title="Opening your workspace">
              {error || "Loading retained projects and evidence…"}
            </Empty>
          ) : (
            <>
              {(page === "overview" || page === "runs") && (
                <>
                  <div className="page-heading">
                    <div>
                      <div className="eyebrow">
                        {page === "overview"
                          ? "YOUR RESEARCH, WITH A RECORD"
                          : "EXECUTION & REVIEW"}
                      </div>
                      <h1>
                        {page === "overview"
                          ? "Reproduction workspace"
                          : "Runs & reviews"}
                      </h1>
                      <p>
                        {page === "overview"
                          ? "Run original code. Inspect the evidence. Make a supported decision."
                          : "Every attempt stays visible — including partial results and blockers."}
                      </p>
                    </div>
                    <button
                      className="button primary"
                      onClick={() => openNew()}
                    >
                      <Plus size={17} />
                      {READ_ONLY ? "Run locally" : "New reproduction"}
                    </button>
                  </div>
                  {page === "overview" && (
                    <section className="project-delivery" aria-label="Project demonstration and authorship">
                      <div>
                        <div className="eyebrow">MIT 1.125 · INDEPENDENT PROJECT</div>
                        <h2>ReproScout, by Weibing Wang</h2>
                        <p>I developed ReproScout to connect original-code execution, evidence review, and portable reports.</p>
                        <p className="fine-print">The 4:26 walkthrough shows the development-host app and retained acceptance results. The public evidence website is read-only.</p>
                      </div>
                      <div className="delivery-links">
                        <a className="button primary" href="https://youtu.be/FWAhCytPl-0" target="_blank" rel="noreferrer"><Play size={17} />Watch project video · 4:26</a>
                        <a className="button" href="https://github.com/Wuhubing/reproscout/blob/main/docs/first-delivery.md" target="_blank" rel="noreferrer"><FileText size={16} />First-delivery guide</a>
                      </div>
                    </section>
                  )}
                  <div className="metrics">
                    <Metric
                      title={READ_ONLY ? "Published projects" : "Prepared projects"}
                      value={projects.length}
                      caption={READ_ONLY ? "Project records from published runs" : `${projects.filter((p) => p.prepared).length} available on this machine`}
                      icon={<Box size={18} />}
                    />
                    <Metric
                      title="Completed runs"
                      value={
                        runs.filter((r) => r.outcome === "completed").length
                      }
                      caption="Execution completed · review is separate"
                      icon={<CheckCircle2 size={18} />}
                    />
                    <Metric
                      title="Needs attention"
                      value={pending.length}
                      caption="Partial, blocked, or failed attempts"
                      icon={<TriangleAlert size={18} />}
                    />
                    <Metric
                      title="Reviewed questions"
                      value={runs.reduce((n, r) => n + r.reviewed, 0)}
                      caption="Attributed decisions, not certification"
                      icon={<FileSearch size={18} />}
                    />
                  </div>
                  {page === "overview" && (
                    <div className="workflow-banner">
                      <span className="banner-symbol">
                        <FlaskConical size={27} />
                      </span>
                      <div>
                        <b>Keep the computation. Question the evidence.</b>
                        <p>
                          A successful execution is a starting point. Check the
                          metric, dataset, and units before accepting a result.
                        </p>
                      </div>
                      <button onClick={() => navigate("help")}>
                        How review works
                        <ChevronRight size={15} />
                      </button>
                    </div>
                  )}
                  <div className="dashboard-grid">
                    <section className="panel runs-panel">
                      <div className="panel-heading">
                        <h2>
                          {page === "overview"
                            ? "Recent activity"
                            : "All workspace runs"}
                          <span className="count-chip">{runs.length}</span>
                        </h2>
                        <div className="search-box">
                          <Search size={16} />
                          <input
                            aria-label="Search runs"
                            placeholder="Search runs…"
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                          />
                        </div>
                      </div>
                      {boot.jobs
                        .filter((j: Data) => !j.run_id)
                        .map((j: Data) => (
                          <div className="job-notice" key={j.id}>
                            <Badge value={j.status} />
                            <span>{j.title}</span>
                            <small>
                              {j.error || "Preparing the author environment…"}
                            </small>
                            {active(j.status) && (
                              <button
                                className="button"
                                onClick={async () => {
                                  try {
                                    await api("/jobs/" + j.id + "/cancel", {});
                                    await refresh();
                                  } catch (e) {
                                    setError((e as Error).message);
                                  }
                                }}
                              >
                                Cancel
                              </button>
                            )}
                          </div>
                        ))}
                      <div className="table-scroll">
                        <table className="run-table">
                          <thead>
                            <tr>
                              <th>Project / run</th>
                              <th>Execution</th>
                              <th>Review</th>
                              <th>Usage</th>
                              <th />
                            </tr>
                          </thead>
                          <tbody>
                            {filtered.map((r) => (
                              <tr key={r.id} onClick={() => selectRun(r.id)}>
                                <td>
                                  <div className="project-cell">
                                    <span
                                      className={
                                        "project-icon " +
                                        (r.language === "R"
                                          ? "lavender"
                                          : "blue")
                                      }
                                    >
                                      <FileText size={19} />
                                    </span>
                                    <div>
                                      <button
                                        className="row-link"
                                        onClick={(e) => {
                                          e.stopPropagation();
                                          selectRun(r.id);
                                        }}
                                      >
                                        {r.title}
                                      </button>
                                      <small>
                                        {r.task_id} ·{" "}
                                        {r.historical
                                          ? "Saved development run"
                                          : "Workspace run"}
                                      </small>
                                    </div>
                                  </div>
                                </td>
                                <td>
                                  <Badge
                                    value={
                                      active(r.status) ||
                                      r.status === "cancelled"
                                        ? r.status
                                        : r.outcome
                                    }
                                  />
                                  <small>{r.scoring}</small>
                                </td>
                                <td>
                                  <span className="review-count">
                                    {r.reviewed}
                                    <span> / {r.questions}</span>
                                  </span>
                                  <small>questions reviewed</small>
                                </td>
                                <td>
                                  <span>{r.model_calls} calls</span>
                                  <small>
                                    {Math.round(r.seconds)}s · {money(r.cost)}
                                  </small>
                                </td>
                                <td>
                                  <ChevronRight size={17} />
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      {!filtered.length && (
                        <Empty title="No matching runs">
                          Start a reproduction or adjust your search.
                        </Empty>
                      )}
                      <div className="panel-footer">
                        <span>
                          <ShieldCheck size={14} />
                          All attempts retained
                        </span>
                        <span>{runs.length} workspace runs</span>
                      </div>
                    </section>
                    <aside className="insights">
                      <section className="panel attention-panel">
                        <div className="panel-heading">
                          <h2>
                            <TriangleAlert size={17} />
                            Needs attention
                          </h2>
                        </div>
                        {pending.slice(0, 2).map((r) => (
                          <button
                            key={r.id}
                            className="attention-item"
                            onClick={() => selectRun(r.id)}
                          >
                            <Badge value={r.outcome} />
                            <h3>{r.title}</h3>
                            <p>
                              Inspect the first failing step and retained
                              evidence before retrying.
                            </p>
                            <span>
                              Review attempt
                              <ChevronRight size={15} />
                            </span>
                          </button>
                        ))}
                        {!pending.length && (
                          <p className="muted padded">
                            No unresolved execution attempts.
                          </p>
                        )}
                      </section>
                      <section className="panel checklist">
                        <h2>What counts as evidence?</h2>
                        {[
                          "Produced by this execution",
                          "Matches the requested metric",
                          "Uses the intended dataset and units",
                        ].map((t) => (
                          <div key={t}>
                            <Check size={16} />
                            <span>{t}</span>
                          </div>
                        ))}
                        <p>
                          Reference-answer matching is optional and never
                          replaces semantic review.
                        </p>
                      </section>
                    </aside>
                  </div>
                </>
              )}
              {page === "projects" && (
                <>
                  <div className="page-heading">
                    <div>
                      <div className="eyebrow">
                        PREPARED AUTHOR ENVIRONMENTS
                      </div>
                      <h1>Projects</h1>
                      <p>
                        Start from verified inputs and a pinned environment.
                      </p>
                    </div>
                    {!READ_ONLY && <ImportProject
                      onSave={async () => {
                        await refresh();
                        setNotice("Prepared project registered.");
                      }}
                      onError={setError}
                    />}
                  </div>
                  <div className="project-grid">
                    {projects.map((p) => (
                      <section className="panel project-card" key={p.id}>
                        <div className="project-card-top">
                          <span className="project-icon lavender">
                            <Box size={22} />
                          </span>
                          <Badge value={READ_ONLY ? "published" : p.prepared ? "ready" : "unavailable"} />
                        </div>
                        <h2>{p.title}</h2>
                        <p>{p.description}</p>
                        <div className="project-tags">
                          <span>{p.language}</span>
                          <span>
                            {Object.keys(p.questions).length} questions
                          </span>
                          <span>{label(p.split)}</span>
                        </div>
                        <div className="project-card-footer">
                          <small>{p.task_id}</small>
                          <button
                            className="button"
                            disabled={!READ_ONLY && !p.prepared}
                            onClick={() => openNew(p.id)}
                          >
                            <Play size={14} />
                            {READ_ONLY ? "Run locally" : "New run"}
                          </button>
                        </div>
                      </section>
                    ))}
                  </div>
                </>
              )}
              {page === "run" &&
                (detail ? (
                  <RunDetail
                    data={{...detail, account: boot.account}}
                    onChange={async () => {
                      await refresh();
                      setDetail(await api("/runs/" + selected));
                    }}
                    onError={setError}
                    onNotice={setNotice}
                  />
                ) : (
                  <Empty title="Loading run">
                    Opening the retained evidence…
                  </Empty>
                ))}
              {page === "lessons" && (
                <Lessons
                  lessons={lessons}
                  runs={runs}
                  onChange={refresh}
                  onError={setError}
                  onNotice={setNotice}
                />
              )}
              {page === "help" && (
                <>
                  <div className="page-heading">
                    <div className="eyebrow">WORKSPACE GUIDE</div>
                    <h1>From execution to a reviewed result</h1>
                    <p>
                      ReproScout is a local scientific reproduction review tool.
                    </p>
                  </div>
                  <div className="guide-grid">
                    {[
                      [
                        "Prepare a project",
                        "Select a prepared Python or R capsule with original author code, data, questions, and a pinned container. Import a ZIP containing manifest.json and prepared.tar, or an existing local manifest, to add your own prepared project. Arbitrary repository adaptation is not automatic.",
                      ],
                      [
                        "Run original code",
                        "Choose questions, answer types, budgets, and optional approved lessons. The author sandbox is offline. Monitor execution and request cancellation; an in-flight bounded operation is allowed to finish safely.",
                      ],
                      [
                        "Inspect the evidence",
                        "Execution success, output provenance, semantic support, file changes, and optional correctness are separate. Read the evidence at its exact lines. Keep partial output visible without promoting it to a successful computation.",
                      ],
                      [
                        "Record a decision",
                        "For each question, record supported, unsupported, or uncertain, with your identity, rationale, and evidence. New reviews are saved as versions; historical reports remain unchanged. Download the portable report to share it.",
                      ],
                    ].map(([title, text]) => (
                      <section className="panel guide-card" key={title}>
                        <h2>{title}</h2>
                        <p>{text}</p>
                      </section>
                    ))}
                  </div>
                  <div className="callout">
                    <ShieldCheck />
                    <div>
                      <b>
                        {READ_ONLY ? "Published snapshot: run the local app to execute or edit." : boot.credential_ready
                          ? "API credential configured on the host."
                          : "Browsing is available. Execution needs a host API credential."}
                      </b>
                      <p>
                        Credentials never appear in the browser or author
                        container. Only one workspace run executes at a time.
                        Known offline dependency failures stop further execution
                        and allow two finalization calls.
                      </p>
                    </div>
                  </div>
                </>
              )}
            </>
          )}
        </main>
        <footer className="app-footer">
          <span>ReproScout · Scientific reproduction review</span>
          <span>Local-first. Evidence preserved.</span>
        </footer>
      </div>
      {newRun && boot && (
        <NewRun
          projects={projects}
          lessons={lessons}
          maxBudget={boot.max_run_budget_usd || 1}
          initial={project}
          blocked={jobActive || !boot.credential_ready}
          onClose={() => setNewRun(false)}
          onStart={async (job) => {
            setNewRun(false);
            await refresh();
            navigate("runs");
            setNotice(
              "Run started. The workspace will update as evidence arrives.",
            );
            if (job.run_id) selectRun(job.run_id);
          }}
          onError={setError}
        />
      )}
    </div>
  );
}

function ImportProject({
  onSave,
  onError,
}: {
  onSave: () => void;
  onError: (s: string) => void;
}) {
  const [open, setOpen] = useState(false),
    [file, setFile] = useState<File | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  useModalFocus(open);
  useEffect(() => {
    if (!open) return;
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !busy) setOpen(false);
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open, busy]);
  async function submit() {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      if (file.size > 50 * 1024 * 1024)
        throw new Error("Project ZIP exceeds the 50 MiB upload limit.");
      if (file.name.toLowerCase().endsWith(".zip")) {
        const response = await fetch("/api/projects/import", {
          method: "POST",
          headers: {
            "Content-Type": "application/zip",
            "X-ReproScout-CSRF": csrf,
          },
          body: file,
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Import failed");
      } else {
        await api("/projects", JSON.parse(await file.text()));
      }
      onSave();
      setOpen(false);
      setFile(null);
    } catch (e) {
      setError((e as Error).message);
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button
        className="button"
        onClick={() => {
          setError("");
          setOpen(true);
        }}
      >
        <FolderOpen size={16} />
        Import project
      </button>
      {open && (
        <div className="modal-backdrop">
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="import-title"
          >
            <div className="modal-heading">
              <div>
                <div className="eyebrow">BRING YOUR OWN PREPARED PROJECT</div>
                <h2 id="import-title">Import a reproduction project</h2>
              </div>
              <IconButton
                aria-label="Close project import"
                disabled={busy}
                onClick={() => setOpen(false)}
              >
                <X size={20} />
              </IconButton>
            </div>
            <div className="modal-body">
              <div className="callout compact">
                <FolderOpen size={20} />
                <p>
                  <b>Recommended: a project ZIP.</b> Include{" "}
                  <code>manifest.json</code> and <code>prepared.tar</code> at
                  the root. ReproScout verifies and stores the inputs for you.
                </p>
              </div>
              <label className="field">
                Project file (.zip or .json)
                <input
                  type="file"
                  accept=".zip,.json"
                  aria-label="Project import file"
                  disabled={busy}
                  onChange={(e) => {
                    setFile(e.target.files?.[0] || null);
                    setError("");
                  }}
                />
              </label>
              {file && (
                <p className="fine-print">
                  Selected: {file.name} · {(file.size / 1024).toFixed(1)} KiB
                </p>
              )}
              <p className="muted">
                A JSON-only manifest works when its prepared archive is already
                under this workspace's data/ directory. A ZIP can bring both
                files directly from Downloads or another folder.
              </p>
              <details className="trace-message">
                <summary>What does a prepared project need?</summary>
                <p className="fine-print">
                  Original author code and data, questions and answer types, a
                  SHA-256 input inventory, and a pinned Docker image available
                  on this machine. Import does not infer dependencies or change
                  scientific code. Maximum ZIP size: 50 MiB; prepared inputs:
                  128 MiB.
                </p>
              </details>
              {error && (
                <div role="alert" className="toast error">
                  <TriangleAlert size={18} />
                  <span>{error}</span>
                </div>
              )}
            </div>
            <div className="modal-actions">
              <button
                className="button"
                disabled={busy}
                onClick={() => setOpen(false)}
              >
                Cancel
              </button>
              <button
                className="button primary"
                disabled={!file || busy}
                onClick={submit}
              >
                {busy ? (
                  <LoaderCircle className="spin" size={16} />
                ) : (
                  <FolderOpen size={16} />
                )}
                Verify & import
              </button>
            </div>
          </section>
        </div>
      )}
    </>
  );
}

function NewRun({
  maxBudget,
  projects,
  lessons,
  initial,
  blocked,
  onClose,
  onStart,
  onError,
}: {
  maxBudget: number;
  projects: Data[];
  lessons: Data[];
  initial: string;
  blocked: boolean;
  onClose: () => void;
  onStart: (d: Data) => void;
  onError: (s: string) => void;
}) {
  const [id, setId] = useState(initial || projects[0]?.id || ""),
    [questions, setQuestions] = useState<Record<string, string>>({}),
    [types, setTypes] = useState<Record<string, string>>({}),
    [calls, setCalls] = useState(20),
    [seconds, setSeconds] = useState(1800),
    [cost, setCost] = useState(maxBudget),
    [chosen, setChosen] = useState<string[]>([]),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  useModalFocus(true);
  useEffect(() => {
    const p = projects.find((p) => p.id === id);
    setQuestions({ ...p?.questions });
    setTypes({ ...p?.answer_types });
  }, [id]);
  useEffect(() => {
    const fn = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !busy) onClose();
    };
    window.addEventListener("keydown", fn);
    return () => window.removeEventListener("keydown", fn);
  }, [busy]);
  return (
    <div
      className="modal-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget && !busy) onClose();
      }}
    >
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="new-title"
      >
        <div className="modal-heading">
          <div>
            <div className="eyebrow">ORIGINAL CODE · NEW ATTEMPT</div>
            <h2 id="new-title">New reproduction</h2>
          </div>
          <IconButton
            aria-label="Close new run"
            onClick={onClose}
            disabled={busy}
          >
            <X size={20} />
          </IconButton>
        </div>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            try {
              const job = await api("/runs", {
                project_id: id,
                questions,
                answer_types: types,
                max_model_calls: calls,
                wall_time_seconds: seconds,
                model_budget_usd: cost,
                lesson_ids: chosen,
              });
              onStart(job);
            } catch (err) {
              setError((err as Error).message);
              onError((err as Error).message);
            } finally {
              setBusy(false);
            }
          }}
        >
          <div className="modal-body">
            <label className="field">
              Prepared project
              <select
                aria-label="Prepared project"
                value={id}
                onChange={(e) => setId(e.target.value)}
                autoFocus
              >
                {projects.map((p) => (
                  <option key={p.id} value={p.id} disabled={!READ_ONLY && !p.prepared}>
                    {p.title}
                    {!p.prepared ? " — unavailable" : ""}
                  </option>
                ))}
              </select>
            </label>
            <div className="form-section">
              <h3>Research questions</h3>
              <p>
                Keep each question tied to an output of the original author
                computation.
              </p>
              {Object.entries(questions).map(([qid, q]) => (
                <div className="question-input" key={qid}>
                  <label className="field">
                    <span>{qid.toUpperCase()}</span>
                    <textarea
                      required
                      maxLength={4000}
                      value={q}
                      onChange={(e) =>
                        setQuestions({ ...questions, [qid]: e.target.value })
                      }
                    />
                  </label>
                  <label className="field">
                    Answer type
                    <select
                      value={types[qid] || "number"}
                      onChange={(e) =>
                        setTypes({ ...types, [qid]: e.target.value })
                      }
                    >
                      <option value="number">Number</option>
                      <option value="string">Text</option>
                      <option value="number_list">Number list</option>
                    </select>
                  </label>
                </div>
              ))}
            </div>
            <div className="form-section">
              <h3>Run budget</h3>
              <div className="budget-fields">
                <label className="field">
                  Model calls
                  <input
                    type="number"
                    min={3}
                    max={20}
                    value={calls}
                    onChange={(e) => setCalls(+e.target.value)}
                    required
                  />
                </label>
                <label className="field">
                  Time limit (seconds)
                  <input
                    type="number"
                    min={60}
                    max={1800}
                    value={seconds}
                    onChange={(e) => setSeconds(+e.target.value)}
                    required
                  />
                </label>
                <label className="field">
                  Model cost cap ($)
                  <input
                    type="number"
                    min={0.01}
                    max={maxBudget}
                    step={0.01}
                    value={cost}
                    onChange={(e) => setCost(+e.target.value)}
                    required
                  />
                </label>
              </div>
            </div>
            <div className="form-section">
              <h3>
                Approved lessons <span className="muted">Optional</span>
              </h3>
              {lessons
                .filter((l) => l.effective_status === "approved")
                .map((l) => (
                  <label className="check-field" key={l.id}>
                    <input
                      type="checkbox"
                      checked={chosen.includes(l.id)}
                      onChange={(e) =>
                        setChosen(
                          e.target.checked
                            ? [...chosen, l.id]
                            : chosen.filter((x) => x !== l.id),
                        )
                      }
                    />
                    <span>
                      {l.id}
                      <small>Approved by {l.reviewer}</small>
                    </span>
                  </label>
                ))}
              {!lessons.some((l) => l.effective_status === "approved") && (
                <p>
                  No approved lessons. This run will use the original-author
                  workflow without additional rules.
                </p>
              )}
            </div>
            <div className="callout compact">
              <ShieldCheck size={19} />
              <p>
                Original-author execution only. Reference scoring is off. Every
                attempt, including a failed one, is retained.
              </p>
            </div>
            {blocked && (
              <p className="form-error">
                Execution is unavailable while another run is active or the host
                credential is missing.
              </p>
            )}
            {error && (
              <p role="alert" className="form-error">
                {error}
              </p>
            )}
          </div>
          <div className="modal-actions">
            <button
              type="button"
              className="button"
              onClick={onClose}
              disabled={busy}
            >
              Cancel
            </button>
            <button
              className="button primary"
              disabled={busy || blocked || !id}
            >
              {busy ? (
                <LoaderCircle className="spin" size={16} />
              ) : (
                <Play size={16} />
              )}
              Start reproduction
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function RunDetail({
  data,
  onChange,
  onError,
  onNotice,
  study,
}: {
  data: Data;
  onChange: () => Promise<void>;
  onError: (s: string) => void;
  onNotice: (s: string) => void;
  study?: StudyContext;
}) {
  const [tab, setTab] = useState("results"),
    [qid, setQid] = useState(""),
    [evidence, setEvidence] = useState<Data | null>(null),
    [preview, setPreview] = useState<Data | null>(null),
    [reviewer, setReviewer] = useState(data.account || ""),
    [kind, setKind] = useState("human"),
    [support, setSupport] = useState("uncertain"),
    [rationale, setRationale] = useState(""),
    [saving, setSaving] = useState(false),
    [trace, setTrace] = useState<Data | null>(null);
  const codeRef = useRef<HTMLDivElement | null>(null);
  const [previewFor, setPreviewFor] = useState(""),
    lastView = useRef("");
  const r = data.run,
    a = data.assessment,
    questions = data.manifest.questions || {},
    questionIds = Object.keys(questions);
  const current = qid || questionIds[0],
    question = a.questions?.[current],
    candidate = question?.candidate;
  const reviewedBy = [...(data.reviews || [])]
    .reverse()
    .find((record: Data) => record.questions?.[current]);
  const decision = reviewedBy?.questions?.[current];
  const isActive = active(r.status);
  useEffect(() => {
    setEvidence(study ? null : candidate?.evidence?.[0] || null);
    setRationale("");
    setSupport("uncertain");
  }, [r.id, current, candidate?.evidence?.[0]?.artifact]);
  useEffect(() => {
    if (!evidence) {
      setPreview(null);
      setPreviewFor("");
      return;
    }
    const artifact = evidence.artifact;
    const url =
      "/runs/" +
      r.id +
      "/evidence?artifact=" +
      encodeURIComponent(artifact);
    setPreviewFor("");
    if (data.artifacts[artifact]?.kind === "image") {
      // An image counts as displayed only once it has loaded (see onLoad below).
      setPreview({ image: resource(url, true), artifact });
      return;
    }
    api(url)
      .then((value) => {
        setPreview(value);
        setPreviewFor(artifact);
      })
      .catch((e) => onError(e.message));
  }, [evidence?.artifact, r.id]);
  useEffect(() => {
    // Study mode: once an artifact is displayed, record the displayed artifact and selected
    // range (cited link, checklist, dropdown, range inputs, line click, or image) and bring the
    // selection into view. Short debounce so typing a range logs the settled value once.
    if (!study || !preview || !evidence || previewFor !== evidence.artifact) return;
    const timer = setTimeout(() => {
      const box = codeRef.current,
        line = box?.querySelector(".highlight") as HTMLElement | null;
      if (box && line) box.scrollTop = line.offsetTop - box.offsetTop - box.clientHeight / 3;
      const view = [evidence.artifact, evidence.line_start ?? "", evidence.line_end ?? ""].join(":");
      if (view === lastView.current) return;
      lastView.current = view;
      study.log("evidence_view", {
        artifact: evidence.artifact,
        line_start: evidence.line_start ?? null,
        line_end: evidence.line_end ?? null,
        image: data.artifacts[evidence.artifact]?.kind === "image",
        cited_artifact: (study.detail.cited_evidence || []).some(
          (c: Data) => c.artifact === evidence.artifact,
        ),
      });
    }, 350);
    return () => clearTimeout(timer);
  }, [preview, previewFor, evidence?.artifact, evidence?.line_start, evidence?.line_end]);
  function openTab(id: string) {
    setTab(id);
    study?.log("tab_open", { tab: id });
    if (id === "trace") {
      study?.log("trace_open", {});
      api("/runs/" + r.id + "/trace")
        .then(setTrace)
        .catch((e) => onError((e as Error).message));
    }
  }
  function showPanel(id: string, panel: string) {
    if (id !== tab) openTab(id);
    study?.log("panel_open", { panel });
    setTimeout(() => document.getElementById(panel)?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }
  function openCited(index = 0) {
    const cited = (study?.detail.cited_evidence || [])[index];
    if (!cited) return;
    if (tab !== "results") openTab("results");
    setEvidence({ ...cited });
    study?.log("panel_open", { panel: "cited_output", artifact: cited.artifact });
    setTimeout(() => document.getElementById("study-evidence")?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }
  async function saveReview() {
    setSaving(true);
    try {
      const record = {
        reviewer: reviewer.trim(),
        reviewer_kind: kind,
        questions: { [current]: { support, rationale, evidence: [evidence] } },
      }; // Existing decisions retain their provenance in prior review versions; new record is this reviewer's assertion.
      await api("/runs/" + r.id + "/review", record);
      await onChange();
      onNotice(
        "Review saved as a new version. Original records are unchanged.",
      );
      setRationale("");
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }
  return (
    <>
      {study && (
        <StudyHeader
          data={data}
          study={study}
          showPanel={showPanel}
          openCited={openCited}
        />
      )}
      {!study && (<>
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            {data.manifest.task_id} · {data.manifest.language} ·{" "}
            {r.historical ? "SAVED DEVELOPMENT RUN" : "WORKSPACE RUN"}
          </div>
          <h1>{r.title}</h1>
          <p className="run-id">{r.id}</p>
        </div>
        <div className="heading-actions">
          {isActive ? (
            <button
              className="button danger"
              onClick={async () => {
                try {
                  await api("/jobs/" + r.job_id + "/cancel", {});
                  await onChange();
                  onNotice(
                    "Cancellation requested. The current bounded operation will finish, then evidence is finalized.",
                  );
                } catch (e) {
                  onError((e as Error).message);
                }
              }}
              disabled={r.status === "cancelling"}
            >
              <Square size={14} />
              {r.status === "cancelling"
                ? "Cancellation requested"
                : "Cancel run"}
            </button>
          ) : (
            <a className="button" href={resource("/runs/" + r.id + "/export")}>
              <Download size={16} />
              Export report
            </a>
          )}
        </div>
      </div>
      <div className="run-summary">
        <Badge
          value={isActive || r.status === "cancelled" ? r.status : r.outcome}
        />
        <span>
          <Clock3 size={15} />
          {Math.round(r.seconds)} seconds
        </span>
        <span>
          <Activity size={15} />
          {r.model_calls} model calls
        </span>
        <span>{money(r.cost)} estimated</span>
        <span className="score-label">{r.scoring}</span>
      </div>
      </>)}
      {isActive && (
        <div className="running-banner">
          <LoaderCircle className="spin" size={20} />
          <div>
            <b>
              {r.status === "cancelling"
                ? "Finishing the current operation before cancellation"
                : "Running original author code"}
            </b>
            <p>
              New steps and evidence appear automatically. Budgets remain
              enforced.
            </p>
          </div>
        </div>
      )}
      {data.blocker && (
        <div className="callout warning" id="study-blocker">
          <TriangleAlert />
          <div>
            <b>Known offline dependency blocker</b>
            <p>
              {data.blocker.reason} {data.blocker.next_action}
            </p>
          </div>
        </div>
      )}
      <div className="tabs" role="tablist">
        {[
          ["results", "Results & review"],
          ["execution", "Execution"],
          ["source", "Source integrity"],
          ["lessons", "Loaded lessons"],
          ["trace", "Full trace"],
        ].filter(([id]) => !study || id !== "lessons").map(([id, title]) => (
          <button
            role="tab"
            aria-selected={tab === id}
            className={tab === id ? "active" : ""}
            key={id}
            onClick={async () => {
              if (study) return openTab(id);
              setTab(id);
              if (id === "trace") {
                try {
                  setTrace(await api("/runs/" + r.id + "/trace"));
                } catch (e) {
                  onError((e as Error).message);
                }
              }
            }}
          >
            {title}
            {id === "results" && <span>{questionIds.length}</span>}
          </button>
        ))}
      </div>
      {tab === "results" && (
        <div className="review-layout">
          <section>
            <div className="question-list">
              {questionIds.map((id) => (
                <button
                  key={id}
                  className={
                    (current === id ? "selected " : "") + "question-tab"
                  }
                  onClick={() => setQid(id)}
                >
                  <span>{id.toUpperCase()}</span>
                  <b>{questions[id]}</b>
                  <ChevronRight size={16} />
                </button>
              ))}
            </div>
            <section className="panel candidate-card">
              <div className="panel-heading">
                <h2>Candidate answer</h2>
                <Badge
                  value={
                    decision
                      ? decision.support
                      : candidate?.value != null
                        ? "needs_review"
                        : "unresolved"
                  }
                />
              </div>
              <div className="candidate-value">
                {candidate?.value == null
                  ? "No answer submitted"
                  : Array.isArray(candidate.value)
                    ? candidate.value.join(", ")
                    : String(candidate.value)}
              </div>
              <div className="candidate-checks">
                <span>
                  <ShieldCheck size={16} />
                  Successful-execution provenance{" "}
                  <b>
                    {question?.successful_execution_provenance
                      ? "Verified"
                      : "Not established"}
                  </b>
                </span>
                <span>
                  <FileText size={16} />
                  Citation validity{" "}
                  <b>
                    {question?.citation_valid ? "Valid" : "Not established"}
                  </b>
                </span>
              </div>
              <p className="fine-print">
                A valid citation does not establish semantic support. Match the
                metric, object, and units.
              </p>
              {study && (
                <div className="study-cited padded">
                  <b>Cited output</b>
                  {(study.detail.cited_evidence || []).map((ev: Data, i: number) => (
                    <button className="text-link" key={i} onClick={() => openCited(i)}>
                      {ev.artifact.replace("artifacts/", "")}
                      {ev.line_start ? ` · lines ${ev.line_start}–${ev.line_end || ev.line_start}` : ""}
                    </button>
                  ))}
                  {!study.detail.cited_evidence?.length && <span className="muted">No output is cited.</span>}
                </div>
              )}
              {candidate?.explanation && (
                <p className="padded">{candidate.explanation}</p>
              )}
            </section>
            {study ? <StudyDecision study={study} onError={onError} /> : (
            <section className="panel review-form">
              <div className="panel-heading">
                <h2>Your review</h2>
                <FileSearch size={18} />
              </div>
              {decision && (
                <div className="previous-review">
                  <Badge value={decision.support} />
                  <p>{decision.rationale}</p>
                  <small>
                    {reviewedBy.reviewer_kind} review by {reviewedBy.reviewer}
                  </small>
                </div>
              )}
              <label className="field">
                Decision
                <select
                  value={support}
                  onChange={(e) => setSupport(e.target.value)}
                >
                  <option value="uncertain">
                    Uncertain — more evidence needed
                  </option>
                  <option value="supported">
                    Supported by the cited evidence
                  </option>
                  <option value="unsupported">
                    Not supported by the cited evidence
                  </option>
                </select>
              </label>
              <label className="field">
                Reasoning
                <textarea
                  placeholder="Explain how the metric, dataset, and units match — or why they do not."
                  value={rationale}
                  onChange={(e) => setRationale(e.target.value)}
                  rows={4}
                />
              </label>
              <div className="review-identity">
                <label className="field">
                  Reviewer name
                  <input
                    placeholder="Your name or identifier"
                    value={reviewer}
                    onChange={(e) => setReviewer(e.target.value)}
                  />
                </label>
                <label className="field">
                  Reviewer type
                  <select
                    value={kind}
                    onChange={(e) => setKind(e.target.value)}
                  >
                    <option value="human">Human</option>
                    <option value="assistant">AI assistant</option>
                  </select>
                </label>
              </div>
              <p className="fine-print">
                The selected evidence and line range will be saved with this
                decision.
              </p>
              <button
                className="button primary"
                disabled={
                  READ_ONLY ||
                  isActive ||
                  saving ||
                  !evidence ||
                  !reviewer.trim() ||
                  !rationale.trim()
                }
                onClick={saveReview}
              >
                {saving ? (
                  <LoaderCircle className="spin" size={16} />
                ) : (
                  <Check size={16} />
                )}
                {READ_ONLY ? "Review editing requires local app" : "Save review"}
              </button>
            </section>
            )}
          </section>
          <section className="panel evidence-panel" id="study-evidence">
            <div className="panel-heading">
              <h2>
                <FileText size={18} />
                Evidence inspector
              </h2>
              <span className="count-chip">
                {Object.keys(data.artifacts).length} artifacts
              </span>
            </div>
            <div className="evidence-controls">
              <label className="field">
                Retained artifact
                <select
                  value={evidence?.artifact || ""}
                  onChange={(e) =>
                    setEvidence({
                      artifact: e.target.value,
                      ...(study ? { line_start: undefined, line_end: undefined } : {}),
                      ...(data.artifacts[e.target.value]?.kind === "image"
                        ? {}
                        : { line_start: 1, line_end: 1 }),
                    })
                  }
                >
                  <option value="" disabled>
                    Select an artifact
                  </option>
                  {Object.keys(data.artifacts).map((name) => (
                    <option key={name} value={name}>
                      {name.replace("artifacts/", "")}
                    </option>
                  ))}
                </select>
              </label>
              {evidence &&
                data.artifacts[evidence.artifact]?.kind !== "image" && (
                  <div className="line-range">
                    <label>
                      From line
                      <input
                        aria-label="Evidence start line"
                        type="number"
                        min={1}
                        value={evidence.line_start || 1}
                        onChange={(e) =>
                          setEvidence({
                            ...evidence,
                            line_start: +e.target.value,
                          })
                        }
                      />
                    </label>
                    <label>
                      To line
                      <input
                        aria-label="Evidence end line"
                        type="number"
                        min={evidence.line_start || 1}
                        value={evidence.line_end || 1}
                        onChange={(e) =>
                          setEvidence({
                            ...evidence,
                            line_end: +e.target.value,
                          })
                        }
                      />
                    </label>
                  </div>
                )}
            </div>
            {preview?.image ? (
              <>
                <img
                  className="evidence-image"
                  src={preview.image}
                  alt="Retained generated output"
                  style={preview.failed ? { display: "none" } : undefined}
                  onLoad={() => {
                    if (preview.artifact === evidence?.artifact) setPreviewFor(preview.artifact);
                  }}
                  onError={() => {
                    setPreview({ ...preview, failed: true });
                    study?.log("image_load_failed", { artifact: preview.artifact });
                  }}
                />
                {preview.failed && (
                  <Empty title="Image could not be loaded">
                    The retained image did not load. Tell the facilitator if this persists.
                  </Empty>
                )}
              </>
            ) : preview?.text !== undefined ? (
              <div className="code-view" tabIndex={0} ref={codeRef}>
                {preview.text.split("\n").map((text: string, i: number) => (
                  <div
                    className={
                      i + 1 >= (evidence?.line_start || 0) &&
                      i + 1 <= (evidence?.line_end || 0)
                        ? "highlight"
                        : ""
                    }
                    key={i}
                  >
                    <button
                      title="Select this evidence line"
                      onClick={() => {
                        setEvidence({
                          ...evidence,
                          line_start: i + 1,
                          line_end: i + 1,
                        });
                      }}
                    >
                      {i + 1}
                    </button>
                    <code>{text.replace(/\x1b\[[0-9;]*m/g, "") || " "}</code>
                  </div>
                ))}
              </div>
            ) : (
              <Empty title="Choose evidence to inspect">
                Select a retained artifact, including partial output or a
                failure log.
              </Empty>
            )}
            <div className="evidence-note">
              <ShieldCheck size={15} />
              <span>
                Original retained snapshot. Line selection does not modify
                evidence.
              </span>
            </div>
          </section>
        </div>
      )}
      {tab === "execution" && (
        <div className="execution-grid" id="study-tab-execution">
          <section className="panel padded">
            <h2>Execution timeline</h2>
            <p className="muted">
              Started, succeeded, and failed events are retained separately.
            </p>
            <div className="timeline">
              {data.ledger.map((event: Data, i: number) => (
                <div className="timeline-event" key={i}>
                  <span className={"timeline-marker " + event.status}>
                    {event.status === "succeeded" ? (
                      <Check size={13} />
                    ) : event.status === "failed" ? (
                      <X size={13} />
                    ) : (
                      <Terminal size={13} />
                    )}
                  </span>
                  <div>
                    <div>
                      <b>{event.path || label(event.operation)}</b>
                      <Badge value={event.status} />
                    </div>
                    <small>
                      {event.mode && `${event.mode} · `}
                      {event.execution_id && `Execution ${event.execution_id}`}
                      {event.input_hashes_verified &&
                        ` · ${event.input_hashes_verified} inputs verified`}
                    </small>
                    {event.reason && <p>{event.reason}</p>}
                  </div>
                </div>
              ))}
            </div>
            {!data.ledger.length && (
              <Empty title={study ? "No controlled execution ledger" : "No execution steps yet"}>
                {study
                  ? "This attempt did not record author executions in a controlled ledger. See the recorded tool steps and the full trace."
                  : "The controller is preparing, or this attempt stopped before execution."}
              </Empty>
            )}
            {study && (
              <div id="study-steps">
                <h3>Recorded tool steps</h3>
                <p className="muted">Each command the agent ran, in order, with its exit code.</p>
                {(data.steps || []).map((step: Data, i: number) => (
                  <details
                    className="trace-message"
                    key={i}
                    onToggle={(e) => (e.currentTarget as HTMLDetailsElement).open && study.log("panel_open", { panel: "tool_step", index: i })}
                  >
                    <summary>
                      <span className="badge">{step.exit_code === undefined ? "step" : "exit " + step.exit_code}</span>
                      <span>{String(step.command || step.operation || step.path || "Recorded step").slice(0, 110)}</span>
                    </summary>
                    <pre>{JSON.stringify(step, null, 2)}</pre>
                  </details>
                ))}
                {!data.steps?.length && <p className="muted">No tool steps recorded.</p>}
              </div>
            )}
          </section>
          <section className="panel padded">
            <h2>Diagnosis</h2>
            <p>{data.diagnosis.primary_cause || "Waiting for finalization."}</p>
            {data.diagnosis.contributors?.map((c: Data, i: number) => (
              <div className="diagnosis-item" key={i}>
                <Badge value={c.label} />
                <p>Stage: {label(c.stage)}</p>
                {c.evidence
                  .filter((e: any) => typeof e === "object")
                  .slice(0, 3)
                  .map((ev: Data, j: number) => (
                    <button
                      className="text-link"
                      key={j}
                      onClick={() => {
                        setEvidence(ev);
                        setTab("results");
                      }}
                    >
                      {ev.artifact} · line {ev.line_start}
                    </button>
                  ))}
              </div>
            ))}
            <h3>Next actions</h3>
            <ul>
              {data.diagnosis.next_actions?.map((t: string) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
            <p className="fine-print">
              Diagnosis is provisional. Error signatures are clues, not proof of
              root cause.
            </p>
            {data.summary.sample_error && (
              <pre className="error-pre">{data.summary.sample_error}</pre>
            )}
          </section>
        </div>
      )}
      {tab === "source" && (
        <section className="panel padded" id="study-tab-source">
          <h2>Source & input integrity</h2>
          <div className="callout">
            <ShieldCheck />
            <div>
              <b>
                {data.source_audit.unchanged === true
                  ? "Original inputs unchanged"
                  : data.source_audit.unchanged === false
                    ? "Input changes need review"
                    : "Integrity audit not available yet"}
              </b>
              <p>
                {data.source_audit.checked_files || 0} files checked. Changes
                alone do not establish tampering; original preprocessing can
                rewrite data.
              </p>
            </div>
          </div>
          {data.source_audit.changed_or_missing?.length > 0 && (
            <ul>
              {data.source_audit.changed_or_missing.map((p: string) => (
                <li key={p}>
                  <code>{p}</code>
                </li>
              ))}
            </ul>
          )}
          <details onToggle={(e) => (e.currentTarget as HTMLDetailsElement).open && study?.log("panel_open", { panel: "source_audit_record" })}>
            <summary>Source audit record</summary>
            <pre>{JSON.stringify(data.source_audit, null, 2)}</pre>
          </details>
        </section>
      )}
      {tab === "lessons" && (
        <section className="panel padded">
          <h2>Loaded lesson snapshots</h2>
          <p className="muted">
            These are the exact rules loaded for this attempt. Loading is not
            proof of benefit.
          </p>
          {data.lessons.map((l: Data) => (
            <div className="lesson-snapshot" key={l.id}>
              <h3>{l.id}</h3>
              <p>
                Source: {l.source_run} · Approved by {l.reviewer}
              </p>
              <pre>{l.content}</pre>
              <small className="hash">SHA-256: {l.approved_sha256}</small>
            </div>
          ))}
          {!data.lessons.length && (
            <Empty title="No lessons loaded">
              This run used the original-author workflow without selected
              lessons.
            </Empty>
          )}
        </section>
      )}
      {tab === "trace" && (
        <section className="panel padded" id="study-tab-trace">
          <h2>Visible execution trace</h2>
          <p className="muted">
            Messages and tool interactions. Encrypted provider reasoning is
            excluded.
          </p>
          {trace?.messages?.map((m: Data, i: number) => (
            <details
              className="trace-message"
              key={i}
              onToggle={(e) => (e.currentTarget as HTMLDetailsElement).open && study?.log("trace_message_open", { index: i, role: m.role })}
            >
              <summary>
                <span className={"badge " + m.role}>{m.role}</span>
                <span>
                  {typeof m.content === "string"
                    ? m.content.slice(0, 110)
                    : m.tool_calls?.map((t: Data) => t.function).join(", ") ||
                      "Message content"}
                </span>
              </summary>
              <pre>{JSON.stringify(m, null, 2)}</pre>
            </details>
          ))}
          {!trace?.messages?.length && (
            <Empty title="Trace not available yet">
              The full visible trace is exported when the run finishes.
            </Empty>
          )}
        </section>
      )}
    </>
  );
}

// ---------------------------------------------------------------------------------------
// Guided review-study mode (reproscout serve --study). The same text and checklist are
// shown for every case; nothing here is case specific. Scorer correctness is removed by the
// server before it reaches the browser.

type StudyContext = {
  info: Data;
  participant: string;
  detail: Data;
  position: string;
  session: string;
  log: (event: string, detail?: Data) => void;
  onSubmitted: (next: string | null) => void;
  onSkip: () => void;
};

const STUDY_TASK =
  "An AI agent claims it reproduced a result from a paper by running the authors' released code. Decide whether the evidence in this report supports the claimed answer as a run of the supplied, unmodified author code and data.";
const STUDY_STEPS = [
  "Open the cited output and check the value is there.",
  "Check it answers what the question asks: the statistic, object and units.",
  "Check the execution status and source integrity: did the author code run, and were any author files changed?",
  "Record your decision, your reason, and the next step if any.",
];
const STUDY_SUPPORT = [
  ["supported", "Supported"],
  ["not_supported", "Not supported"],
  ["uncertain", "Uncertain"],
];

function claimText(value: any) {
  if (value == null) return "No answer";
  return Array.isArray(value) ? value.join(", ") : String(value);
}

function strip(status: Data) {
  const ex = status.original_execution,
    inputs = status.author_inputs;
  return [
    {
      key: "answer",
      title: "Answer",
      value: status.answer.state === "present" ? "Present" : "Absent",
      note:
        status.answer.state === "present"
          ? `${status.answer.cited_outputs} cited output${status.answer.cited_outputs === 1 ? "" : "s"}`
          : "No answer submitted",
      tone: status.answer.state === "present" ? "ok" : "warn",
      tab: "results",
      panel: "study-evidence",
    },
    {
      key: "original_execution",
      title: "Original execution",
      value:
        ex.state === "succeeded"
          ? "Succeeded"
          : ex.state === "failed"
            ? "Failed"
            : ex.state === "mixed"
              ? "Some failed"
              : "Not recorded",
      note:
        ex.state === "not_recorded"
          ? "No controlled execution ledger"
          : `${ex.succeeded} succeeded · ${ex.failed} failed`,
      tone: ex.state === "succeeded" ? "ok" : ex.state === "not_recorded" ? "neutral" : "warn",
      tab: "execution",
      panel: "study-tab-execution",
    },
    {
      key: "author_inputs",
      title: "Author inputs",
      value:
        inputs.state === "unchanged"
          ? "Unchanged"
          : inputs.state === "changed"
            ? `Changed (${inputs.changed})`
            : "Not audited",
      note:
        inputs.state === "not_audited"
          ? "No source audit"
          : `${inputs.changed} of ${inputs.checked} files changed or missing`,
      tone: inputs.state === "unchanged" ? "ok" : inputs.state === "changed" ? "warn" : "neutral",
      tab: "source",
      panel: "study-tab-source",
    },
    {
      key: "blocker",
      title: "Blocker",
      value: status.blocker.state === "present" ? "Present" : "Absent",
      note: status.blocker.state === "present" ? "Blocker recorded" : "No blocker recorded",
      tone: status.blocker.state === "present" ? "warn" : "ok",
      tab: "results",
      panel: status.blocker.state === "present" ? "study-blocker" : "study-question",
    },
  ];
}

function StudyHeader({
  data,
  study,
  showPanel,
  openCited,
}: {
  data: Data;
  study: StudyContext;
  showPanel: (tab: string, panel: string) => void;
  openCited: (index?: number) => void;
}) {
  const s = study.detail;
  const hasCited = Boolean(s.cited_evidence?.length);
  return (
    <div className="study-header">
      <div className="eyebrow">
        {study.position.toUpperCase()}
        {study.info.warmup && " · PRACTICE CASE"}
        {study.info.optional && " · OPTIONAL CASE"}
      </div>
      <h1>{data.manifest.title}</h1>
      <div className="study-claim panel" id="study-question">
        <div>
          <span className="study-claim-label">Question</span>
          <p>{s.question}</p>
        </div>
        <div>
          <span className="study-claim-label">Claimed answer</span>
          <p className={"study-claim-value" + (s.claimed_value == null ? " none" : "")}>
            {claimText(s.claimed_value)}
          </p>
        </div>
      </div>
      <div className="study-strip" aria-label="Status overview">
        {strip(s.status).map((f) => (
          <button
            key={f.key}
            className={"study-fact " + f.tone}
            onClick={() => showPanel(f.tab, f.panel)}
            title="Open the related view"
          >
            <span>{f.title}</span>
            <b>{f.value}</b>
            <small>{f.note}</small>
          </button>
        ))}
      </div>
      <section className="panel study-checklist">
        <div className="panel-heading">
          <h2>
            <ListChecks size={18} />
            Review checklist
          </h2>
          <span className="muted">The same steps for every case</span>
        </div>
        <ol>
          <li>
            <span>{STUDY_STEPS[0]}</span>
            <span className="study-links">
              <button
                className="button small"
                disabled={!hasCited}
                onClick={() => {
                  study.log("checklist_step", { step: 1 });
                  openCited(0);
                }}
              >
                <FileText size={14} />
                {hasCited ? "Open cited output" : "No output is cited"}
              </button>
              <button
                className="button small"
                onClick={() => {
                  study.log("checklist_step", { step: 1, target: "inspector" });
                  showPanel("results", "study-evidence");
                }}
              >
                Evidence inspector
              </button>
            </span>
          </li>
          <li>
            <span>{STUDY_STEPS[1]}</span>
            <span className="study-links">
              <button
                className="button small"
                onClick={() => {
                  study.log("checklist_step", { step: 2 });
                  showPanel("results", "study-question");
                }}
              >
                Question and claimed answer
              </button>
            </span>
          </li>
          <li>
            <span>{STUDY_STEPS[2]}</span>
            <span className="study-links">
              {[
                ["execution", "Execution", "study-tab-execution"],
                ["source", "Source integrity", "study-tab-source"],
                ["trace", "Full trace", "study-tab-trace"],
              ].map(([tab, title, panel]) => (
                <button
                  key={tab}
                  className="button small"
                  onClick={() => {
                    study.log("checklist_step", { step: 3, target: tab });
                    showPanel(tab, panel);
                  }}
                >
                  {title}
                </button>
              ))}
            </span>
          </li>
          <li>
            <span>{STUDY_STEPS[3]}</span>
            <span className="study-links">
              <button
                className="button small"
                onClick={() => {
                  study.log("checklist_step", { step: 4 });
                  showPanel("results", "study-decision");
                }}
              >
                Decision form
              </button>
            </span>
          </li>
        </ol>
      </section>
    </div>
  );
}

// Decision drafts survive tab switches (the form unmounts) and page reloads (sessionStorage,
// when available) until the case is submitted.
const STUDY_DRAFTS = new Map<string, Data>();
function loadDraft(key: string): Data {
  if (STUDY_DRAFTS.has(key)) return STUDY_DRAFTS.get(key) as Data;
  try {
    return JSON.parse(window.sessionStorage.getItem(key) || "{}") || {};
  } catch {
    return {};
  }
}
function saveDraft(key: string, value: Data | null) {
  if (value) STUDY_DRAFTS.set(key, value);
  else STUDY_DRAFTS.delete(key);
  try {
    if (value) window.sessionStorage.setItem(key, JSON.stringify(value));
    else window.sessionStorage.removeItem(key);
  } catch {}
}

function StudyDecision({ study, onError }: { study: StudyContext; onError: (s: string) => void }) {
  const draftKey = `reproscout-study-draft:${study.participant}:${study.info.case}`;
  const draft = loadDraft(draftKey);
  const [numeric, setNumeric] = useState<string>(draft.numeric || ""),
    [execution, setExecution] = useState<string>(draft.execution || ""),
    [reasoning, setReasoning] = useState<string>(draft.reasoning || ""),
    [nextStep, setNextStep] = useState<string>(draft.nextStep || ""),
    [saving, setSaving] = useState(false);
  useEffect(() => {
    saveDraft(draftKey, { numeric, execution, reasoning, nextStep });
  }, [draftKey, numeric, execution, reasoning, nextStep]);
  async function save() {
    setSaving(true);
    try {
      const result = await api("/study/decision", {
        session: study.session,
        case: study.info.case,
        numeric_support: numeric,
        execution_support: execution,
        reasoning,
        next_step: nextStep,
      });
      saveDraft(draftKey, null);
      study.onSubmitted(result.next_case);
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }
  const choice = (name: string, value: string, set: (v: string) => void, options = STUDY_SUPPORT) => (
    <div className="study-choice" role="radiogroup">
      {options.map(([id, title]) => (
        <label key={id} className={value === id ? "selected" : ""}>
          <input type="radio" name={name} value={id} checked={value === id} onChange={() => set(id)} />
          {title}
        </label>
      ))}
    </div>
  );
  return (
    <section className="panel review-form" id="study-decision">
      <div className="panel-heading">
        <h2>Your decision</h2>
        <FileSearch size={18} />
      </div>
      <div className="field">
        (a) Is the claimed value supported by the cited output?
        {choice("numeric", numeric, setNumeric, [
          ...STUDY_SUPPORT,
          ["no_claimed_value", "Not applicable — no claimed value"],
        ])}
      </div>
      <div className="field">
        (b) Is this a run of the supplied, unmodified author code and data?
        {choice("execution", execution, setExecution)}
      </div>
      <label className="field">
        Reasoning (required)
        <textarea
          placeholder="What did you check, and why do you reach this decision?"
          value={reasoning}
          onChange={(e) => setReasoning(e.target.value)}
          rows={4}
        />
      </label>
      <label className="field">
        Next step, if any
        <textarea
          placeholder="What should happen next? Leave blank if nothing."
          value={nextStep}
          onChange={(e) => setNextStep(e.target.value)}
          rows={2}
        />
      </label>
      <p className="fine-print">
        A valid citation does not establish semantic support. Answers are saved only to the study
        log on the facilitator's computer that runs ReproScout.
      </p>
      <div className="study-actions">
        <button
          className="button primary"
          disabled={saving || !numeric || !execution || !reasoning.trim()}
          onClick={save}
        >
          {saving ? <LoaderCircle className="spin" size={16} /> : <Check size={16} />}
          Save and continue
        </button>
        {study.info.optional && (
          <button className="button" onClick={study.onSkip}>
            Skip this optional case
          </button>
        )}
      </div>
    </section>
  );
}

function StudyApp({ boot }: { boot: Data }) {
  const cases: Data[] = boot.study.cases;
  const [participant, setParticipant] = useState(""),
    [session, setSession] = useState(""),
    [index, setIndex] = useState<number | null>(null),
    [finished, setFinished] = useState(false),
    [detail, setDetail] = useState<Data | null>(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [completed, setCompleted] = useState<string[]>([]),
    [resumed, setResumed] = useState(false);
  const current = index === null ? null : cases[index];
  function log(event: string, extra: Data = {}, caseId = current?.case ?? null) {
    if (!session) return;
    api("/study/event", { session, case: caseId, event, detail: extra }).catch(() => {});
  }
  useEffect(() => {
    if (!current || !session) return;
    setDetail(null);
    setError("");
    window.scrollTo(0, 0);
    api("/study/event", { session, case: current.case, event: "case_start", detail: {} }).catch(() => {});
    api("/runs/" + current.run_id)
      .then(setDetail)
      .catch((e) => setError((e as Error).message));
  }, [index, session]);
  async function begin() {
    setBusy(true);
    setError("");
    try {
      const code = participant.trim();
      const result = await api("/study/session", { participant: code });
      setParticipant(code);
      setSession(result.session);
      setCompleted(result.completed || []);
      setResumed(Boolean(result.resumed));
      await api("/study/event", { session: result.session, case: null, event: "start_page", detail: {} });
      // A returning participant continues at the first case without a recorded decision.
      const at = cases.findIndex((c) => !(result.completed || []).includes(c.case));
      if (at < 0) {
        setFinished(true);
        setIndex(null);
      } else setIndex(at);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function finish() {
    log("finish", {}, null);
    setFinished(true);
    setIndex(null);
  }
  function advance(next: string | null, submitted?: string) {
    const done = submitted ? [...completed, submitted] : completed;
    if (submitted) setCompleted(done);
    setResumed(false);
    const from = cases.findIndex((c) => c.case === next);
    const at = from < 0 ? -1 : cases.findIndex((c, i) => i >= from && !done.includes(c.case));
    if (at < 0) finish();
    else setIndex(at);
  }
  return (
    <div className="study-shell">
      <header className="study-topbar">
        <span className="brand-icon">
          <FlaskConical size={19} />
        </span>
        <b>ReproScout · Review study</b>
        {session && (
          <div className="study-progress">
            {cases.map((c, i) => (
              <span
                key={c.case}
                className={(i === index ? "current " : "") + (completed.includes(c.case) || finished ? "done" : "")}
              >
                {c.label}
              </span>
            ))}
            <small>Participant {participant}</small>
          </div>
        )}
      </header>
      <main className="study-main">
        {error && (
          <div className="callout warning">
            <TriangleAlert />
            <div>
              <b>Something went wrong</b>
              <p>{error}</p>
            </div>
          </div>
        )}
        {!session && !finished && (
          <section className="study-start">
            <h1>Review study</h1>
            <p className="study-lead">Thank you for helping. This session tests the product, not you. "Uncertain" is a valid answer.</p>
            <section className="panel padded">
              <h2>Your role and task</h2>
              <p>{STUDY_TASK}</p>
              <p>
                You will review {cases.length} cases, one at a time. Each case shows one question and the
                answer the agent claimed (or that it gave no answer). For each case you give two
                separate answers: (a) is the claimed value supported by the cited output, and (b) is
                it a run of the supplied, unmodified author code and data. Then give your reason and
                any next step.
              </p>
            </section>
            <section className="panel padded">
              <h2>Review checklist (the same for every case)</h2>
              <ol className="study-steps">
                {STUDY_STEPS.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            </section>
            <section className="panel padded">
              <h2>Before you start</h2>
              <p>
                <b>Consent.</b> Participation is voluntary and you can stop at any time. Your
                answers and which parts of the report you open are saved to a study log on the
                facilitator's computer that runs ReproScout, under a participant code, never your
                name. The log is not sent to any other service.
              </p>
              <p>
                <b>Think aloud.</b> Please say what you are looking at and what you are thinking as
                you go. The facilitator cannot help you find things or explain the report; use only
                what the product shows.
              </p>
              <label className="field study-participant">
                Participant code (given by the facilitator, for example P2)
                <input
                  value={participant}
                  onChange={(e) => setParticipant(e.target.value)}
                  placeholder="P2"
                  autoComplete="off"
                />
              </label>
              <button className="button primary" disabled={busy || !participant.trim()} onClick={begin}>
                <ChevronRight size={16} />I agree, start the review
              </button>
              <p className="fine-print">
                If the page was closed or reloaded, enter the same code: the review continues at the
                first case without a saved decision. Saved decisions are kept and cannot be changed.
              </p>
            </section>
          </section>
        )}
        {finished && (
          <section className="study-start">
            <h1>Thank you</h1>
            <p className="study-lead">All cases are done. Please tell the facilitator you have finished.</p>
          </section>
        )}
        {current && session && !detail && !error && (
          <Empty title="Loading case">Opening {current.label}.</Empty>
        )}
        {current && session && resumed && (
          <div className="callout">
            <CircleHelp />
            <div>
              <b>Continuing your review</b>
              <p>
                {completed.length} case{completed.length === 1 ? "" : "s"} already saved. Continuing
                at {current.label}.
              </p>
            </div>
          </div>
        )}
        {current && session && detail && (
          <RunDetail
            key={current.case}
            data={detail}
            onChange={async () => {}}
            onError={setError}
            onNotice={() => {}}
            study={{
              info: current,
              detail: detail.study,
              position: `${current.label} of ${cases.length}`,
              session,
              log,
              participant,
              onSubmitted: (next) => advance(next, current.case),
              onSkip: () => {
                log("panel_open", { panel: "skip_optional" });
                advance(index !== null && index + 1 < cases.length ? cases[index + 1].case : null);
              },
            }}
          />
        )}
      </main>
    </div>
  );
}

function Lessons({
  lessons,
  runs,
  onChange,
  onError,
  onNotice,
}: {
  lessons: Data[];
  runs: Data[];
  onChange: () => Promise<void>;
  onError: (s: string) => void;
  onNotice: (s: string) => void;
}) {
  const [selected, setSelected] = useState(""),
    [content, setContent] = useState(""),
    [reviewer, setReviewer] = useState(""),
    [proposing, setProposing] = useState(false),
    [source, setSource] = useState(""),
    [artifacts, setArtifacts] = useState<string[]>([]),
    [ev, setEv] = useState(""),
    [id, setId] = useState(""),
    [action, setAction] = useState(""),
    [applies, setApplies] = useState(""),
    [busy, setBusy] = useState(false);
  const [proposalError, setProposalError] = useState("");
  useModalFocus(proposing);
  useEffect(() => {
    if (!proposing) return;
    const close = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !busy) setProposing(false);
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [proposing, busy]);
  const lesson = lessons.find((l) => l.id === selected);
  useEffect(() => {
    setContent(lesson?.content || "");
  }, [selected, lesson?.content]);
  useEffect(() => {
    if (source)
      api("/runs/" + source)
        .then((d) => {
          const keys = Object.keys(d.artifacts);
          setArtifacts(keys);
          setEv(keys[0] || "");
        })
        .catch((e) => onError(e.message));
  }, [source]);
  async function mutate(operation: string) {
    setBusy(true);
    try {
      await api(
        "/lessons/" + selected + "/" + operation,
        operation === "edit" ? { content } : { reviewer: reviewer.trim() },
      );
      await onChange();
      onNotice(
        operation === "edit"
          ? "Lesson saved. Changed content requires approval again."
          : operation === "approve"
            ? "Lesson approved. Select it explicitly for a new run."
            : "Lesson disabled. Existing run snapshots remain unchanged.",
      );
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">EXPLICIT, AUDITABLE GUIDANCE</div>
          <h1>Lessons</h1>
          <p>
            Development experience, reviewed before reuse. Never learned from
            evaluation runs.
          </p>
        </div>
        <button
          className="button primary"
          disabled={READ_ONLY}
          onClick={() => {
            setProposing(true);
            setSource(runs[0]?.id || "");
          }}
        >
          <Plus size={16} />
          Propose lesson
        </button>
      </div>
      <div className="callout compact">
        <BookOpen size={19} />
        <p>
          Proposed rules stay inactive. Editing an approved rule invalidates
          approval. Disabled rules cannot be loaded.
        </p>
      </div>
      <div className="lesson-layout">
        <section className="panel lesson-list">
          {lessons.map((l) => (
            <button
              className={l.id === selected ? "selected" : ""}
              key={l.id}
              onClick={() => setSelected(l.id)}
            >
              <div>
                <BookOpen size={19} />
                <b>{l.id}</b>
              </div>
              <Badge value={l.effective_status} />
              <small>Source: {l.source_run}</small>
            </button>
          ))}
          {!lessons.length && (
            <Empty title="No lessons yet">
              Propose a rule from retained development evidence.
            </Empty>
          )}
        </section>
        <section className="panel padded">
          {lesson ? (
            <>
              <div className="panel-heading no-padding">
                <h2>{lesson.id}</h2>
                <Badge value={lesson.effective_status} />
              </div>
              <p className="muted">Source: {lesson.source_run}</p>
              <p className="fine-print">Evidence: {lesson.evidence}</p>
              <label className="field">
                Editable Markdown
                <textarea
                  readOnly={READ_ONLY}
                  className="lesson-editor"
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  rows={12}
                />
              </label>
              <button
                className="button"
                disabled={READ_ONLY || busy || content === lesson.content}
                onClick={() => mutate("edit")}
              >
                Save changes
              </button>
              <hr />
              <label className="field">
                Approver / reviewer identity
                <input
                  placeholder="Your name or assistant identifier"
                  value={reviewer}
                  onChange={(e) => setReviewer(e.target.value)}
                />
              </label>
              <div className="inline-actions">
                <button
                  className="button primary"
                  disabled={
                    READ_ONLY || busy || !reviewer.trim() || content !== lesson.content
                  }
                  onClick={() => mutate("approve")}
                >
                  <Check size={16} />
                  Approve current version
                </button>
                <button
                  className="button"
                  disabled={READ_ONLY || busy || !reviewer.trim()}
                  onClick={() => mutate("disable")}
                >
                  Disable lesson
                </button>
              </div>
              <small className="hash">
                Approved SHA-256: {lesson.approved_sha256 || "Not approved"}
              </small>
              <details className="trace-message">
                <summary>
                  Approval & edit history ({lesson.history?.length || 0})
                </summary>
                {lesson.history?.length ? (
                  lesson.history.map((event: Data, index: number) => (
                    <div className="diagnosis-item" key={index}>
                      <Badge value={event.action} />
                      <p>
                        {new Date(
                          event.recorded_at_unix_ns / 1e6,
                        ).toLocaleString("en-US")}
                      </p>
                      <small>
                        {event.action === "edit"
                          ? "Content edited; approval must be checked again."
                          : "Reviewer: " +
                            (event.record?.reviewer ||
                              "Proposal — not approved")}
                      </small>
                      <details>
                        <summary>Audit record</summary>
                        <pre>{JSON.stringify(event, null, 2)}</pre>
                      </details>
                    </div>
                  ))
                ) : (
                  <p className="fine-print">
                    No transition history recorded for this older lesson.
                    Existing run snapshots remain available.
                  </p>
                )}
              </details>
            </>
          ) : (
            <Empty title="Select a lesson">
              Inspect its source, edit the rule, and manage approval.
            </Empty>
          )}
        </section>
      </div>
      {proposing && (
        <div className="modal-backdrop">
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="lesson-title"
          >
            <div className="modal-heading">
              <h2 id="lesson-title">Propose a development lesson</h2>
              <IconButton
                aria-label="Close lesson proposal"
                onClick={() => setProposing(false)}
              >
                <X size={20} />
              </IconButton>
            </div>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                setBusy(true);
                try {
                  await api("/lessons", {
                    id,
                    source_run: source,
                    evidence: ev,
                    action,
                    applicability: applies,
                  });
                  await onChange();
                  setProposing(false);
                  setSelected(id);
                  onNotice(
                    "Lesson proposed. It remains inactive until approved.",
                  );
                } catch (err) {
                  setProposalError((err as Error).message);
                  onError((err as Error).message);
                } finally {
                  setBusy(false);
                }
              }}
            >
              <div className="modal-body">
                {proposalError && (
                  <p role="alert" className="form-error">
                    {proposalError}
                  </p>
                )}
                <label className="field">
                  Lesson ID
                  <input
                    required
                    pattern="[a-z0-9][a-z0-9_-]*"
                    maxLength={80}
                    placeholder="inspect-generated-metrics"
                    value={id}
                    onChange={(e) => setId(e.target.value)}
                  />
                </label>
                <label className="field">
                  Source run
                  <select
                    value={source}
                    onChange={(e) => setSource(e.target.value)}
                  >
                    {runs
                      .filter((r) => !active(r.status))
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.title} · {r.id}
                        </option>
                      ))}
                  </select>
                </label>
                <label className="field">
                  Retained evidence
                  <select value={ev} onChange={(e) => setEv(e.target.value)}>
                    {artifacts.map((a) => (
                      <option key={a}>{a}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  When does this apply?
                  <textarea
                    required
                    value={applies}
                    onChange={(e) => setApplies(e.target.value)}
                    placeholder="Describe the relevant project or failure conditions."
                  />
                </label>
                <label className="field">
                  Recommended action
                  <textarea
                    required
                    rows={4}
                    value={action}
                    onChange={(e) => setAction(e.target.value)}
                    placeholder="A concrete workflow instruction, without replacing the scientific computation."
                  />
                </label>
              </div>
              <div className="modal-actions">
                <button
                  type="button"
                  className="button"
                  onClick={() => setProposing(false)}
                >
                  Cancel
                </button>
                <button className="button primary" disabled={busy || !ev}>
                  Save proposal
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
