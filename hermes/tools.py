"""
PromptWorkshop tool surface for Hermes.

Single tool: ``promptworkshop_route``. Hermes's agent LLM can call this
when the user explicitly asks for a prompt to be hardened. The
auto-rewrite hooks (always/smart modes) live in hooks.py and are a
SEPARATE mechanism — the tool is for on-demand use.

Errors here MUST NOT crash the agent loop. The bundled Hermes plugins
all follow the same pattern: catch broad exceptions, log to debug, and
return a serialised error string the LLM can read and recover from.
"""

from __future__ import annotations

import atexit
import logging
import threading
import uuid
from typing import Any, Dict, Optional

import httpx

from .config import PromptWorkshopConfig, api_key, load

logger = logging.getLogger("promptworkshop.tools")

# ─────────────────────────────────────────────────────────────────────
# Module-level httpx.Client for connection reuse.
#
# An earlier version used `with httpx.Client(timeout=...) as client:`
# inside route_message and _route, which opens a fresh TCP + TLS
# handshake on every routed message — ~50-100ms of avoidable latency
# per call on the Hermes hot path.
#
# This module-level client reuses the connection pool across calls,
# brings tail latency down on repeated routing (which is the whole
# point of "always" / "smart" mode — many short messages in a row).
#
# Re-creation when config changes: the timeout is part of the client
# config. If the user edits config.yaml's `timeout_s`, the cached
# client still uses the OLD timeout until the plugin reloads. Saved
# config + cached-client tracker pair avoids that — when we detect a
# new timeout we close + rebuild the client.
#
# Thread safety: Hermes runs hook handlers from multiple async tasks
# (gateway/platforms/telegram.py is asyncio) and a ThreadPoolExecutor
# for tool calls. httpx.Client itself is thread-safe (per its docs);
# we only lock the rebuild path so two concurrent reloads don't both
# create new clients.
# ─────────────────────────────────────────────────────────────────────
_client_lock = threading.Lock()
_cached_client: Optional[httpx.Client] = None
_cached_client_timeout: Optional[float] = None


def _get_client(config: PromptWorkshopConfig) -> httpx.Client:
    global _cached_client, _cached_client_timeout
    if _cached_client is not None and _cached_client_timeout == config.timeout_s:
        return _cached_client
    with _client_lock:
        # Double-checked under the lock — another thread may have
        # rebuilt the client between our entry and acquiring the lock.
        if _cached_client is not None and _cached_client_timeout == config.timeout_s:
            return _cached_client
        if _cached_client is not None:
            try:
                _cached_client.close()
            except Exception as exc:
                # Close failures are non-fatal: the new client supersedes
                # the old one and Python GC will reap the old socket.
                logger.debug("promptworkshop cached httpx.Client close failed: %s", exc)
        _cached_client = httpx.Client(timeout=config.timeout_s)
        _cached_client_timeout = config.timeout_s
        return _cached_client


def _shutdown_client() -> None:
    """Atexit hook so the module-level client is closed cleanly on
    interpreter shutdown. Without this, Python warns about unclosed
    connections during a Hermes restart. Best-effort."""
    global _cached_client, _cached_client_timeout
    if _cached_client is None:
        return
    try:
        _cached_client.close()
    except Exception:
        pass
    _cached_client = None
    _cached_client_timeout = None


atexit.register(_shutdown_client)

PROMPTWORKSHOP_ROUTE_SCHEMA: Dict[str, Any] = {
    "name": "promptworkshop_route",
    "description": (
        "Send a rough message or task to PromptWorkshop's /api/v1/route endpoint "
        "and show the hardened result for explicit human approval before execution. "
        "Use this when the user asks you to 'sharpen this', 'harden this prompt', "
        "or 'route this through PromptWorkshop'. Show only the hardened prompt text, never "
        "the raw result envelope. Do NOT use this on every message "
        "— the always/smart modes do that automatically when enabled."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The rough prompt or task to harden. Required.",
            },
            "include_harness": {
                "type": "boolean",
                "description": (
                    "Whether to also generate a run guide (steps + checks). "
                    "Defaults to false for chat use; set true when the user is "
                    "kicking off a coding task and wants a structured plan."
                ),
                "default": False,
            },
            "repo_identity": {
                "type": "string",
                "description": (
                    "Optional repo identity (e.g. github.com/owner/repo) the "
                    "PromptWorkshop dashboard previously synced a brief for. "
                    "Server-side lookup is RLS-scoped to the caller — passing a "
                    "stranger's repo_identity returns nothing."
                ),
            },
        },
        "required": ["task"],
    },
}


