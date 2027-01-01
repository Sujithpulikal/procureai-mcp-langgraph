import React from "react";
import {
  Check,
  X,
  FileText,
  ChevronRight,
  PackageCheck,
  Activity,
} from "lucide-react";
import { money, when } from "../services/api";
export function Result({ row, role, review, busy, send }) {
  const r = row.result;
  return (
    <article className="result">
      <div className="between">
        <small>
          {row.owner} · {when(row.created)}
        </small>
        <span className={"pill " + row.status}>{row.status}</span>
      </div>
      <h3>{row.question}</h3>
      <p>
        {r.message || "No completed response. Please try the request again."}
      </p>
      {r.best && (
        <div className="numbers">
          <div>
            Required<b>{r.plan.quantity}</b>
          </div>
          <div>
            In stock<b>{r.available}</b>
          </div>
          <div>
            To buy<b>{r.need}</b>
          </div>
          <div>
            Order total<b>{money(r.best.total)}</b>
          </div>
        </div>
      )}
      {r.need > 0 && (
        <small>
          Total budget · {r.plan.budget ? money(r.plan.budget) : "Unspecified"}
        </small>
      )}
      {!!r.offers?.length && (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Supplier / product",
                  "Unit price",
                  "Warranty",
                  "Delivery",
                  "Total",
                  "Eligibility",
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.offers.map((o) => (
                <tr
                  key={o.sku}
                  className={r.best?.sku === o.sku ? "winner" : ""}
                >
                  <td>
                    <strong>{o.supplier}</strong>
                    <small>{o.product}</small>
                  </td>
                  <td>{money(o.price)}</td>
                  <td>{o.warranty} yr</td>
                  <td>{o.days} days</td>
                  <td>{money(o.total)}</td>
                  <td>
                    {o.reason ||
                      (r.best?.sku === o.sku ? "Recommended" : "Eligible")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {r.plan?.intent === "stock" &&
        r.items?.map((i) => (
          <div className="line" key={i.category}>
            {i.category}
            <strong>{i.available} available</strong>
          </div>
        ))}
      {r.suppliers?.map((i) => (
        <div className="line" key={i.supplier}>
          {i.supplier}
          <strong>{i.products} products</strong>
        </div>
      ))}
      {r.docs?.length > 0 && (
        <details>
          <summary>
            <FileText />
            Policy sources · {r.docs.length}
          </summary>
          {r.docs.map((d) => (
            <section key={d.source}>
              <strong>{d.title}</strong>
              <p>{d.body}</p>
              <small>
                {d.source} · {r.engine}
              </small>
            </section>
          ))}
        </details>
      )}
      {r.related?.length > 0 && (
        <details>
          <summary>
            <PackageCheck />
            Related orders
          </summary>
          {r.related.map((n, i) => (
            <p key={i}>{n}</p>
          ))}
        </details>
      )}
      {r.trace?.length > 0 && (
        <details>
          <summary>
            <Activity /> {r.trace.length} tool calls · {r.ms} ms · {r.tokens}{" "}
            tokens
          </summary>
          {r.trace.map((t) => (
            <div key={t.tool} className="line">
              <code>{t.tool}</code>
              {t.ms} ms
            </div>
          ))}
        </details>
      )}
      {r.draft && (
        <section className="draft">
          <strong>Supplier email draft</strong>
          <p>{r.draft}</p>
        </section>
      )}
      {row.status === "pending" &&
        (role === "manager" ? (
          <div className="actions">
            <button
              disabled={busy}
              onClick={() => review(row.id, true)}
              className="primary"
            >
              <Check />
              Approve order & draft
            </button>
            <button disabled={busy} onClick={() => review(row.id, false)}>
              <X />
              Reject
            </button>
          </div>
        ) : (
          <small>Sign in as a manager to review this request.</small>
        ))}
      {row.status === "interrupted" && role === "manager" && (
        <button onClick={() => review(row.id, "retry")} disabled={busy}>
          Retry approved request
        </button>
      )}
      {send && (
        <div className="actions">
          {r.suggestions?.map((s) => (
            <button disabled={busy} key={s} onClick={() => send(s)}>
              {s}
              <ChevronRight />
            </button>
          ))}
        </div>
      )}
    </article>
  );
}
