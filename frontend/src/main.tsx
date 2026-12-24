import { createRoot } from "react-dom/client";
import { useState, useEffect } from "react";
import {
  BrowserRouter,
  NavLink,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  Fingerprint,
  ArrowUpRight,
  ArrowRight,
  LockKeyhole,
  Layers,
  MessagesSquare,
  LayoutDashboard,
  SlidersHorizontal,
  BookOpen,
  Brain,
  ScanFace,
  Scale,
  BriefcaseBusiness,
  GraduationCap,
  ChartNoAxesCombined,
  Settings,
  LogOut,
  Sun,
  Moon,
  Menu,
  X,
} from "lucide-react";
import {
  qc,
  read,
  request,
  refresh,
  type Row,
  type Twin,
  type System,
} from "./api";
import { Orb } from "./Orb";
import { Page, Studio, EraseAccount } from "./pages";
import "@fontsource-variable/manrope";
import "./style.css";
const nav = [
  ["Overview", LayoutDashboard],
  ["Clone studio", SlidersHorizontal],
  ["AI chat", MessagesSquare],
  ["Knowledge base", BookOpen],
  ["Memory explorer", Brain],
  ["Personality lab", ScanFace],
  ["Decision simulator", Scale],
  ["Roles", BriefcaseBusiness],
  ["Learning center", GraduationCap],
  ["Analytics", ChartNoAxesCombined],
  ["Settings", Settings],
] as const;
const brand = (
  <div className="brand">
    <Fingerprint size={31} /> Forma
  </div>
);
function Welcome({ offline }: { offline: boolean }) {
  const [mode, set] = useState(""),
    [err, error] = useState(""),
    [busy, wait] = useState(false);
  return (
    <main className="welcome">
      <header>
        {brand}
        <span className="pill">
          <LockKeyhole size={14} />
          Local workspace
        </span>
        <button onClick={() => set("login")}>
          Sign in <ArrowUpRight size={16} />
        </button>
      </header>
      <div className="hero">
        <section>
          <small>
            <i /> PERSONAL AI STUDIO
          </small>
          {mode ? (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                wait(true);
                error("");
                try {
                  await request(
                    "auth/" + mode,
                    "POST",
                    Object.fromEntries(new FormData(e.currentTarget)),
                  );
                  await refresh();
                } catch (e) {
                  error(String(e));
                } finally {
                  wait(false);
                }
              }}
            >
              <h2>
                {mode === "login" ? "Welcome back" : "Create your account"}
              </h2>
              <p>Credentials and data stay on this computer.</p>
              <label>
                Username
                <input
                  name="name"
                  required
                  minLength={3}
                  autoComplete="username"
                />
              </label>
              <label>
                Password
                <input
                  type="password"
                  name="password"
                  autoComplete={
                    mode === "login" ? "current-password" : "new-password"
                  }
                  minLength={10}
                  required
                  placeholder="At least 10 characters"
                />
              </label>
              {err && <p role="alert">{err}</p>}
              <div className="row">
                <button className="primary" disabled={busy}>
                  {busy
                    ? "Connecting…"
                    : mode === "login"
                      ? "Sign in"
                      : "Create account"}{" "}
                  <ArrowRight size={17} />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    set(mode === "login" ? "register" : "login");
                    error("");
                  }}
                >
                  {mode === "login" ? "Register" : "Sign in"}
                </button>
                <button type="button" aria-label="Back" onClick={() => set("")}>
                  <X size={16} />
                </button>
              </div>
            </form>
          ) : (
            <>
              <h1>
                Your digital twin.
                <br />
                <em>On your terms.</em>
              </h1>
              <p>
                Build a private AI that learns how you think, draws on your
                knowledge, and helps you weigh decisions.
              </p>
              <div className="row">
                <button className="primary" onClick={() => set("register")}>
                  Create your twin <ArrowRight size={19} />
                </button>
                <button onClick={() => set("login")}>Sign in</button>
              </div>
            </>
          )}
          {offline && (
            <p role="alert">
              API unavailable. Start the local services and reload.
            </p>
          )}
        </section>
        <Orb />
      </div>
      <footer>
        {[
          [
            Layers,
            "Grounded in your files",
            "Trace answers back to your own sources.",
          ],
          [
            Brain,
            "Memory you control",
            "Review, correct or delete what it learns.",
          ],
          [
            LockKeyhole,
            "Private by design",
            "Run models and store data locally.",
          ],
        ].map(([I, t, d]) => (
          <article key={String(t)}>
            <I size={22} />
            <div>
              <strong>{String(t)}</strong>
              <p>{String(d)}</p>
            </div>
          </article>
        ))}
      </footer>
    </main>
  );
}
function Workspace({ user }: { user: Row }) {
  const [oid, setOrg] = useState(""),
    [cid, select] = useState(""),
    [open, toggle] = useState(false),
    [msg, notify] = useState(""),
    [dark, theme] = useState(localStorage.theme !== "light");
  useEffect(() => {
    if (!open) return;
    const button = document.querySelector<HTMLButtonElement>(
      '[aria-label="Menu"]',
    );
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") toggle(false);
    };
    document.addEventListener("keydown", onKey);
    document.querySelector<HTMLButtonElement>("aside button.mobile")?.focus();
    return () => {
      document.removeEventListener("keydown", onKey);
      requestAnimationFrame(() => button?.focus());
    };
  }, [open]);
  const go = useNavigate(),
    path = useLocation().pathname.slice(1) || "overview";
  const orgs = read<Row[]>("organizations"),
    org = orgs.data?.find((x) => x.id === oid)?.id || orgs.data?.[0]?.id || "";
  const clones = read<Twin[]>(org ? "organizations/" + org + "/clones" : ""),
    t = clones.data?.find((x) => x.id === cid) || clones.data?.[0];
  const base = t ? "clones/" + t.id + "/" : "",
    roles = read<Row[]>(base ? base + "list/roles" : ""),
    sys = read<System>("system", 12000);
  useEffect(() => {
    if (!msg) return;
    const timer = setTimeout(() => notify(""), 5200);
    return () => clearTimeout(timer);
  }, [msg]);
  async function act(f: () => Promise<unknown>, message = "Saved") {
    try {
      await f();
      await refresh();
      notify(message);
    } catch (e) {
      notify(String(e));
    }
  }
  const slug = (x: string) => x.toLowerCase().replaceAll(" ", "-");
  const title = nav.find(([n]) => slug(n) === path)?.[0] || "Overview";
  return (
    <div className={"shell " + (dark ? "dark" : "")}>
      <aside id="navigation" className={open ? "show" : ""}>
        <button
          className="mobile"
          aria-label="Close menu"
          onClick={() => toggle(false)}
        >
          <X />
        </button>
        {brand}
        <select
          aria-label="Workspace"
          value={org}
          onChange={(e) => {
            setOrg(e.target.value);
            select("");
          }}
        >
          {orgs.data?.map((x) => (
            <option key={x.id} value={x.id}>
              {x.name}
            </option>
          ))}
        </select>
        <nav>
          {nav.map(([n, I]) => (
            <NavLink
              onClick={() => toggle(false)}
              key={n}
              to={"/" + slug(n)}
              className={title === n ? "active" : ""}
            >
              <I size={18} />
              {n}
            </NavLink>
          ))}
        </nav>
        <div className="row">
          <span className="avatar">{user.name[0].toUpperCase()}</span>
          <strong className="flex-1 truncate">{user.name}</strong>
          <button
            aria-label="Log out"
            onClick={() =>
              act(async () => {
                await request("auth/logout", "POST");
                qc.clear();
                location.assign("/");
              })
            }
          >
            <LogOut size={16} />
          </button>
        </div>
      </aside>
      {open && <div className="shade" onClick={() => toggle(false)} />}
      <div className="content" inert={open}>
        <header>
          <button
            className="mobile"
            onClick={() => toggle(true)}
            aria-expanded={open}
            aria-controls="navigation"
            aria-label="Menu"
          >
            <Menu />
          </button>
          <strong>{title}</strong>
          <span className="flex-1" />
          <span className="pill">
            {sys.data?.models.length ? (
              <>
                <i />
                Ollama online
              </>
            ) : (
              "Checking Ollama"
            )}
          </span>
          {t && (
            <select
              aria-label="Active clone"
              value={t.id}
              onChange={(e) => select(e.target.value)}
            >
              {clones.data?.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.name}
                </option>
              ))}
            </select>
          )}
          <button
            aria-label="Toggle theme"
            onClick={() => {
              localStorage.theme = dark ? "light" : "dark";
              theme(!dark);
            }}
          >
            {dark ? <Sun size={17} /> : <Moon size={17} />}
          </button>
        </header>
        <motion.main
          key={path + base}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
        >
          {orgs.error || clones.error || roles.error ? (
            <p>Could not load workspace. Refresh or sign in again.</p>
          ) : !clones.data ? (
            <p>Loading workspace…</p>
          ) : !t ? (
            <>
              <Studio org={org} select={select} act={act} go={go} />
              {path === "settings" && <EraseAccount act={act} />}
            </>
          ) : roles.data ? (
            <Page
              path={path}
              count={clones.data.length}
              {...{
                base,
                t,
                org,
                roles: roles.data,
                sys: sys.data,
                select,
                go,
                act,
                notify,
              }}
            />
          ) : (
            <p>Loading…</p>
          )}
        </motion.main>
      </div>
      {msg && (
        <button className="toast" role="status" onClick={() => notify("")}>
          {msg}
          <X size={15} />
        </button>
      )}
    </div>
  );
}
function App() {
  const me = read<Row>("auth/me");
  return me.isPending ? (
    <main className="welcome">Opening Forma…</main>
  ) : me.data ? (
    <Workspace user={me.data} />
  ) : (
    <Welcome offline={!me.error?.message.includes("Sign in")} />
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={qc}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
