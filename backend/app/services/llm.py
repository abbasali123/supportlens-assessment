from __future__ import annotations

import time
from typing import Final
import logging
import re

from openai import OpenAI

from app.config import get_settings
from app.models import TraceCategory

settings = get_settings()
logger = logging.getLogger(__name__)

CATEGORIES: Final[list[str]] = [
    TraceCategory.billing.value,
    TraceCategory.refund.value,
    TraceCategory.account_access.value,
    TraceCategory.cancellation.value,
    TraceCategory.general_inquiry.value,
]


class LLMService:
    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self._health_cache_until = 0.0
        self._health_cache: tuple[str, str, float | None] = ("not_configured", "API key missing; fallback mode enabled", None)

    @staticmethod
    def _safe_error(exc: Exception) -> str:
        text = str(exc)
        text = re.sub(r"sk-[A-Za-z0-9_-]+", "sk-REDACTED", text)
        return text[:240]

    def generate_support_response(self, user_message: str) -> tuple[str, int]:
        def fallback_response(elapsed_ms: int) -> tuple[str, int]:
            fallback = (
                "Thanks for contacting SupportLens support. I can help with billing, refunds, account access, "
                "or cancellations. Please share your account email and any relevant invoice or error details so "
                "I can guide you quickly."
            )
            return fallback, max(60, elapsed_ms)

        if not self.client:
            start = time.perf_counter()
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return fallback_response(elapsed_ms)

        system_prompt = (
            "You are a concise, professional customer support agent for a SaaS billing platform. "
            "Answer clearly, propose next steps, and avoid making up policy details."
        )
        start = time.perf_counter()
        try:
            completion = self.client.chat.completions.create(
                model=settings.llm_model,
                temperature=0.2,
                max_tokens=220,
                timeout=settings.llm_timeout_seconds,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
            )
            response = completion.choices[0].message.content or "I can help with that. Could you share a bit more detail?"
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.warning(
                "LLM chat failed; using fallback response",
                extra={
                    "event": "llm_chat_fallback",
                    "llm_status": "failed",
                    "error": self._safe_error(exc),
                },
            )
            return fallback_response(elapsed_ms)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return response.strip(), max(1, elapsed_ms)

    def classify_trace(self, user_message: str, bot_response: str) -> TraceCategory:
        if not self.client:
            return TraceCategory.general_inquiry

        prompt = f"""
Classify the following support interaction into exactly one category.

Valid categories:
- Billing
- Refund
- Account Access
- Cancellation
- General Inquiry

Rules:
1) Return exactly one category label and nothing else.
2) Prioritize the customer's primary intent in the user message.
3) If multiple intents exist, choose the most action-oriented final goal using this tie-break order:
   Cancellation > Refund > Account Access > Billing > General Inquiry.
4) Use bot response only as supporting context.
5) Never invent a new category.

User message:
{user_message}

Bot response:
{bot_response}
""".strip()

        try:
            completion = self.client.chat.completions.create(
                model=settings.llm_model,
                temperature=0,
                max_tokens=12,
                timeout=settings.llm_timeout_seconds,
                messages=[
                    {"role": "system", "content": "You are a strict classifier."},
                    {"role": "user", "content": prompt},
                ],
            )
        except Exception as exc:
            logger.warning(
                "LLM classification failed; defaulting to General Inquiry",
                extra={
                    "event": "llm_classification_fallback",
                    "llm_status": "failed",
                    "error": self._safe_error(exc),
                },
            )
            return TraceCategory.general_inquiry

        raw = (completion.choices[0].message.content or "").strip()
        if raw not in CATEGORIES:
            logger.warning(
                "LLM returned unexpected category; defaulting to General Inquiry",
                extra={
                    "event": "llm_unexpected_category",
                    "llm_status": "invalid_category",
                    "category": raw or "empty",
                    "error": "classifier_output_out_of_spec",
                },
            )
            return TraceCategory.general_inquiry
        return TraceCategory(raw)

    def probe_provider(self) -> tuple[str, str, float | None]:
        now = time.monotonic()
        if now < self._health_cache_until:
            return self._health_cache

        if not self.client:
            self._health_cache = ("not_configured", "API key missing; fallback mode enabled", None)
            self._health_cache_until = now + 30
            return self._health_cache

        started = time.perf_counter()
        try:
            self.client.with_options(timeout=min(5, settings.llm_timeout_seconds)).models.list()
            latency = round((time.perf_counter() - started) * 1000, 2)
            self._health_cache = ("reachable", "provider API reachable", latency)
        except Exception as exc:
            latency = round((time.perf_counter() - started) * 1000, 2)
            self._health_cache = ("unreachable", "provider request failed", latency)
            logger.warning(
                "LLM provider probe failed",
                extra={
                    "event": "llm_probe_failure",
                    "llm_status": "unreachable",
                    "error": self._safe_error(exc),
                },
            )
        self._health_cache_until = now + 30
        return self._health_cache


llm_service = LLMService()
