"""Section 3.3.4 — Is there any process ensuring quality and anonymisation of training data?"""

from __future__ import annotations


def run(ctx: dict) -> str:
    return ctx.get("_retraining", "").strip()
