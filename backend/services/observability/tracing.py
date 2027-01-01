import os


def config(run_id):
    options = {"configurable": {"thread_id": run_id}, "recursion_limit": 12}
    if os.getenv("LANGFUSE_ENABLED", "").lower() == "true":
        from langfuse.langchain import CallbackHandler

        options["callbacks"] = [CallbackHandler()]
    return options
