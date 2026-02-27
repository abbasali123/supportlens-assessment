from __future__ import annotations

import time
from typing import Final

from openai import OpenAI

from app.config import get_settings
from app.models import TraceCategory

settings = get_settings()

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

    def generate_support_response(self, user_message: str) -> tuple[str, int]:
        if not self.client:
            start = time.perf_counter()
            fallback = (
                "Thanks for contacting SupportLens support. I can help with billing, refunds, account access, "
                "or cancellations. Please share your account email and any relevant invoice or error details so "
                "I can guide you quickly."
            )
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return fallback, max(60, elapsed_ms)

        system_prompt = (
            "You are a concise, professional customer support agent for a SaaS billing platform. "
            "Answer clearly, propose next steps, and avoid making up policy details."
        )
        start = time.perf_counter()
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

        raw = (completion.choices[0].message.content or "").strip()
        if raw not in CATEGORIES:
            return TraceCategory.general_inquiry
        return TraceCategory(raw)


llm_service = LLMService()
