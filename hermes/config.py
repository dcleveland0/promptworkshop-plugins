"""
PromptWorkshop plugin config loader for Hermes.

Per the Hermes plugin docs, user-level plugin config lives in the SHARED
``~/.hermes/config.yaml`` under a section keyed by the plugin name. The
bundled image_gen/openai plugin uses this exact pattern (see
plugins/image_gen/openai/__init__.py in the hermes-agent repo). A
plugin-local ``~/.hermes/plugins/promptworkshop/config.yaml`` is NOT a
documented surface — falling through to it would work today but stops
working the moment Hermes consolidates plugin state, which they have
already signalled they want to do.

We read once at first access and cache. If the section is missing or
malformed, every field falls back to a safe default so the plugin keeps
running (in ``off`` mode) instead of crashing the agent on a bad config.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from threading import Lock
from typing import Any, Dict, List

logger = logging.getLogger("promptworkshop.config")

DEFAULT_BASE_URL = "https://www.promptworkshop.io"
DEFAULT_TIMEOUT_S = 20.0
DEFAULT_SMART_KEYWORDS = (
    "refactor",
    "implement",
    "migrate",
    "audit",
    "build",
    "redesign",
    "plan",
    "spec",
    "architecture",
)
DEFAULT_SMART_MIN_LENGTH = 50
DEFAULT_MODE = "off"
VALID_MODES = {"off", "always", "smart"}


@dataclass
class PromptWorkshopConfig:
    """Resolved config for one plugin run. Build via ``load()``."""

    mode: str = DEFAULT_MODE
    base_url: str = DEFAULT_BASE_URL
    timeout_s: float = DEFAULT_TIMEOUT_S
    smart_min_length: int = DEFAULT_SMART_MIN_LENGTH
    smart_keywords: List[str] = field(default_factory=lambda: list(DEFAULT_SMART_KEYWORDS))
    badge: str = "🥊 "
    # Hard-cap the size of a single message we'll route. The route
    # endpoint accepts up to 50_000 chars; we reject anything bigger
    # locally so a pathological message (a pasted PDF dump, a 200kB
    # spec) never blows past the rate limit or burns provider tokens.
    max_route_chars: int = 50_000
    # Allow operators to override the env-var name. Useful when running
    # multiple PromptWorkshop accounts in the same Hermes install (rare).
    api_key_env: str = "PROMPTWORKSHOP_API_KEY"


# Short-TTL config cache. The original implementation cached for the
# whole plugin lifetime, which made `--mode smart → --mode always`
# config edits ineffective until the user restarted Hermes — even
# though the install.sh + README both promised the opposite. A 5s
# TTL gives near-immediate config takeover (the next inbound message
# after the edit) while still avoiding a yaml-parse on every dispatch
# in the always-mode hot path.
#
# The TTL is intentionally short (not seconds-of-minutes) because the
# Hermes plugin runs on the user's own machine — they're not pumping
# millions of requests, just stitching together a few-second TTL
# costs essentially nothing. If a future bench shows otherwise, raise
# it and add an explicit `reset_cache()` for the installer to call
# post-config-write.

CONFIG_CACHE_TTL_S = 5.0

_cached: PromptWorkshopConfig | None = None
_cached_at: float = 0.0
_lock = Lock()


def load(force: bool = False) -> PromptWorkshopConfig:
    """Read the plugin's section from ``~/.hermes/config.yaml``.

    Caches for ``CONFIG_CACHE_TTL_S`` seconds. Pass ``force=True`` to
    bypass the cache (used by tests + the installer's verify step).
    """
    import time

    global _cached, _cached_at
    now = time.monotonic()
    if _cached is not None and not force and (now - _cached_at) < CONFIG_CACHE_TTL_S:
        return _cached
    with _lock:
        now = time.monotonic()
        if _cached is not None and not force and (now - _cached_at) < CONFIG_CACHE_TTL_S:
            return _cached
        section = _read_promptworkshop_section()
        _cached = _build_config(section)
        _cached_at = now
        return _cached


def reset_cache() -> None:
    """Force the next ``load()`` to re-read config from disk. Useful
    for tests + installer-side verification that a config write took."""
    global _cached, _cached_at
    with _lock:
        _cached = None
        _cached_at = 0.0


def _read_promptworkshop_section() -> Dict[str, Any]:
    try:
        # Import lazily so a Hermes install missing this module (older
        # builds, vendored copies) does not break plugin load — we just
        # fall through to env-var defaults.
        from hermes_cli.config import load_config  # type: ignore
    except Exception as exc:  # pragma: no cover — env-dependent
        logger.debug("hermes_cli.config not importable: %s", exc)
        return {}
    try:
        cfg = load_config()
    except Exception as exc:
        logger.debug("hermes_cli.config.load_config() failed: %s", exc)
        return {}
    if not isinstance(cfg, dict):
        return {}
    section = cfg.get("promptworkshop")
    if isinstance(section, dict):
        return section
    return {}


def _build_config(section: Dict[str, Any]) -> PromptWorkshopConfig:
    mode = section.get("mode", DEFAULT_MODE)
    if mode is False:
        # YAML 1.1 parses unquoted `mode: off` as boolean False.
        mode = "off"
    if not isinstance(mode, str) or mode.lower() not in VALID_MODES:
        logger.warning(
            "promptworkshop.mode=%r is not one of %s; falling back to %r",
            mode,
            sorted(VALID_MODES),
            DEFAULT_MODE,
        )
        mode = DEFAULT_MODE
    else:
        mode = mode.lower()

    base_url = (
        os.environ.get("PROMPTWORKSHOP_API_BASE_URL")
        or section.get("base_url", DEFAULT_BASE_URL)
    )
    if not isinstance(base_url, str) or not base_url.strip():
        base_url = DEFAULT_BASE_URL
    base_url = base_url.rstrip("/")

    timeout_env = os.environ.get("PROMPTWORKSHOP_HERMES_TIMEOUT_S")
    timeout_s: float
    if timeout_env:
        try:
            timeout_s = float(timeout_env)
        except ValueError:
            logger.warning(
                "PROMPTWORKSHOP_HERMES_TIMEOUT_S=%r is not a number; using default %ss",
                timeout_env,
                DEFAULT_TIMEOUT_S,
            )
            timeout_s = DEFAULT_TIMEOUT_S
    else:
        try:
            timeout_s = float(section.get("timeout_s", DEFAULT_TIMEOUT_S))
        except (TypeError, ValueError):
            timeout_s = DEFAULT_TIMEOUT_S
    if timeout_s <= 0:
        timeout_s = DEFAULT_TIMEOUT_S

    raw_keywords = section.get("smart_keywords", DEFAULT_SMART_KEYWORDS)
    if isinstance(raw_keywords, str):
        # Comma-separated string is a common ergonomic mistake.
        smart_keywords = [s.strip().lower() for s in raw_keywords.split(",") if s.strip()]
    elif isinstance(raw_keywords, (list, tuple)):
        smart_keywords = [str(s).strip().lower() for s in raw_keywords if str(s).strip()]
    else:
        smart_keywords = list(DEFAULT_SMART_KEYWORDS)

    smart_min_length = section.get("smart_min_length", DEFAULT_SMART_MIN_LENGTH)
    try:
        smart_min_length = int(smart_min_length)
    except (TypeError, ValueError):
        smart_min_length = DEFAULT_SMART_MIN_LENGTH
    if smart_min_length < 1:
        smart_min_length = DEFAULT_SMART_MIN_LENGTH

    badge = section.get("badge", "🥊 ")
    if not isinstance(badge, str):
        badge = "🥊 "

    # The api_key_env override lets operators point the plugin at a
    # different env var (rare, e.g. multi-account setups). Validating
    # the format defends against a hostile config that sets
    # `api_key_env: PATH` — without this guard, the plugin would read
    # the user's PATH and ship it as a Bearer token to PromptWorkshop.
    # Real env var names are uppercase letters/digits/underscores,
    # starting with a letter or underscore. We reject anything else
    # and fall back to the default. Adversarial round-3 fix.
    import re as _re

    raw_api_key_env = section.get("api_key_env", "PROMPTWORKSHOP_API_KEY")
    api_key_env = "PROMPTWORKSHOP_API_KEY"
    if isinstance(raw_api_key_env, str) and raw_api_key_env:
        if _re.fullmatch(r"[A-Z_][A-Z0-9_]{0,127}", raw_api_key_env):
            api_key_env = raw_api_key_env
        else:
            logger.warning(
                "promptworkshop.api_key_env=%r does not match POSIX env-var "
                "naming (^[A-Z_][A-Z0-9_]{0,127}$); falling back to "
                "PROMPTWORKSHOP_API_KEY. Use the env-var NAME, not a path.",
                raw_api_key_env,
            )

    return PromptWorkshopConfig(
        mode=mode,
        base_url=base_url,
        timeout_s=timeout_s,
        smart_min_length=smart_min_length,
        smart_keywords=smart_keywords,
        badge=badge,
        api_key_env=api_key_env,
    )


def api_key(config: PromptWorkshopConfig) -> str | None:
    """Resolve the PAT from the env. NEVER logged."""
    names = (config.api_key_env, "PROMPTWORKSHOP_API_KEY")
    seen: set[str] = set()
    for name in names:
        if not name or name in seen:
            continue
        seen.add(name)
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None
