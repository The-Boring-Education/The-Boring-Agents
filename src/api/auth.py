"""
Service-to-service authentication for The Boring Agents API.

Every generation and session route spends LLM credits or changes stored work,
so callers must present the shared ``AGENTS_API_KEY`` in the
``x-agents-api-key`` header. TBE-Web's admin-only ``/agents-proxy`` adds it;
browsers never see the key.
"""

import hmac
import logging
from typing import Optional

from fastapi import Header, HTTPException, status

from src.core.config import config

logger = logging.getLogger(__name__)

API_KEY_HEADER = "x-agents-api-key"


def require_api_key(
    x_agents_api_key: Optional[str] = Header(default=None, alias=API_KEY_HEADER),
) -> None:
    """Reject requests without the configured API key.

    Fails closed: when no key is configured the API refuses traffic, except in
    the ``local`` environment where a developer runs it on their own machine.
    """
    expected = config.agents_api_key
    if not expected:
        if config.environment == "local":
            return
        logger.error("AGENTS_API_KEY is not configured; refusing request")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agents API key is not configured",
        )

    if not x_agents_api_key or not hmac.compare_digest(
        x_agents_api_key.encode(), expected.encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
