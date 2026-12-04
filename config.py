import os

from dotenv import load_dotenv

load_dotenv()

api_hash = os.getenv("API_HASH")
session_name = os.getenv("SESSION_NAME", "anon")
open_router_api_key = os.getenv("OPENROUTER_API_KEY")
gemini_api_key = os.getenv("GEMINI_API_KEY")
# The original hard-coded "gemma-3-12b-it" now returns 404; models retire, so keep this configurable.
gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

_raw_api_id = os.getenv("API_ID")
api_id = int(_raw_api_id) if _raw_api_id and _raw_api_id.isdigit() else None


def require_telegram_credentials():
    """Fail with a readable message instead of `int(None)` at import time."""
    if api_id is None or not api_hash:
        raise SystemExit("Missing API_ID / API_HASH. Copy .env.example to .env and fill them in.")
    return api_id, api_hash
