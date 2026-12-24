import { usePages } from "./paging";
import { useState } from "react";
import { lazy, Suspense } from "react";
const Chart = lazy(() => import("./Chart"));
import { ArrowRight, Plus } from "lucide-react";
import {
  read,
  request,
  prefix,
  del,
  date,
  type Row,
  type Props,
  type Twin,
  type Stats,
} from "./api";
import { Chat } from "./chat";
import { Library } from "./library";
import { Decisions } from "./decisions";
import { Orb } from "./Orb";
export function Page(p: Props & { path: string; count: number }) {
  switch (p.path) {
    case "ai-chat":
      return <Chat {...p} />;
    case "knowledge-base":
      return <Library {...p} kind="documents" />;
    case "memory-explorer":
      return <Library {...p} kind="memories" />;
    case "learning-center":
      return <Library {...p} kind="feedback" />;
    case "clone-studio":
    case "personality-lab":
      return <Studio {...p} />;
    case "roles":
      return <Roles {...p} />;
    case "settings":
      return <Settings {...p} />;
    case "decision-simulator":
      return <Decisions {...p} />;
    case "analytics":
      return <Analytics {...p} />;
    default:
      return <Overview {...p} />;
  }
}
function Overview(p: Props & { count: number }) {
  const counts = read<Record<string, number>>(p.base + "counts").data,
    chat = read<Row[]>(p.base + "list/conversations"),
    dec = read<Row[]>(p.base + "list/decisions");
  return (
    <>
      <div className="banner">
        <section>
          <small>
            <i /> ACTIVE TWIN
          </small>
          <h2>{p.t.name}</h2>
          <p>
            {p.t.profile.Goals ||
              "Personalize your twin with memories, goals and sources."}
          </p>
          <button className="primary" onClick={() => p.go("/ai-chat")}>
            Start a conversation <ArrowRight size={16} />
          </button>
        </section>
        <Orb />
      </div>
      <div className="tiles">
        {[
          ["Twins", p.count, "clone-studio"],
          ["Documents", counts?.documents, "knowledge-base"],
          ["Approved memories", counts?.memories, "memory-explorer"],
          ["Decisions", counts?.decisions, "decision-simulator"],
        ].map(([n, v, s]) => (
          <button key={n} className="card" onClick={() => p.go("/" + s)}>
            <p>{n}</p>
            <h2>{v ?? "—"}</h2>
          </button>
        ))}
      </div>
      <div className="cols">
        {[chat, dec].map((q, i) => (
          <section className="card" key={i}>
            <h3>Recent {i ? "decisions" : "conversations"}</h3>
            {!q.data?.length && <p>Nothing here yet.</p>}
            {q.data?.slice(0, 5).map((x) => (
              <p key={x.id}>
                {x.title} · {date(x.created)}
              </p>
            ))}
            <button
              onClick={() => p.go(i ? "/decision-simulator" : "/ai-chat")}
            >
              Open {i ? "simulator" : "chat"} →
            </button>
          </section>
        ))}
      </div>
      <Resources {...p} />
    </>
  );
}
function Resources({ sys, t }: Props) {
  return (
    <section className="card">
      <h3>Local runtime · {t.config.model}</h3>
      {sys ? (
        <>
          <div className="tiles">
            {[
              ["CPU", sys.cpu],
              ["RAM", sys.ram],
              ["GPU", sys.gpu],
              [
                "VRAM",
                sys.total
                  ? Math.round((100 * sys.used) / sys.total)
                  : undefined,
              ],
            ].map(([k, v]) => (
              <label key={k}>
                {k} · {v === undefined ? "Unavailable" : v + "%"}
                <progress max={100} value={v ?? 0} />
              </label>
            ))}
          </div>
          <p>
            {sys.temp &&
              sys.temp + " °C · " + sys.used + " / " + sys.total + " MiB · "}
            {sys.cooldown ? "Cooling" : sys.busy ? "Generating" : "Idle"} ·{" "}
            {sys.loaded
              .map(
                (x) =>
                  x.name +
                  " " +
                  (x.vram === 0
                    ? "CPU only"
                    : Math.round((x.vram / x.size) * 100) + "% GPU"),
              )
              .join(", ") || "No model loaded"}
          </p>
        </>
      ) : (
        <p>Checking resources…</p>
      )}
    </section>
  );
}
function Analytics(p: Props) {
  const soaks =
    read<
      {
        run: string;
        status: string;
        elapsed: number;
        calls: number;
        tokens: number;
        peaks?: { temp: number; vram: number };
        median_tps?: number;
        cooldown: number;
      }[]
    >("system/soaks").data;
  const behavior = read<{
    calls: number;
    role_matches: number;
    style_before: number;
    style_after: number;
    peaks: number[];
    median_absolute_token_error: number;
    median_seconds: number;
  }>("system/behavior").data;
  const report = read<{
    created: number;
    queries: number;
    recall1: number;
    precision1: number;
    mrr5: number;
    cached_ms: number;
    uncached_ms: number;
  }>("system/evaluation").data;
  const rows = usePages<{ data: Stats; created: number }>(
      p.base + "list/usage",
    ),
    calls = rows.data?.map((x) => ({ ...x.data, time: date(x.created) })) || [];
  const hits = calls.reduce((n, x) => n + x.hits, 0),
    total = hits + calls.reduce((n, x) => n + x.misses, 0);
  return (
    <>
      <h2>Analytics</h2>
      <Resources {...p} />
      {!!soaks?.length && (
        <section className="card">
          <h3>Hardware stress tests</h3>
          <p>Local inference runs · sampled system peaks</p>
          {soaks.map((s) => (
            <details key={s.run}>
              <summary>
                {s.run.slice(5)} · {s.status} · {Math.round(s.elapsed)}s
              </summary>
              <p>
                {s.calls} calls · {s.tokens} output tokens ·{" "}
                {s.median_tps?.toFixed(1) ?? "—"} tok/s median ·{" "}
                {Math.round(s.cooldown ?? 0)}s cooling
              </p>
              {s.peaks && (
                <p>
                  Peak GPU temperature {s.peaks.temp} °C · {s.peaks.vram} MiB
                  VRAM
                </p>
              )}
            </details>
          ))}
        </section>
      )}
      <section className="card">
        {behavior && (
          <>
            <h3>Local behavior checks</h3>
            <p>
              Role format · {behavior.role_matches}/{behavior.calls} matches.
              Style markers · {behavior.style_before}/{behavior.calls / 2}{" "}
              before and {behavior.style_after}/{behavior.calls / 2} after
              correction.
            </p>
            <p>
              Median response {behavior.median_seconds.toFixed(2)} s · median
              absolute estimate error {behavior.median_absolute_token_error}{" "}
              tokens. Peak system RAM {behavior.peaks[0]} MiB · VRAM{" "}
              {behavior.peaks[1]} MiB.
            </p>
          </>
        )}
        <h3>Local retrieval evaluation</h3>
        {report ? (
          <>
            <small>
              {date(report.created)} · {report.queries} synthetic queries
            </small>
            <p>
              Recall@1 {report.recall1.toFixed(2)} · Precision@1{" "}
              {report.precision1.toFixed(2)} · MRR@5 {report.mrr5.toFixed(2)}
            </p>
            <p>
              Median search time · {report.uncached_ms.toFixed(1)} ms without
              cache · {report.cached_ms.toFixed(1)} ms repeated
            </p>
          </>
        ) : (
          <p>
            Run python -m scripts.evaluate in the project environment for a
            local report.
          </p>
        )}
      </section>
      <section className="card">
        <h3>Generation latency · seconds</h3>
        <p>
          {calls.length} recent calls ·{" "}
          {total
            ? Math.round((hits / total) * 100) + "% embedding cache hits"
            : "No embedding lookups"}
        </p>
        {!!calls.length && (
          <Suspense fallback="Loading chart…">
            <Chart calls={calls} />
          </Suspense>
        )}
      </section>
      {rows.more}
      {calls.map((x, i) => (
        <article key={i} className="card">
          <strong>
            {x.time} · {x.model}
          </strong>
          <p>
            {x.input} in{" "}
            {x.estimated_input ? "(" + x.estimated_input + " estimated)" : ""} /{" "}
            {x.output} out · {x.first.toFixed(2)}s first token ·{" "}
            {x.seconds.toFixed(2)}s total · {x.load.toFixed(2)}s load ·{" "}
            {x.preflight !== undefined && x.preflight >= 1
              ? x.preflight.toFixed(1) + "s preflight incl. cooling · "
              : ""}
            {x.tps.toFixed(1)} tok/s · {x.chunks} sources in{" "}
            {(x.retrieval * 1000).toFixed(0)} ms
          </p>
        </article>
      ))}
    </>
  );
}
const keys = [
  "Background",
  "Expertise",
  "Style",
  "Response length",
  "Vocabulary",
  "Values",
  "Goals",
  "Risk tolerance",
  "Decisions",
  "Habits",
  "Instructions",
  "Prohibited behaviors",
];
export function Studio({
  org,
  select,
  act,
  go,
  t,
  path,
}: Pick<Props, "org" | "select" | "act" | "go"> & { t?: Twin; path?: string }) {
  const [fresh, set] = useState(!t),
    [version, choose] = useState<Twin>();
  const versions = read<{ data: Twin; created: number; id: string }[]>(
    t ? "clones/" + t.id + "/versions/" + t.id : "",
  );
  const current = fresh ? undefined : version || t;
  return (
    <>
      <div className="row">
        <h2 className="flex-1">
          {fresh
            ? "Create your digital twin"
            : path === "personality-lab"
              ? "Personality lab"
              : "Clone studio"}
        </h2>
        {t && (
          <button
            onClick={() => {
              set(!fresh);
              choose(undefined);
            }}
          >
            <Plus size={16} />
            {fresh ? "Edit current" : "New clone"}
          </button>
        )}
      </div>
      <p>
        Explicit profile · These instructions shape every role. Keep them
        concise.
      </p>
      <form
        className="card"
        key={JSON.stringify(current)}
        onSubmit={(e) => {
          e.preventDefault();
          const { name, ...fields } = Object.fromEntries(
            new FormData(e.currentTarget),
          );
          const profile = Object.fromEntries(
            Object.entries(fields).filter(([, v]) => v),
          );
          void act(
            async () => {
              const x = await request(
                fresh ? "organizations/" + org + "/clones" : "clones/" + t!.id,
                fresh ? "POST" : "PUT",
                {
                  name,
                  profile,
                  config: t && !fresh ? t.config : undefined,
                  consent: fresh || undefined,
                },
              );
              select(x.id);
              go("/overview");
            },
            fresh ? "Twin created" : "Profile saved",
          );
        }}
      >
        <label>
          Twin name
          <input
            required
            maxLength={80}
            name="name"
            placeholder="Name your twin"
            defaultValue={current?.name}
          />
        </label>
        <div className="cols">
          {keys.map((k) => (
            <label key={k}>
              {k}
              <input
                name={k}
                maxLength={300}
                defaultValue={current?.profile[k]}
              />
            </label>
          ))}
        </div>
        {fresh && (
          <label>
            <input required type="checkbox" /> This is my identity or I have
            explicit permission to simulate this person.
          </label>
        )}
        <button className="primary">
          {fresh ? "Create twin" : version ? "Restore profile" : "Save profile"}
        </button>
      </form>
      {!fresh && (
        <section className="card">
          <h3>Version history</h3>
          {Object.entries(versions.data?.[0]?.data.provenance || {}).map(
            ([key, v]) => (
              <p key={key}>
                <strong>{key}</strong> · {v.source} · {v.classification} ·
                confidence {v.confidence} · added {date(v.created)} · updated{" "}
                {date(v.updated)}
                {v.evidence && " · memory " + v.evidence.slice(0, 8)}
              </p>
            ),
          )}
          {versions.data?.map((v, i) => (
            <details key={v.id}>
              <summary>
                {date(v.created)} · {v.data.name} {i === 0 ? "(current)" : ""}
              </summary>
              {keys
                .filter((k) => v.data.profile[k] !== t?.profile[k])
                .map((k) => (
                  <p key={k}>
                    {k} · {v.data.profile[k] || "Empty"} →{" "}
                    {t?.profile[k] || "Empty"}
                  </p>
                ))}
              <button
                onClick={() => {
                  choose(v.data);
                  window.scrollTo(0, 0);
                }}
              >
                Load version
              </button>
            </details>
          ))}
        </section>
      )}
    </>
  );
}
function Roles(p: Props) {
  const [id, choose] = useState(p.roles[0].id),
    r = p.roles.find((x) => x.id === id);
  return (
    <>
      <h2>Role policies</h2>
      <p>
        Changing roles starts a separate chat context. These switches govern
        model access within the role.
      </p>
      <div className="row">
        {p.roles.map((x) => (
          <button
            key={x.id}
            className={id === x.id ? "on" : ""}
            onClick={() => choose(x.id)}
          >
            {x.name}
          </button>
        ))}
        <button onClick={() => choose("")}>+ New role</button>
      </div>
      <form
        className="card"
        key={id}
        onSubmit={(e) => {
          e.preventDefault();
          const { name, ...config } = Object.fromEntries(
            new FormData(e.currentTarget),
          );
          void p.act(async () => {
            const x = await request(
              p.base + "roles" + (r ? "/" + id : ""),
              r ? "PUT" : "POST",
              {
                name,
                config: {
                  ...config,
                  knowledge: !!config.knowledge,
                  memory: !!config.memory,
                  decisions: !!config.decisions,
                },
              },
            );
            choose(x.id);
          });
        }}
      >
        <label>
          Role name
          <input name="name" defaultValue={r?.name} required />
        </label>
        <div className="cols">
          {Object.entries(r?.config || p.roles[0].config).map(([k, v]) => (
            <label key={k}>
              {typeof v === "boolean" ? (
                <>
                  <input type="checkbox" name={k} defaultChecked={!!r && v} />{" "}
                  Allow {k}
                </>
              ) : (
                <>
                  {k}
                  <input maxLength={300} name={k} defaultValue={r ? v : ""} />
                </>
              )}
            </label>
          ))}
        </div>
        <button className="primary">Save role</button>
      </form>
      {r && <button onClick={() => del(p, "roles/" + id)}>Delete role</button>}
    </>
  );
}
export function EraseAccount({ act }: Pick<Props, "act">) {
  return (
    <details className="card">
      <summary className="danger">Erase my account</summary>
      <p>
        This permanently deletes your local login, sessions, owned workspaces
        and their clones, plus your contributions linked to your user ID. Save
        any exports you need first. Remove other members before deleting shared
        workspaces.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const data = Object.fromEntries(new FormData(e.currentTarget));
          if (
            confirm(
              "Permanently erase the account and owned data? This cannot be undone.",
            )
          )
            void act(async () => {
              await request("auth/erase", "POST", data);
              location.replace("/");
            });
        }}
      >
        <label>
          Confirm username
          <input name="confirmation" autoComplete="username" required />
        </label>
        <label>
          Current password
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            required
          />
        </label>
        <button className="danger">Permanently erase account</button>
      </form>
    </details>
  );
}
function Settings(p: Props) {
  const sessions = read<Row[]>("auth/sessions"),
    members = read<Row[]>("organizations/" + p.org + "/members");
  return (
    <>
      <h2>Settings</h2>
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault();
          const config = Object.fromEntries(new FormData(e.currentTarget));
          void p.act(() =>
            request(p.base.slice(0, -1), "PUT", { ...p.t, config }),
          );
        }}
      >
        <h3>Local generation & retrieval</h3>
        <div className="cols">
          {Object.entries(p.t.config).map(([k, v]) => (
            <label key={k}>
              {k}
              {k === "model" ? (
                <select name={k} defaultValue={v}>
                  {[
                    ...new Set([p.t.config.model, ...(p.sys?.models || [])]),
                  ].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  step="any"
                  required
                  name={k}
                  defaultValue={v}
                />
              )}
            </label>
          ))}
        </div>
        <button className="primary">Save settings</button>
      </form>
      <section className="card">
        <h3>Workspace access</h3>
        <p>
          Members can read shared profiles, memories, decisions and documents.
          Conversations remain private.
        </p>
        {members.data?.map((m) => (
          <div className="row" key={m.id}>
            {m.name} · {m.access}
            {m.access !== "owner" && (
              <button
                onClick={() =>
                  p.act(() =>
                    request(
                      "organizations/" + p.org + "/members/" + m.id,
                      "DELETE",
                    ),
                  )
                }
              >
                Revoke
              </button>
            )}
          </div>
        ))}
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            const b = Object.fromEntries(new FormData(e.currentTarget));
            void p.act(() =>
              request("organizations/" + p.org + "/members", "PUT", b),
            );
          }}
        >
          <input name="name" placeholder="Registered username" required />
          <select name="access">
            <option>viewer</option>
            <option>editor</option>
          </select>
          <button>Grant access</button>
        </form>
        <button
          onClick={() => {
            const name = prompt("Workspace name");
            if (name)
              void p.act(() => request("organizations", "POST", { name }));
          }}
        >
          New workspace
        </button>
      </section>
      <section className="card">
        <h3>Sessions</h3>
        {sessions.data?.map((s) => (
          <div className="row" key={s.id}>
            {date(s.created)}
            {s.current ? (
              " · This device"
            ) : (
              <button
                onClick={() =>
                  p.act(() => request("auth/sessions/" + s.id, "DELETE"))
                }
              >
                Revoke
              </button>
            )}
          </div>
        ))}
      </section>
      <div className="row">
        <a download="clone.json" href={prefix + p.base + "export"}>
          Export clone data
        </a>
        <button
          className="danger"
          onClick={() => {
            if (
              confirm(
                "Permanently delete this clone and all associated records?",
              )
            )
              void p.act(async () => {
                await request(p.base.slice(0, -1), "DELETE");
                p.go("/overview");
              });
          }}
        >
          Delete clone
        </button>
      </div>
      <EraseAccount act={p.act} />
    </>
  );
}
