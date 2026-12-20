"""
PromptWorkshop plugin for Hermes — entry point.

Hermes calls ``register(ctx)`` at plugin load time. ``ctx`` is the
PluginContext object (its methods documented at
https://hermes-agent.nousresearch.com/docs/user-guide/features/plugins).
The methods we use:

  ctx.register_tool(name, toolset, schema, handler, ...)
      → adds a tool the agent's LLM can invoke. We expose
        ``promptworkshop_route`` for on-demand hardening.

  ctx.register_hook(event_name, callback)
      → registers a hook handler. We attach to ``pre_gateway_dispatch``
        for the always/smart auto-rewrite path. The handler signature
        is ``(event, gateway, session_store, **kwargs)`` per the
        hooks docs.

The plugin is intentionally minimal — no slash commands, no dashboard
tab, no CLI verbs. Configuration lives in ``~/.hermes/config.yaml``
under a ``promptworkshop:`` section (the shared-config pattern bundled
Hermes plugins use; see plugins/image_gen/openai/__init__.py).
"""

from __future__ import annotations

import logging

from .config import load as load_config
from .hooks import pre_gateway_dispatch
from .tools import PROMPTWORKSHOP_ROUTE_SCHEMA, handle_promptworkshop_route

logger = logging.getLogger("promptworkshop.plugin")


def register(ctx) -> None:
    """Hermes plugin entry point. Called once at startup."""
    # Touch the config so any malformed user setup surfaces in the
    # plugin-load logs instead of on the first inbound message.
    config = load_config()
    logger.info("promptworkshop plugin loaded, mode=%s, base_url=%s", config.mode, config.base_url)

    ctx.register_tool(
        name="promptworkshop_route",
        toolset="promptworkshop",
        schema=PROMPTWORKSHOP_ROUTE_SCHEMA,
        handler=handle_promptworkshop_route,
        emoji="🥊",
    )

    ctx.register_hook("pre_gateway_dispatch", pre_gateway_dispatch)
