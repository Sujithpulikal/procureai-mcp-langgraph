import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Box,
  Package,
  ChartNoAxesColumn,
  SquarePen,
  MessageSquareText,
  ClipboardCheck,
  Store,
  Truck,
  Network,
  ArrowUp,
  ArrowUpRight,
  Monitor,
  BookOpen,
  Boxes,
  LogOut,
  Menu,
  RefreshCw,
  X,
} from "lucide-react";
import { api } from "./services/api";
import Parcel from "./components/Parcel";
import { Result } from "./components/Result";
import Workspace from "./pages/Workspace";
import "./style.css";

const nav = [
  ["Assistant", MessageSquareText],
  ["Overview", ChartNoAxesColumn],
  ["Approvals", ClipboardCheck],
  ["Orders", Truck],
  ["Inventory", Boxes],
  ["Suppliers", Store],
  ["MCP servers", Network],
];
const examples = [
  [Monitor, "Source laptops", "Buy 10 laptops under ₹7 lakh"],
  [Package, "Check stock", "Show all available inventory"],
  [BookOpen, "Read a policy", "What is the warranty policy?"],
];
const brand = (
  <div className="logo">
    <b>
      <Box size={25} />
    </b>
    Procure<span>AI</span>
  </div>
);
function rowsExist(data, conversation) {
  return data?.history?.some((r) => r.conversation === conversation);
}
function App() {
  const [role, setRole] = useState(sessionStorage.role || "");
  const [account, setAccount] = useState("manager"),
    [pass, setPass] = useState("procure-demo");
  const [page, setPage] = useState("Assistant"),
    [data, setData] = useState(null);
  const [conversation, setConv] = useState(() => crypto.randomUUID());
  const [busy, setBusy] = useState(false),
    [err, fail] = useState(""),
    [open, setOpen] = useState(false);
  const [text, setText] = useState(""),
    [trace, setTrace] = useState({}),
    [pending, setPending] = useState("");
  const bottom = useRef();
  async function refresh() {
    try {
      setData(await api("workspace"));
    } catch (e) {
      fail(e.message);
    }
  }
  useEffect(() => {
    if (role) refresh();
  }, [role]);
  useEffect(() => {
    const el =
      bottom.current?.parentElement?.lastElementChild?.previousElementSibling;
    if (rowsExist(data, conversation) || pending)
      el?.scrollIntoView({ block: "start" });
  }, [data, pending, conversation, page]);
  async function login(e) {
    e.preventDefault();
    fail("");
    try {
      let s = await api("login", { role: account, password: pass });
      sessionStorage.token = s.token;
      sessionStorage.role = s.role;
      setRole(s.role);
    } catch (e) {
      fail(e.message);
    }
  }
  function go(next, id) {
    setOpen(false);
    fail("");
    setPage(next);
    if (id) setConv(id);
    setText("");
  }
  async function send(q) {
    if (!q.trim() || busy) return;
    fail("");
    setBusy(true);
    setText("");
    setPending(q);
    setTrace({});
    try {
      await api("chat", { question: q.trim(), conversation }, (update) => {
        if (update.tool)
          setTrace((prev) => ({
            ...prev,
            [update.tool]:
              update.ms === undefined ? "Running" : update.ms + " ms",
          }));
      });
    } catch (e) {
      fail(e.message);
      setText(q);
    } finally {
      await refresh();
      setPending("");
      setBusy(false);
    }
  }
  async function review(id, approve) {
    setBusy(true);
    fail("");
    try {
      await api(
        (approve === "retry" ? "retry/" : "review/") + id,
        approve === "retry" ? {} : { approve },
      );
    } catch (e) {
      fail(e.message);
    } finally {
      await refresh();
      setBusy(false);
    }
  }
  if (!role)
    return (
      <div className="login">
        <form onSubmit={login}>
          {brand}
          <Parcel />
          <h1>Purchasing workspace</h1>
          <p>
            Use the prefilled demo password to explore sample orders and
            approvals.
          </p>
          <label>
            Workspace role
            <select
              value={account}
              onChange={(e) => setAccount(e.target.value)}
            >
              <option value="manager">Manager · Request and review</option>
              <option value="buyer">Buyer · Request only</option>
            </select>
          </label>
          <label>
            Password
            <input
              value={pass}
              type="password"
              onChange={(e) => setPass(e.target.value)}
            />
          </label>
          {err && <p role="alert">{err}</p>}
          <button className="primary">
            Open workspace <ArrowUpRight />
          </button>
        </form>
      </div>
    );
  if (!data)
    return (
      <div className="empty">
        {err || "Loading workspace…"}
        <button onClick={refresh}>Retry</button>
      </div>
    );
  const count = data.history.filter((r) =>
    ["pending", "interrupted"].includes(r.status),
  ).length;
  const recent = Array.from(
    new Set(data.history.map((r) => r.conversation)),
  ).slice(0, 5);
  const rows = data.history
    .filter((r) => r.conversation === conversation)
    .reverse();
  return (
    <div className="app">
      {open && <div className="mask" onClick={() => setOpen(false)} />}
      <aside className={open ? "open" : ""}>
        {brand}
        <button
          disabled={busy}
          className="primary new"
          onClick={() => go("Assistant", crypto.randomUUID())}
        >
          <SquarePen />
          New request
        </button>
        <nav>
          {nav.map(([k, I]) => (
            <button
              disabled={busy}
              key={k}
              className={page === k ? "active" : ""}
              onClick={() => go(k)}
            >
              <I />
              {k}
              {k === "Approvals" && count > 0 && <em>{count}</em>}
            </button>
          ))}
        </nav>
        <div className="recent">
          <small>RECENT REQUESTS</small>
          {recent.map((id) => (
            <button
              disabled={busy}
              key={id}
              onClick={() => go("Assistant", id)}
            >
              {data.history.find((r) => r.conversation === id).question}
            </button>
          ))}
          {!recent.length && <p>Your requests will appear here.</p>}
        </div>
        <div className="profile">
          <b>{role[0].toUpperCase()}</b>
          <div>
            {role}
            <small>Procurement team</small>
          </div>
          <button
            title="Sign out"
            onClick={() => {
              sessionStorage.clear();
              location.reload();
            }}
          >
            <LogOut />
          </button>
        </div>
      </aside>
      <main>
        <header>
          <button className="hamburger" onClick={() => setOpen(true)}>
            <Menu />
          </button>
          <strong>{page}</strong>
          <div className="spacer" />
          <span className="pill">
            {data.provider === "demo" ? "Demo mode" : data.provider}
          </span>
          <button title="Refresh workspace" onClick={refresh}>
            <RefreshCw />
          </button>
        </header>
        {err && (
          <div role="alert">
            {err}
            <button onClick={() => fail("")}>
              <X />
            </button>
          </div>
        )}
        <div className="body">
          {page !== "Assistant" ? (
            <Workspace
              {...{ page, data, role, review, busy, go, refresh, fail }}
            />
          ) : (
            <div className="content">
              {!rows.length && !pending && (
                <>
                  <div className="hero">
                    <div>
                      <small>PROCUREMENT ASSISTANT</small>
                      <h1>
                        What does your
                        <br />
                        team need?
                      </h1>
                      <p>
                        Check stock, compare quotes and prepare a purchase
                        request for review.
                      </p>
                    </div>
                    <Parcel />
                  </div>
                  <h3 className="start">Try a request</h3>
                  <div className="examples">
                    {examples.map(([I, title, q]) => (
                      <button key={title} onClick={() => send(q)}>
                        <div className="between">
                          <b>
                            <I size={21} />
                          </b>
                          <ArrowUpRight />
                        </div>
                        <strong>{title}</strong>
                        <span>{q}</span>
                      </button>
                    ))}
                  </div>
                  <div className="connection">
                    <i />
                    {Object.keys(data.servers).length} MCP servers ·{" "}
                    {Object.values(data.servers).flat().length} tools discovered
                  </div>
                </>
              )}
              {rows.map((row, i) => (
                <Result
                  key={row.id}
                  {...{ row, role, busy, review }}
                  send={i === rows.length - 1 ? send : null}
                />
              ))}
              {pending && (
                <div aria-live="polite" className="result">
                  <h3>{pending}</h3>
                  <p>Processing request…</p>
                  {Object.entries(trace).map(([k, v]) => (
                    <div className="line" key={k}>
                      <code>{k}</code>
                      {v}
                    </div>
                  ))}
                </div>
              )}
              <div ref={bottom} />
            </div>
          )}
        </div>
        {page === "Assistant" && (
          <footer>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                send(text);
              }}
            >
              <textarea
                maxLength={1200}
                rows="2"
                value={text}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    send(text);
                  }
                }}
                placeholder="Ask about stock, policies or a purchase…"
              />
              <button
                disabled={busy || !text.trim()}
                aria-label="Send"
                className="primary"
              >
                <ArrowUp />
              </button>
            </form>
            <small>
              Simulated orders only. Supplier emails stay in drafts.
            </small>
          </footer>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
