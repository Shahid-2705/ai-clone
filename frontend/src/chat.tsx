import { usePages } from "./paging";
import { useState, useRef, useEffect } from "react";
import {
  Send,
  Square,
  Copy,
  RotateCcw,
  ThumbsUp,
  ThumbsDown,
  Plus,
  Trash2,
} from "lucide-react";
import {
  read,
  request,
  refresh,
  prefix,
  type Props,
  type Source,
  type Stats,
} from "./api";
export function Sources({ items }: { items: Source[] }) {
  return (
    <div className="row">
      {items.map((x, i) => (
        <span key={i} className="pill">
          [{i + 1}] {x.name}
          {x.page ? " · v" + x.version + " p." + x.page : ""}
        </span>
      ))}
    </div>
  );
}
export function Chat(p: Props) {
  const { t, base, roles, notify } = p;
  const [tid, choose] = useState(""),
    [rid, role] = useState(
      roles.find((x) => x.name === "Personal")?.id || roles[0].id,
    ),
    [text, write] = useState(""),
    [live, show] = useState(""),
    [pending, busy] = useState(""),
    [json, structured] = useState(false);
  const stop = useRef<AbortController | null>(null),
    end = useRef<HTMLDivElement>(null);
  const threads = usePages(base + "list/conversations"),
    messages = usePages(
      tid ? base + "conversations/" + tid + "/messages" : "",
      true,
    ),
    stats = read<{ data: Stats }[]>(base + "list/usage?limit=1").data?.[0]
      ?.data;
  useEffect(() => () => stop.current?.abort(), []);
  useEffect(
    () => void end.current?.scrollIntoView({ block: "nearest" }),
    [live, tid, pending, messages.data?.at(-1)?.id],
  );
  async function send(s: string) {
    if (!s.trim() || pending) return;
    const ctrl = new AbortController();
    stop.current = ctrl;
    busy(s);
    write("");
    show("");
    try {
      const id =
        tid ||
        (
          await request(
            base + "conversations",
            "POST",
            { title: s.slice(0, 80), role: rid },
            ctrl.signal,
          )
        ).id;
      choose(id);
      const res = await fetch(
        prefix + base + "conversations/" + id + "/stream",
        {
          method: "POST",
          signal: ctrl.signal,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: s, structured: json }),
        },
      );
      if (!res.ok) throw Error((await res.json()).detail);
      const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
      let rest = "",
        done = false;
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        rest += chunk.value;
        const events = rest.split("\n\n");
        rest = events.pop() || "";
        for (const line of events) {
          if (!line.startsWith("data: ")) continue;
          const ev = JSON.parse(line.slice(6));
          if (ev.error) throw Error(ev.error);
          if (ev.status) notify(ev.status);
          if (ev.token) show((x) => x + ev.token);
          if (ev.done) done = true;
          if (ev.stats?.invalid_citations?.length)
            notify(
              "An excerpt number could not be verified. Check the sources.",
            );
        }
      }
      if (!done) throw Error("Incomplete reply");
    } catch (e) {
      notify(ctrl.signal.aborted ? "Generation stopped" : String(e));
      write(s);
    } finally {
      await refresh();
      busy("");
      show("");
    }
  }
  function feedback(message: string, rating: string) {
    const correction =
      rating === "negative"
        ? prompt("Suggest a correction for review (optional)") || ""
        : "";
    void p.act(
      () => request(base + "feedback", "POST", { message, rating, correction }),
      correction ? "Review proposal in Learning center" : "Feedback saved",
    );
  }
  return (
    <div className="chat">
      <section className="threads card">
        <button
          disabled={!!pending}
          className="primary"
          onClick={() => choose("")}
        >
          <Plus size={16} />
          New chat
        </button>
        <small>HISTORY</small>
        {threads.data?.map((x) => (
          <div className="row" key={x.id}>
            <button
              className={"flex-1 truncate " + (tid === x.id ? "on" : "")}
              disabled={!!pending}
              onClick={() => {
                choose(x.id);
                role(x.role);
              }}
            >
              {x.title}
            </button>
            <button
              disabled={!!pending}
              aria-label="Delete thread"
              onClick={() => {
                if (confirm("Delete conversation?"))
                  void p.act(async () => {
                    await request(base + "conversations/" + x.id, "DELETE");
                    if (tid === x.id) choose("");
                  });
              }}
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}
        {threads.more}
      </section>
      <section className="card dialogue">
        <div className="row">
          <select
            aria-label="Chat role"
            disabled={!!pending}
            value={rid}
            onChange={(e) => {
              role(e.target.value);
              choose("");
            }}
          >
            {roles.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
          <span className="pill">AI simulation</span>
          <span className="flex-1" />
          <button onClick={() => p.go("/learning-center")}>
            Review memory
          </button>
        </div>
        <div className="feed">
          {messages.more}
          {!tid && !pending && (
            <div className="empty">
              <span className="avatar">{t.name[0]}</span>
              <h2>Ask {t.name}</h2>
              <p>Explore your knowledge or work through a decision.</p>
              {[
                "What do you know about my goals?",
                "Help me compare two options",
              ].map((s) => (
                <button key={s} onClick={() => write(s)}>
                  {s}
                </button>
              ))}
            </div>
          )}
          {messages.data?.map((m, i, all) => (
            <article key={m.id} className={m.speaker}>
              <small>
                {m.speaker === "user" ? "YOU" : t.name + " · AI SIMULATION"}
              </small>
              <div className="whitespace-pre-wrap">{m.text}</div>
              {m.speaker === "assistant" && (
                <>
                  <Sources items={m.sources} />
                  <div className="tools">
                    <button
                      aria-label="Copy"
                      onClick={() =>
                        p.act(
                          () => navigator.clipboard.writeText(m.text),
                          "Copied",
                        )
                      }
                    >
                      <Copy />
                    </button>
                    <button
                      aria-label="Regenerate"
                      disabled={!!pending || !i}
                      onClick={() => send(all[i - 1].text)}
                    >
                      <RotateCcw />
                    </button>
                    <button
                      aria-label="Helpful"
                      onClick={() => feedback(m.id, "positive")}
                    >
                      <ThumbsUp />
                    </button>
                    <button
                      aria-label="Correct answer"
                      onClick={() => feedback(m.id, "negative")}
                    >
                      <ThumbsDown />
                    </button>
                  </div>
                </>
              )}
            </article>
          ))}
          {pending && (
            <>
              <article className="user">{pending}</article>
              <article className="whitespace-pre-wrap">
                {live || "Thinking locally…"}
              </article>
            </>
          )}
          <div ref={end} />
        </div>
        <div className="compose">
          <textarea
            aria-label="Message"
            maxLength={4000}
            placeholder={"Message " + t.name + "…"}
            value={text}
            onChange={(e) => write(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing
              ) {
                e.preventDefault();
                void send(text);
              }
            }}
          />
          <div className="row">
            <label>
              <input
                type="checkbox"
                checked={json}
                onChange={(e) => structured(e.target.checked)}
              />{" "}
              JSON
            </label>
            <span className="flex-1" />
            {pending ? (
              <button onClick={() => stop.current?.abort()}>
                <Square size={16} />
                Stop
              </button>
            ) : (
              <button
                className="primary"
                aria-label="Send"
                disabled={!text.trim()}
                onClick={() => send(text)}
              >
                <Send size={17} />
              </button>
            )}
          </div>
        </div>
        <p>
          {t.config.model} ·{" "}
          {stats ? stats.input + " input tokens last call" : "No usage yet"} ·{" "}
          {stats?.context || t.config.context} context{" "}
          {stats?.context && stats.context < t.config.context
            ? " · reduced for available RAM"
            : ""}
        </p>
      </section>
    </div>
  );
}
