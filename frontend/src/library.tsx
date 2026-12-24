import { usePages } from "./paging";
import { useState } from "react";
import {
  read,
  request,
  del,
  date,
  type Row,
  type Props,
  type Source,
} from "./api";
export function Library(p: Props & { kind: string }) {
  const docs = p.kind === "documents",
    learning = p.kind === "feedback",
    key = docs ? "documents" : "memories";
  const [selected, check] = useState<string[]>([]);
  const [stage, step] = useState("");
  const [filter, kind] = useState(""),
    [target, history] = useState(""),
    [hits, result] = useState<Source[] | null>(null),
    [busy, set] = useState(false),
    [preview, view] = useState<Row>();
  const rows = usePages(p.base + "list/" + key),
    versions = read<{ id: string; created: number; data: Row }[]>(
      target ? p.base + "versions/" + target : "",
    ),
    votes = usePages(learning ? p.base + "list/feedback" : "");
  const items = rows.data?.filter(
    (x) =>
      (!filter || x.kind === filter) &&
      (!hits || hits.some((h) => h.id === x.id)),
  );
  function update(x: Row, status: string) {
    const text = status === "edit" ? prompt("Correct memory", x.text) : x.text;
    if (text)
      void p.act(() =>
        request(p.base + "memories/" + x.id, "PUT", {
          ...x,
          text,
          status: status === "edit" ? x.status : status,
        }),
      );
  }
  function upload(file?: File) {
    if (!file || busy) return;
    const data = new FormData();
    data.append("file", file);
    set(true);
    result(null);
    void p
      .act(async () => {
        step("Uploading");
        const { job } = await request<{ job: string }>(
          p.base + "documents?background=true",
          "POST",
          data,
        );
        for (;;) {
          const status = await request<{ stage: string; error?: string }>(
            p.base + "jobs/" + job,
          );
          if (status.error) throw Error(status.error);
          if (status.stage === "Ready") break;
          step(status.stage);
          await new Promise((resolve) => setTimeout(resolve, 400));
        }
      }, "Indexed")
      .finally(() => set(false));
  }
  const opts = ["semantic", "procedural", "episodic", "working"].map((k) => (
    <option key={k}>{k}</option>
  ));
  return (
    <>
      <h2>
        {docs
          ? "Knowledge base"
          : learning
            ? "Learning center"
            : "Memory explorer"}
      </h2>
      <p>
        {docs
          ? "Local semantic and keyword search across your sources."
          : "Only approved memories inform future replies. Working memories expire after 24 hours."}
      </p>
      {docs ? (
        <label
          className="card drop"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            upload(e.dataTransfer.files[0]);
          }}
        >
          {busy ? stage + "…" : "Drop a document or choose a file"}
          <p>PDF, DOCX, TXT, Markdown, CSV, JSON, JSONL or XLSX · 8 MiB</p>
          <input
            type="file"
            disabled={busy}
            onChange={(e) => {
              upload(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
        </label>
      ) : (
        !learning && (
          <form
            className="card row"
            onSubmit={(e) => {
              e.preventDefault();
              const f = e.currentTarget;
              void p.act(async () => {
                await request(
                  p.base + "memories",
                  "POST",
                  Object.fromEntries(new FormData(f)),
                );
                f.reset();
                result(null);
              });
            }}
          >
            <input
              className="flex-1"
              required
              name="text"
              placeholder="What should your twin remember?"
            />
            <select name="kind">{opts}</select>
            <label>
              Importance
              <input
                type="range"
                name="importance"
                min="0"
                max="1"
                step=".1"
                defaultValue=".6"
              />
            </label>
            <button className="primary">Save memory</button>
          </form>
        )
      )}
      {!learning && (
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            const query = new FormData(e.currentTarget).get("q");
            void p.act(
              async () =>
                result(
                  await request<Source[]>(p.base + "search/" + key, "POST", {
                    query,
                  }),
                ),
              "Search complete",
            );
          }}
        >
          <input
            className="flex-1"
            required
            name="q"
            placeholder="Search…"
            onChange={() => result(null)}
          />
          <button>Search</button>
          {docs ? (
            <button
              type="button"
              onClick={() => {
                const s = prompt("Enter a note");
                if (s) upload(new File([s], "note-" + Date.now() + ".txt"));
              }}
            >
              Add note
            </button>
          ) : (
            <select
              aria-label="Category"
              onChange={(e) => kind(e.target.value)}
            >
              <option value="">All categories</option>
              {opts}
            </select>
          )}
        </form>
      )}
      {hits?.map((h, i) => (
        <article className="card" key={i}>
          <small>
            {h.name} {h.page ? " · p." + h.page : ""}
          </small>
          {h.text}
        </article>
      ))}
      {preview && (
        <section className="card">
          <button onClick={() => view(undefined)}>Close preview</button>
          <pre>{preview.pages.join("\n")}</pre>
        </section>
      )}
      {!learning && !docs && (
        <button
          disabled={selected.length < 2}
          onClick={() => {
            const text = prompt(
              "Review and edit this combined memory. The originals will move to Rejected.",
              rows.data
                ?.filter((x) => selected.includes(x.id))
                .map((x) => x.text)
                .join(" "),
            );
            if (
              text &&
              confirm(
                "Approve this merged memory and retire the selected records?",
              )
            )
              void p.act(async () => {
                await request(p.base + "consolidate", "POST", {
                  ids: selected,
                  text,
                  confirm: true,
                });
                check([]);
              }, "Memories consolidated");
          }}
        >
          Merge selected ({selected.length})
        </button>
      )}
      {items?.map((x) =>
        docs ? (
          <div key={x.id} className="card row">
            <strong className="flex-1">
              {x.name} · v{x.version}
            </strong>
            {String(x.pages)} pages
            <button
              onClick={() =>
                p.act(
                  async () => view(await request(p.base + "documents/" + x.id)),
                  "Preview loaded",
                )
              }
            >
              Preview
            </button>
            <button
              onClick={() =>
                p.act(
                  () =>
                    request(p.base + "documents/" + x.id + "/index", "POST"),
                  "Reindexed",
                )
              }
            >
              Reindex
            </button>
            <button
              onClick={() => {
                result(null);
                view(undefined);
                del(p, "documents/" + x.id);
              }}
            >
              Delete
            </button>
          </div>
        ) : (
          <article key={x.id} className="card">
            <small>
              {x.status} · {x.kind} · {x.source} · {date(x.created)}
            </small>
            <h3>{x.text}</h3>
            {!learning && x.kind !== "working" && x.status === "approved" && (
              <label>
                <input
                  type="checkbox"
                  checked={selected.includes(x.id)}
                  onChange={(e) =>
                    check(
                      e.target.checked
                        ? [...selected, x.id]
                        : selected.filter((id) => id !== x.id),
                    )
                  }
                />
                Select for merge
              </label>
            )}
            <p>
              Importance {x.importance} · Confidence {x.confidence}
              {x.kind === "working" && Date.now() / 1000 > x.created + 86400
                ? " · Expired"
                : ""}
            </p>
            <div className="row">
              {x.status !== "approved" && (
                <button
                  className="primary"
                  onClick={() => update(x, "approved")}
                >
                  Approve
                </button>
              )}
              {x.status !== "rejected" && (
                <button onClick={() => update(x, "rejected")}>Reject</button>
              )}
              <button onClick={() => update(x, "edit")}>Edit</button>
              {learning && x.status === "approved" && (
                <button
                  onClick={() => {
                    const value = prompt(
                      "Review the new communication style. Saving replaces this profile field across roles.",
                      x.text,
                    );
                    if (value)
                      void p.act(
                        () =>
                          request(
                            p.base + "memories/" + x.id + "/style",
                            "POST",
                            { value },
                          ),
                        "Profile version saved",
                      );
                  }}
                >
                  Apply as style
                </button>
              )}
              <button onClick={() => history(target === x.id ? "" : x.id)}>
                Versions
              </button>
              <button onClick={() => del(p, "memories/" + x.id)}>Delete</button>
            </div>
            {target === x.id &&
              versions.data?.map((v, i) => (
                <div key={v.id} className="row">
                  {date(v.created)} · {v.data.status} · {v.data.text}
                  {i > 0 && (
                    <button
                      onClick={() =>
                        p.act(
                          () =>
                            request(p.base + "memories/" + x.id, "PUT", v.data),
                          "Version restored",
                        )
                      }
                    >
                      Restore
                    </button>
                  )}
                </div>
              ))}
          </article>
        ),
      )}
      {rows.more}
      {!items?.length && !hits?.length && (
        <p>
          {rows.isLoading
            ? "Loading…"
            : rows.error
              ? "Unable to load records."
              : "No matching records."}
        </p>
      )}
      {learning && (
        <>
          <h3>Feedback history</h3>
          {votes.more}
          {votes.data?.map((x) => (
            <div className="card" key={x.id}>
              {x.rating} · {x.correction || "No correction"} · {date(x.created)}
            </div>
          ))}
        </>
      )}
    </>
  );
}
