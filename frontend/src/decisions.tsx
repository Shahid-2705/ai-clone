import { usePages } from "./paging";
import { useState } from "react";
import {
  request,
  prefix,
  date,
  del,
  type Props,
  type Row,
  type Source,
} from "./api";
import { Sources } from "./chat";
type Option = {
  name: string;
  risks: string;
  risk: number;
  hours: number;
  cost: number;
  benefit: number;
  scores: number[];
};
type Matrix = {
  title: string;
  role: string;
  max_cost?: number;
  max_hours?: number;
  max_risk?: number;
  constraints: string;
  criteria: string[];
  weights: number[];
  options: Option[];
};
type Result = Matrix & {
  sources: Source[];
  results: {
    name: string;
    score: number;
    net: number;
    violations?: string[];
    risk?: number;
    sensitivity?: number[];
  }[];
};
function option(n: number) {
  return {
    name: "",
    risks: "",
    risk: 5,
    hours: 0,
    cost: 0,
    benefit: 0,
    scores: Array(n).fill(5) as number[],
  };
}
export function Decisions(p: Props) {
  const [drafting, wait] = useState(false);
  const [uncertainty, warn] = useState("");
  async function suggest() {
    wait(true);
    try {
      const base = p.base + "conversations";
      const thread = await request(base, "POST", {
        title: m.title.slice(0, 80),
        role: m.role,
      });
      const response = await fetch(
        prefix + base + "/" + thread.id + "/stream",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text:
              m.title +
              "\nConstraints: " +
              m.constraints +
              JSON.stringify({
                budget: m.max_cost,
                hours: m.max_hours,
                risk: m.max_risk,
              }) +
              "\nCriteria: " +
              m.criteria.join(", "),
            alternatives: true,
          }),
        },
      );
      if (!response.ok) throw Error((await response.json()).detail);
      let text = "",
        done = false;
      for (const line of (await response.text()).split("\n")) {
        if (!line.startsWith("data: ")) continue;
        const part = JSON.parse(line.slice(6));
        if (part.error) throw Error(part.error);
        if (part.token) text += part.token;
        if (part.done) done = true;
      }
      if (!done) throw Error("Draft interrupted");
      const draft = JSON.parse(text) as {
        options: { name: string; risks: string }[];
        uncertainty: string;
      };
      warn(draft.uncertainty);
      set({
        ...m,
        options: draft.options.map((x) => ({
          ...option(m.criteria.length),
          name: x.name,
          risks: x.risks,
        })),
      });
    } finally {
      wait(false);
    }
  }
  const history = usePages<Row & { data: Result }>(p.base + "list/decisions");
  const [m, set] = useState<Matrix>({
    title: "",
    role: p.roles.find((x) => x.config.decisions)?.id || "",
    constraints: "",
    criteria: ["Alignment", "Feasibility", "Safety"],
    weights: [40, 35, 25],
    options: [option(3), option(3)],
  });
  function mutate(fn: (v: Matrix) => void) {
    const v = structuredClone(m);
    fn(v);
    set(v);
  }
  const sum = m.weights.reduce((a, b) => a + b, 0);
  return (
    <>
      <h2>Decision simulator</h2>
      <p>
        Score alternatives from 0 to 10. Higher is better. Adjust weights to
        test sensitivity. Scores are not probabilities.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void p.act(
            () => request(p.base + "decisions", "POST", m),
            "Scenario saved",
          );
        }}
      >
        <section className="card">
          <label>
            Objective
            <input
              required
              value={m.title}
              onChange={(e) => set({ ...m, title: e.target.value })}
            />
          </label>
          <label>
            Role
            <select
              required
              value={m.role}
              onChange={(e) => set({ ...m, role: e.target.value })}
            >
              {p.roles
                .filter((x) => x.config.decisions)
                .map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name}
                  </option>
                ))}
            </select>
          </label>
          <label>
            Constraints and assumptions
            <input
              value={m.constraints}
              onChange={(e) => set({ ...m, constraints: e.target.value })}
            />
          </label>
          <div className="cols">
            {(["max_cost", "max_hours", "max_risk"] as const).map((k) => (
              <label key={k}>
                {
                  {
                    max_cost: "Budget ceiling",
                    max_hours: "Hours available",
                    max_risk: "Maximum risk (0–10)",
                  }[k]
                }
                <input
                  type="number"
                  min="0"
                  step={k === "max_risk" ? 1 : "any"}
                  max={k === "max_risk" ? 10 : undefined}
                  placeholder="No limit"
                  value={m[k] ?? ""}
                  onChange={(e) =>
                    set({
                      ...m,
                      [k]: e.target.value === "" ? undefined : +e.target.value,
                    })
                  }
                />
              </label>
            ))}
          </div>
          <p>
            Limits exclude infeasible choices. Check any additional written
            constraints yourself.
          </p>
          <button
            type="button"
            disabled={!m.title.trim() || drafting || !m.role}
            onClick={() => {
              if (
                m.options.some(
                  (o) =>
                    o.name ||
                    o.risks ||
                    o.benefit ||
                    o.cost ||
                    o.scores.some((s) => s !== 5),
                ) &&
                !confirm(
                  "Replace current alternatives and scores with a new AI draft?",
                )
              )
                return;
              void p.act(suggest, "Draft saved in AI chat");
            }}
          >
            {drafting ? "Drafting locally…" : "Suggest alternatives"}
          </button>
          {uncertainty && (
            <p>
              AI simulation · {uncertainty} Scores start at 5. Set your own
              values and check the evidence in AI chat.
            </p>
          )}
          <h3>Criteria & weights</h3>
          {m.criteria.map((c, i) => (
            <div className="row" key={i}>
              <input
                required
                value={c}
                onChange={(e) =>
                  mutate((v) => (v.criteria[i] = e.target.value))
                }
              />
              <input
                type="range"
                aria-label={c + " weight"}
                min="0"
                max="100"
                value={m.weights[i]}
                onChange={(e) =>
                  mutate((v) => (v.weights[i] = +e.target.value))
                }
              />
              {m.weights[i]}
              <button
                type="button"
                disabled={m.criteria.length === 1}
                onClick={() =>
                  mutate((v) => {
                    v.criteria.splice(i, 1);
                    v.weights.splice(i, 1);
                    v.options.forEach((o) => o.scores.splice(i, 1));
                  })
                }
              >
                Remove
              </button>
            </div>
          ))}
          <button
            type="button"
            disabled={m.criteria.length >= 10}
            onClick={() =>
              mutate((v) => {
                v.criteria.push("");
                v.weights.push(20);
                v.options.forEach((o) => o.scores.push(5));
              })
            }
          >
            + Criterion
          </button>
        </section>
        <div className="cols">
          {m.options.map((o, i) => (
            <section key={i} className="card">
              <small>OPTION {i + 1}</small>
              <label>
                Alternative
                <input
                  required
                  value={o.name}
                  onChange={(e) =>
                    mutate((v) => (v.options[i].name = e.target.value))
                  }
                />
              </label>
              {o.scores.map((s, j) => (
                <label key={j}>
                  {m.criteria[j]} · {s}
                  <input
                    type="range"
                    max="10"
                    value={s}
                    onChange={(e) =>
                      mutate((v) => (v.options[i].scores[j] = +e.target.value))
                    }
                  />
                </label>
              ))}
              <div className="cols">
                {(["cost", "benefit", "hours"] as const).map((k) => (
                  <label key={k}>
                    {k}
                    <input
                      type="number"
                      step="any"
                      value={o[k]}
                      onChange={(e) =>
                        mutate((v) => (v.options[i][k] = +e.target.value))
                      }
                    />
                  </label>
                ))}
              </div>
              <label>
                Risk level · {o.risk ?? 5}/10
                <input
                  type="range"
                  min="0"
                  max="10"
                  value={o.risk ?? 5}
                  onChange={(e) =>
                    mutate((v) => (v.options[i].risk = +e.target.value))
                  }
                />
              </label>
              <label>
                Risks
                <input
                  value={o.risks}
                  onChange={(e) =>
                    mutate((v) => (v.options[i].risks = e.target.value))
                  }
                />
              </label>
              <h3>
                {sum
                  ? (
                      o.scores.reduce((n, s, j) => n + s * m.weights[j], 0) /
                      sum
                    ).toFixed(2)
                  : "—"}{" "}
                / 10
              </h3>
              {m.options.length > 2 && (
                <button
                  type="button"
                  onClick={() => mutate((v) => v.options.splice(i, 1))}
                >
                  Remove
                </button>
              )}
            </section>
          ))}
        </div>
        <div className="row">
          <button
            type="button"
            disabled={m.options.length >= 10}
            onClick={() =>
              mutate((v) => v.options.push(option(v.criteria.length)))
            }
          >
            + Alternative
          </button>
          <button className="primary">Compare & save</button>
        </div>
      </form>
      <h3>Scenario history</h3>
      {history.more}
      {history.data?.map((x) => (
        <article key={x.id} className="card">
          <small>{date(x.created)}</small>
          <h3>{x.title}</h3>
          <p>{x.data.constraints}</p>
          {x.data.results.map((r, i) => (
            <div key={i}>
              {r.name} · {r.score}/10 · net {r.net}
              <progress
                aria-label={r.name + " score"}
                max="10"
                value={r.score}
              />
              {r.risk !== undefined && (
                <div className="risk">
                  Risk {r.risk}/10 ·{" "}
                  {r.violations?.join(", ") || "Within numeric limits"}
                  <progress
                    aria-label={r.name + " risk"}
                    max="10"
                    value={r.risk}
                  />
                </div>
              )}
            </div>
          ))}
          <p>
            {x.data.results[0].violations?.length
              ? "No feasible choice"
              : !x.data.results[1].violations?.length &&
                  x.data.results[0].score === x.data.results[1].score
                ? "Tied scores"
                : x.data.results[0].name + " leads on your inputs"}
            . Check constraints and risks before acting.
          </p>
          {x.data.results[0].sensitivity && (
            <details>
              <summary>Weight sensitivity</summary>
              <p>
                Each column adds 10 weight units to just one criterion. Compare
                recalculated scores for feasible options.
              </p>
              <div className="matrix">
                <table>
                  <thead>
                    <tr>
                      <th>Alternative</th>
                      {x.data.criteria.map((c, i) => (
                        <th key={i}>{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {x.data.results
                      .filter((r) => !r.violations?.length)
                      .map((r) => (
                        <tr key={r.name}>
                          <th>{r.name}</th>
                          {r.sensitivity?.map((score, i) => (
                            <td key={i}>
                              {score}
                              <progress
                                aria-label={r.name + " " + x.data.criteria[i]}
                                value={score}
                                max="10"
                              />
                            </td>
                          ))}
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </details>
          )}
          <Sources items={x.data.sources} />
          <p>{x.outcome}</p>
          <div className="row">
            <button
              onClick={() => {
                set(x.data);
                window.scrollTo(0, 0);
              }}
            >
              Adjust scenario
            </button>
            <button
              onClick={() => {
                const outcome = prompt("Outcome", x.outcome);
                if (outcome !== null)
                  void p.act(() =>
                    request(p.base + "decisions/" + x.id, "PUT", { outcome }),
                  );
              }}
            >
              Record outcome
            </button>
            <button onClick={() => del(p, "decisions/" + x.id)}>Delete</button>
          </div>
        </article>
      ))}
    </>
  );
}
