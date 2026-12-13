from functools import lru_cache

from langchain_openai import ChatOpenAI

from app import config


@lru_cache
def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=config.MODEL_NAME,
        temperature=0.4,
        max_tokens=config.MAX_TOKENS,
        api_key=config.OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
    )