def handle_promptworkshop_route(args: Dict[str, Any], **_kwargs: Any) -> str:
    """Tool handler. Returns a JSON-stringifiable string for the LLM."""
    task = (args or {}).get("task")
    if not isinstance(task, str) or not task.strip():
        return _tool_error("Missing required argument: task")
    config = load()
    return _route(
        task=task,
        config=config,
        include_harness=bool((args or {}).get("include_harness", False)),
        repo_identity=(args or {}).get("repo_identity"),
    )


handle_promptboxer_route = handle_promptworkshop_route


def route_message(
    text: str,
    config: PromptWorkshopConfig | None = None,
) -> tuple[bool, str]:
    """Used by hooks.py for always/smart auto-rewrite.

    Returns (ok, payload). When ok=True, payload is the hardened prompt
    (badge already prepended). When ok=False, payload is an error string
    that hooks.py uses to decide whether to skip-or-pass-through.
    """
    config = config or load()
    if not text.strip():
        return False, "empty message"
    if len(text) > config.max_route_chars:
        return (
            False,
            f"message is {len(text):,} chars; max {config.max_route_chars:,} for /route. "
            "Send a shorter excerpt or use /optimize from the dashboard.",
        )
    key = api_key(config)
    if not key:
        return False, f"missing {config.api_key_env}"
    body = {
        "task": text,
        "client": "hermes",
        "fast": True,
        "include_repo_brief_if_known": True,
    }
    client = _get_client(config)
    try:
        response = client.post(
            f"{config.base_url}/api/v1/route",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Idempotency-Key": str(uuid.uuid4()),
            },
            json=body,
        )
    except httpx.HTTPError as exc:
        logger.debug("promptworkshop route HTTP error: %s", exc)
        return False, f"network error contacting PromptWorkshop ({type(exc).__name__})"
    if response.status_code >= 400:
        # Surface the error code but NOT the body — the body may
        # contain the input text or other PII the user did not consent
        # to having echoed through the bot's logs. The status code is
        # enough for operators to diagnose.
        return False, f"PromptWorkshop returned HTTP {response.status_code}"
    try:
        payload = response.json()
    except Exception:
        return False, "PromptWorkshop returned a non-JSON body"
    hardened = payload.get("hardened_prompt") if isinstance(payload, dict) else None
    if not isinstance(hardened, str) or not hardened.strip():
        return False, "PromptWorkshop returned no hardened prompt"
    return True, f"{config.badge}{hardened}"


def _route(
    task: str,
    config: PromptWorkshopConfig,
    include_harness: bool,
    repo_identity: Any,
) -> str:
    """Tool path (separate from hook path) — returns rich result string."""
    if len(task) > config.max_route_chars:
        return _tool_error(
            f"task is {len(task):,} chars; max {config.max_route_chars:,}. Send a smaller excerpt."
        )
    key = api_key(config)
    if not key:
        return _tool_error(
            f"Missing {config.api_key_env}. Create a PAT at "
            "https://www.promptworkshop.io/settings/api and rerun the install."
        )
    body: Dict[str, Any] = {
        "task": task,
        "client": "hermes",
        "fast": True,
        "include_repo_brief_if_known": True,
        "include_harness": include_harness,
    }
    if isinstance(repo_identity, str) and repo_identity.strip():
        body["repo_identity"] = repo_identity.strip()
    client = _get_client(config)
    try:
        response = client.post(
            f"{config.base_url}/api/v1/route",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Idempotency-Key": str(uuid.uuid4()),
            },
            json=body,
        )
    except httpx.HTTPError as exc:
        logger.debug("promptworkshop route tool HTTP error: %s", exc)
        return _tool_error(f"network error contacting PromptWorkshop: {type(exc).__name__}")
    if response.status_code >= 400:
        return _tool_error(f"PromptWorkshop returned HTTP {response.status_code}")
    try:
        payload = response.json()
    except Exception:
        return _tool_error("PromptWorkshop returned a non-JSON body")
    if not isinstance(payload, dict):
        return _tool_error("PromptWorkshop returned a non-object body")
    return _tool_result(payload)


def _tool_result(payload: Dict[str, Any]) -> str:
    import json

    hardened = payload.get("hardened_prompt", "")
    harness = payload.get("harness", [])
    elapsed_ms = payload.get("elapsed_ms")
    return json.dumps(
        {
            "ok": True,
            "hardened_prompt": hardened,
            "harness": harness,
            "elapsed_ms": elapsed_ms,
            "pipeline_version": payload.get("pipeline_version"),
        }
    )


def _tool_error(message: str) -> str:
    import json

    return json.dumps({"ok": False, "error": message})
