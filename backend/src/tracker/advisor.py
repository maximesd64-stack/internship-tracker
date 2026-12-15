"""Optional application advice written by Claude, grounded in the matching result."""

from __future__ import annotations

from typing import Any

import anthropic

from tracker.models import MatchResult

SYSTEM_PROMPT = """You help a student tailor an internship application.
You receive their CV, a job offer and an automatic skills comparison.

Write in French, in at most 150 words:
1. the two strengths to put forward, each tied to something in the CV;
2. how to address the most important missing skill honestly;
3. one opening sentence for the cover letter.

Never invent experience that is not in the CV."""


class ClaudeAdvisor:
    def __init__(
        self, client: Any | None = None, model: str = "claude-opus-5-5", effort: str = "medium"
    ) -> None:
        # The zero-argument client reads ANTHROPIC_API_KEY or an `ant auth login` profile.
        self.client = client if client is not None else anthropic.Anthropic()
        self.model = model
        self.effort = effort

    def advise(self, cv_text: str, offer_text: str, result: MatchResult) -> str:
        prompt = (
            f"<cv>\n{cv_text}\n</cv>\n\n<offer>\n{offer_text}\n</offer>\n\n"
            f"<comparison>score: {result.score}/100\nmatched: {', '.join(result.matched)}\n"
            f"missing: {', '.join(result.missing)}</comparison>"
        )
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            output_config={"effort": self.effort},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            return "Le modèle a refusé de répondre à cette demande."
        return "".join(b.text for b in response.content if b.type == "text").strip()
