import React, { useState } from "react";
import { money, when, api } from "../services/api";
import { Result } from "../components/Result";
import { Package, Server, RefreshCw, Inbox } from "lucide-react";
export default function Workspace({
  data,
  page,
  go,
  role,
  busy,
  review,
  refresh,
  fail,
}) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const { history, orders, products, inventory, servers } = data;
  const waiting = history.filter((r) =>
    ["pending", "interrupted"].includes(r.status),
  );
  const empty = (label) => (
    <div className="empty">
      <Inbox size={35} />
      <h3>{label}</h3>
      <button onClick={() => go("Assistant")}>Open assistant</button>
    </div>
  );
  const filtered = products.filter((p) =>
    [p.product, p.supplier, p.category]
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase()),
  );
  return (
    <div className="content workspace">
      <h1>{page}</h1>
      {page === "Overview" && (
        <>
          <div className="tiles">
            {[
              ["Requests", history.length],
              ["Awaiting review", waiting.length],
              ["Recorded orders", orders.length],
              [
                "Total ordered",
                money(orders.reduce((a, o) => a + o.details.total, 0)),
              ],
            ].map(([k, v]) => (
              <div className="tile" key={k}>
                {k}
                <h2>{v}</h2>
              </div>
            ))}
          </div>
          <h3>Recent requests</h3>
          {!history.length && empty("No requests yet")}
          {history.slice(0, 12).map((row) => (
            <button
              className="history"
              key={row.id}
              onClick={() => go("Assistant", row.conversation)}
            >
              <span>
                {row.question}
                <small>
                  {when(row.created)} · {row.owner}
                </small>
              </span>
              <span className={"pill " + row.status}>{row.status}</span>
            </button>
          ))}
        </>
      )}
      {page === "Approvals" && (
        <>
          {!waiting.length && empty("All caught up")}
          {waiting.map((row) => (
            <Result key={row.id} {...{ row, role, review, busy }} />
          ))}
        </>
      )}
      {page === "Orders" && (
        <>
          {!orders.length && empty("No orders recorded")}
          {orders.map((o) => (
            <article className="result" key={o.id}>
              <div className="between">
                <strong>PO-{o.id.slice(0, 8).toUpperCase()}</strong>
                <small>{when(o.created)}</small>
              </div>
              <h3>
                {o.details.quantity} × {o.details.product}
              </h3>
              <p>
                {o.details.supplier} · {money(o.details.total)}
              </p>
              <details>
                <summary>View supplier email draft</summary>
                <p>{o.body || "Draft pending"}</p>
              </details>
            </article>
          ))}
        </>
      )}
      {page === "Inventory" && (
        <>
          <p>
            Internal stock in the sample warehouse. Simulated orders leave these
            quantities unchanged.
          </p>
          <div className="tiles">
            {inventory.map((i) => (
              <div className="tile" key={i.category}>
                <Package />
                <h3>{i.category}</h3>
                {i.available} available
              </div>
            ))}
          </div>
        </>
      )}
      {page === "Suppliers" && (
        <>
          <input
            className="search"
            value={search}
            placeholder="Find a supplier or product"
            onChange={(e) => setSearch(e.target.value)}
          />
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Supplier",
                    "Product",
                    "Price",
                    "Available",
                    "Warranty",
                    "Delivery",
                  ].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((p) => (
                  <tr key={p.sku}>
                    <td>{p.supplier}</td>
                    <td>{p.product}</td>
                    <td>{money(p.price)}</td>
                    <td>{p.stock}</td>
                    <td>{p.warranty} yr</td>
                    <td>{p.days} days</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!filtered.length && <p>No matching products.</p>}
        </>
      )}
      {page === "MCP servers" && (
        <>
          <div className="between">
            <p>
              {data.database} · {data.retrieval} retrieval
            </p>
            <button
              onClick={async () => {
                setStatus("Checking…");
                try {
                  await api("discover", {});
                  await refresh();
                  setStatus("Discovery complete");
                } catch (e) {
                  setStatus("Discovery failed");
                  fail(e.message);
                }
              }}
            >
              <RefreshCw />
              Rediscover
            </button>
          </div>
          <small>{status || "Tools registered at last discovery"}</small>
          {Object.entries(servers).map(([name, tools]) => (
            <div className="server" key={name}>
              <h3>
                <Server /> {name}
              </h3>
              <div className="actions">
                {tools.map((t) => (
                  <code key={t}>{t}</code>
                ))}
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
