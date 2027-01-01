import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command
from pydantic import BaseModel, Field

from backend.api.auth import actor, login
from backend.config.settings import DATABASE, PROVIDER, ROOT, WEAVIATE
from backend.services.agent.workflow import build
from backend.services.mcp_client.client import registry
from backend.services.memory.checkpointer import checkpointer
from backend.services.memory.recall import remember
from backend.services.observability.tracing import config
from database.store import init, load_run, now, rows, write

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    init()
    # Single API worker. Make interrupted writes visible after an unclean restart.
    write("UPDATE runs SET status='interrupted' WHERE status='approved'")
    write("UPDATE runs SET status='pending' WHERE status='rejecting'")
    write("UPDATE runs SET status='failed' WHERE status='running'")
    for attempt in range(30):
        try:
            await registry.discover()
            break
        except Exception:
            if attempt == 29:
                raise
            await asyncio.sleep(1)
    async with checkpointer() as saver:
        app.state.graph = build(saver)
        log.info("Ready • %s • %d MCP tools", PROVIDER, len(registry.tools))
        yield


app = FastAPI(title="ProcureAI", lifespan=lifespan)
app.post("/api/login")(login)


@app.get("/api/health")
def health():
    return {
        "provider": PROVIDER,
        "servers": registry.servers,
        "database": "PostgreSQL" if DATABASE else "SQLite",
        "retrieval": "Weaviate" if WEAVIATE else "Local",
    }


@app.post("/api/discover")
async def discover(user=Depends(actor)):
    await registry.discover()
    return health()


@app.get("/api/workspace")
def workspace(user=Depends(actor)):
    where, args = ("", []) if user == "manager" else (" WHERE owner=?", [user])
    history = rows("SELECT * FROM runs" + where + " ORDER BY created DESC LIMIT 150", *args)
    for row in history:
        row["result"] = json.loads(row.pop("payload"))
    orders = rows(
        "SELECT o.id, o.details, o.created, d.body FROM orders o LEFT JOIN drafts d ON o.id=d.id "
        "ORDER BY o.created DESC"
    )
    for o in orders:
        o["details"] = json.loads(o["details"])
    return {
        "history": history,
        "orders": [o for o in orders if user == "manager" or o["details"]["owner"] == user],
        "inventory": rows("SELECT * FROM inventory ORDER BY category"),
        "products": rows("SELECT * FROM products ORDER BY supplier,price"),
        **health(),
    }


class Chat(BaseModel):
    question: str = Field(min_length=1, max_length=1200)
    conversation: uuid.UUID


def event(value):
    return "data: " + json.dumps(value) + "\n\n"


@app.post("/api/chat")
async def chat(q: Chat, user=Depends(actor)):
    rid = uuid.uuid4().hex
    conversation = str(q.conversation)
    previous = rows(
        "SELECT payload FROM runs WHERE owner=? AND conversation=? AND status IN "
        "('done','pending','completed') ORDER BY created DESC LIMIT 1",
        user,
        conversation,
    )
    prior = json.loads(previous[0]["payload"]).get("plan", {}) if previous else {}
    write(
        "INSERT INTO runs VALUES(?,?,?,?,?,?,?)",
        rid,
        user,
        conversation,
        q.question,
        now(),
        "running",
        "{}",
    )
    graph = app.state.graph

    async def stream():
        start = time.perf_counter()
        try:
            state = {"id": rid, "owner": user, "question": q.question, "previous": prior}
            cfg = config(rid)
            async for update in graph.astream(state, config=cfg, stream_mode="custom"):
                yield event(update)
            snapshot = await graph.aget_state(cfg)
            result = snapshot.values["result"]
            result["ms"] = round(1000 * (time.perf_counter() - start))
            status = "pending" if snapshot.next else "done"
            write("UPDATE runs SET status=?,payload=? WHERE id=?", status, json.dumps(result), rid)
            yield event({"record": load_run(rid)})
        except Exception:
            log.exception("Chat failure %s", rid)
            yield event(
                {
                    "error": "Request failed. Check the server logs, provider settings and MCP services."
                }
            )
        finally:
            write("UPDATE runs SET status='failed' WHERE id=? AND status='running'", rid)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
    )


class Review(BaseModel):
    approve: bool


@app.post("/api/review/{rid}")
async def review(rid: str, review: Review, user=Depends(actor)):
    if user != "manager":
        raise HTTPException(403, "Manager access required")
    status = "approved" if review.approve else "rejecting"
    if not write("UPDATE runs SET status=? WHERE id=? AND status='pending'", status, rid):
        raise HTTPException(409, "Request is not awaiting approval")
    return await finish(rid, review.approve)


@app.post("/api/retry/{rid}")
async def retry(rid: str, user=Depends(actor)):
    if user != "manager":
        raise HTTPException(403, "Manager access required")
    if not write("UPDATE runs SET status='approved' WHERE id=? AND status='interrupted'", rid):
        raise HTTPException(409, "Only interrupted approvals can be retried")
    return await finish(rid, True)


async def finish(rid, approve):
    graph, cfg = app.state.graph, config(rid)
    try:
        snapshot = await graph.aget_state(cfg)
        if snapshot.next:
            command = Command(resume=approve) if "review" in snapshot.next else None
            await graph.ainvoke(command, config=cfg)
        r = (await graph.aget_state(cfg)).values["result"]
        if approve:
            if "order" not in r:
                raise RuntimeError("Incomplete approval")
            remember(
                rid,
                load_run(rid)["owner"],
                f"{r['plan']['category']} • {r['best']['supplier']} • {r['order']}",
            )
        write(
            "UPDATE runs SET status=?, payload=? WHERE id=?",
            "completed" if approve else "rejected",
            json.dumps(r),
            rid,
        )
        return load_run(rid)
    except Exception:
        log.exception("Review failed")
        write("UPDATE runs SET status=? WHERE id=?", "interrupted" if approve else "pending", rid)
        raise HTTPException(
            503, "Review interrupted. Check orders and retry after restoring the affected service."
        )


app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True), name="dashboard")
