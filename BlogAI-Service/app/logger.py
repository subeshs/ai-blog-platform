import os
import json
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime, timezone
from typing import Optional

# Ensure logs directory exists at the root of BlogAI-Service
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

APP_LOG_PATH = os.path.join(LOG_DIR, "app.log")
LLM_LOG_PATH = os.path.join(LOG_DIR, "llm_api.log")

# ------------------------------------------------------------------------------
# 1. Application Logger (Categories, scraping, feed ingestion, API endpoints, errors)
# ------------------------------------------------------------------------------
app_formatter = logging.Formatter("%(asctime)s [%(levelname)s] [%(name)s]: %(message)s")

# Rotating file handler for app.log (5 MB max, 3 backups)
app_file_handler = RotatingFileHandler(
    APP_LOG_PATH,
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8",
)
app_file_handler.setFormatter(app_formatter)

# Console handler for terminal output
app_console_handler = logging.StreamHandler()
app_console_handler.setFormatter(app_formatter)

# Base app logger
app_logger = logging.getLogger("blog_ai_service")
app_logger.setLevel(logging.INFO)
if not app_logger.handlers:
    app_logger.addHandler(app_file_handler)
    app_logger.addHandler(app_console_handler)


# ------------------------------------------------------------------------------
# 2. Dedicated LLM API Logger (Prompts, completions, tokens, latency, status)
# ------------------------------------------------------------------------------
llm_logger = logging.getLogger("blog_ai.llm")
llm_logger.setLevel(logging.INFO)
llm_logger.propagate = False  # Don't duplicate raw JSON into parent console/root handlers

# Rotating file handler for llm_api.log (10 MB max, 5 backups)
llm_file_handler = RotatingFileHandler(
    LLM_LOG_PATH,
    maxBytes=10 * 1024 * 1024,
    backupCount=5,
    encoding="utf-8",
)
llm_file_handler.setFormatter(logging.Formatter("%(message)s"))
if not llm_logger.handlers:
    llm_logger.addHandler(llm_file_handler)


def setup_logging():
    """Configure root and service loggers so all modules write to app.log and console."""
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    # Avoid duplicate handlers if setup_logging is called multiple times
    if not any(isinstance(h, RotatingFileHandler) and getattr(h, 'baseFilename', '') == APP_LOG_PATH for h in root.handlers):
        root.addHandler(app_file_handler)


def log_llm_call(
    stage: str,
    model: str,
    input_text: str,
    output_text: str,
    prompt_tokens: Optional[int] = None,
    completion_tokens: Optional[int] = None,
    total_tokens: Optional[int] = None,
    latency_seconds: Optional[float] = None,
    status: str = "SUCCESS",
    error: Optional[str] = None,
):
    """
    Log structured LLM interaction with trimmed input/output, token counts, and latency.
    Writes full record to logs/llm_api.log and a clean summary to logs/app.log.
    """
    # Trim input and output for clean, readable logs (max 300 chars preview)
    trimmed_input = (input_text[:300] + "...") if len(input_text) > 300 else input_text
    trimmed_output = (output_text[:300] + "...") if len(output_text) > 300 else output_text

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "model": model,
        "status": status,
        "latency_seconds": round(latency_seconds, 3) if latency_seconds is not None else None,
        "tokens": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        },
        "input_preview": trimmed_input.replace("\n", " ").strip(),
        "output_preview": trimmed_output.replace("\n", " ").strip(),
    }
    if error:
        record["error"] = error

    # 1. Write structured JSON record to llm_api.log
    llm_logger.info(json.dumps(record, ensure_ascii=False))

    # 2. Write clean summary to app.log
    token_str = (
        f"tokens={total_tokens} (prompt={prompt_tokens}, completion={completion_tokens})"
        if total_tokens is not None
        else "tokens=N/A"
    )
    lat_str = f"{latency_seconds:.2f}s" if latency_seconds is not None else "N/A"
    app_logger.info(
        f"[LLM CALL] [{stage}] model={model} status={status} latency={lat_str} {token_str}"
    )
