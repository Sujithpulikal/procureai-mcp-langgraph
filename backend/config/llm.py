"""One model instance per API worker. Demo mode makes no model calls."""

import os

from backend.config.settings import PROVIDER


class LLMService:
    def __init__(self):
        self.llm_for_agent = self._initialize_llm()
        self.llm_general = self.llm_for_agent

    def _initialize_llm(self):
        if PROVIDER == "demo":
            return None
        from langchain_openai import ChatOpenAI

        if PROVIDER == "bedrock":
            options = dict(
                model=os.getenv("BEDROCK_MODEL") or "google.gemma-4-31b",
                base_url=os.getenv("BEDROCK_BASE_URL")
                or "https://bedrock-mantle.us-east-1.api.aws/openai/v1",
                api_key=os.getenv("AWS_BEARER_TOKEN_BEDROCK"),
            )
        elif PROVIDER == "openai":
            options = dict(model=os.getenv("OPENAI_MODEL"), api_key=os.getenv("OPENAI_API_KEY"))
        else:
            raise ValueError("Set LLM_PROVIDER to demo, bedrock or openai")
        if not options["api_key"] or not options["model"]:
            raise ValueError(f"Missing model or API key for {PROVIDER}. Check .env.")
        if os.getenv("REASONING_EFFORT"):
            options["reasoning_effort"] = os.environ["REASONING_EFFORT"]
        return ChatOpenAI(
            **options,
            temperature=0,
            timeout=60,
            max_retries=1,
            stream_usage=os.getenv("STREAM_USAGE", "false").lower() == "true",
        )

    def get_agent_llm(self):
        return self.llm_for_agent

    def get_general_llm(self):
        return self.llm_general


llm_service = LLMService()
