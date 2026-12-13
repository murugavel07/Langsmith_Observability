import os

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "300"))
MAX_IMPROVEMENTS = int(os.getenv("MAX_IMPROVEMENTS", "3"))
