"""
Auto-rewrite hooks for PromptWorkshop on Hermes.

The interesting event is ``pre_gateway_dispatch``: fires after Hermes
has resolved which agent will handle an inbound platform message but
BEFORE the agent runtime sees the body. Returning a dict from the
handler is how a plugin steers the dispatch:

    {"action": "skip", "reason": "..."}       drop, no reply
    {"action": "rewrite", "text": "new text"} replace event.text and continue
    {"action": "allow"} or None               permit standard processing

We use "rewrite" for always-mode and smart-mode matches; "allow" for
everything else.

Why no "prompt" mode (interactive buttons) here: the research pass for
this integration confirmed that Hermes does not currently expose a
generic plugin-facing inline-keyboard / action-button API
(hermes-agent#15311 is open). Adding text-suggestion `ReplyKeyboardMarkup`
requires patching gateway/platforms/telegram.py, which we won't do from
an installer. The user picked off/always/smart as the deliverable.

The bundled Hermes plugins (disk-cleanup, google_meet, spotify, etc.)
all wrap their hook handlers in broad try/except so a plugin bug
cannot crash the agent loop. We follow that convention.
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Any, Dict, Tuple

from .config import PromptWorkshopConfig, load
from .tools import route_message

logger = logging.getLogger("promptworkshop.hooks")

COMMAND_RE = re.compile(
    r"^\s*[\\/](workshop|promptworkshop|boxer|promptboxer)(?:@[A-Za-z0-9_]+)?(?:\s+([\s\S]*))?$",
    re.IGNORECASE,
)


def pre_gateway_dispatch(event: Any, gateway: Any = None, session_store: Any = None, **kwargs: Any) -> Any:
    """Hermes hook entry point. Signature matches the docs:
        def my_callback(event, gateway, session_store, **kwargs)
    """
    try:
        return _dispatch(event)
    except Exception as exc:
        # Mirroring disk-cleanup / google_meet conventions: defensive
        # try/except in every hook handler so a transient bug here
        # NEVER blocks the user's message.
        logger.debug("promptworkshop pre_gateway_dispatch error: %s", exc)
        return None


def _dispatch(event: Any) -> Dict[str, Any] | None:
    config = load()

    text = _extract_text(event)
    if not text:
        return None

    command_task = _command_task(text)
    if command_task:
        ok, payload = route_message(command_task, config=config)
        if ok:
            return {"action": "rewrite", "text": payload}
        logger.info("promptworkshop command route fell back to allow: %s", payload)
        return None

    if config.mode == "off":
        return None

    if config.mode == "smart" and not _smart_should_route(text, config):
        return None

    ok, payload = route_message(text, config=config)
    if not ok:
        # Routing failed — do NOT swallow the user's original message.
        # Returning None ("allow") lets Hermes dispatch the raw text to
        # the agent, which is the correct fallback: a PromptWorkshop outage
        # must not silently drop messages.
        logger.info("promptworkshop route fell back to allow: %s", payload)
        return None
    return {"action": "rewrite", "text": payload}


def _extract_text(event: Any) -> str:
    """Pull ``event.text`` defensively. Some platforms send None for
    media-only messages — treat that as 'no text to harden'."""
    value = getattr(event, "text", None)
    if isinstance(value, str):
        return value
    return ""


def _command_task(text: str) -> str | None:
    match = COMMAND_RE.match(text)
    if not match:
        return None
    task = (match.group(2) or "").strip()
    return task or None


def _smart_should_route(text: str, config: PromptWorkshopConfig) -> bool:
    """Smart mode triggers when EITHER condition holds.

    Two-axis check is deliberate. Length alone would route every
    multi-paragraph note. Keywords alone would miss a long, keyword-
    free request like "draft a follow-up email to the team after the
    incident covering blame-free framing, three action items, and a
    timeline that fits a Tuesday standup". Both together (length OR
    keywords) match the common cases the user described: refactor /
    implement / migrate / audit / build, plus any genuinely-long
    message that probably benefits from hardening.

    Keyword matching is WORD-BOUNDARY, not substring. An earlier
    version used ``kw in lowered`` which produced false positives
    on "respecting" matching ``spec`` and "complimentary" matching
    ``implement``. The compiled regex below uses ``\\b`` boundaries
    so "spec" matches "spec" but not "respecting" — and is cached
    per (keywords-tuple) so the regex is built once per config load,
    not once per inbound message.
    """
    if len(text) >= config.smart_min_length:
        return True
    pattern = _compile_keyword_pattern(tuple(config.smart_keywords))
    if pattern is None:
        return False
    return pattern.search(text.lower()) is not None


@lru_cache(maxsize=4)
def _compile_keyword_pattern(keywords: Tuple[str, ...]) -> "re.Pattern[str] | None":
    """Compile word-boundary regex from a keywords tuple.

    Tuple-keyed lru_cache so the same config doesn't rebuild the regex
    on every message. Cache size 4 is plenty for normal use (one
    config), with headroom for tests or mode-switching mid-session.
    """
    if not keywords:
        return None
    parts = [re.escape(kw.strip().lower()) for kw in keywords if kw and kw.strip()]
    if not parts:
        return None
    # \b only works for word characters (letters/digits/underscore).
    # Our keywords are plain words so this is safe; if we ever ship
    # punctuation-containing keywords ("c++") we'd need a different
    # boundary strategy.
    return re.compile(r"\b(?:" + "|".join(parts) + r")\b", re.IGNORECASE)
