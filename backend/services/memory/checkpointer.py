from contextlib import asynccontextmanager

from backend.config.settings import DATABASE, RUNTIME


@asynccontextmanager
async def checkpointer():
    if DATABASE:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

        async with AsyncPostgresSaver.from_conn_string(DATABASE) as saver:
            await saver.setup()
            yield saver
    else:
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

        async with AsyncSqliteSaver.from_conn_string(str(RUNTIME / "graph.db")) as saver:
            await saver.setup()
            yield saver
