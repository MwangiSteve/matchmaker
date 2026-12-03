"""Shared helpers for Ceracs growth agents.

These agents help Ceracs Technologies (a home-services marketplace in Nairobi)
grow. They are plain Python scripts: run them by hand, or on a schedule (cron)
so they work on their own. Each agent can run in --dry-run mode with no API key,
so you can see what it does before spending anything.

The "thinking" is done by Claude via the Anthropic API. To run for real you need
an Anthropic API key (https://console.anthropic.com) in the ANTHROPIC_API_KEY
environment variable, or sign in once with `ant auth login`.
"""
from __future__ import annotations

import csv
import os
import sys
from dataclasses import dataclass, field

MODEL = "claude-opus-5-5"

# One place to describe Ceracs to every agent, so messages stay on-brand.
CERAS_CONTEXT = """\
Ceracs Technologies runs a marketplace in Nairobi, Kenya that connects customers
with trusted, vetted local service professionals ("fundis"): plumbers, electricians,
cleaners, painters, carpenters, appliance repair and movers. Customers post a job and
get matched to the best-rated, fastest-responding pros nearby. Ceracs handles the
matching; the business pays nothing to be listed as a lead source.
Tone: warm, direct, professional Kenyan English. Prices in KES. Keep it short.
"""


@dataclass
class Lead:
    company: str
    segment: str = ""
    area: str = ""
    phone: str = ""
    email: str = ""
    website: str = ""
    pitch: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def contact_label(self) -> str:
        return self.phone or self.email or self.website or "no contact"


def load_leads(path: str) -> list[Lead]:
    """Read leads from the CSV the research step produced (headers are flexible)."""
    def pick(row, *names):
        for n in names:
            for k, v in row.items():
                if k and k.strip().lower().startswith(n):
                    return (v or "").strip()
        return ""

    leads = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            company = pick(row, "company", "name")
            if not company:
                continue
            leads.append(Lead(
                company=company,
                segment=pick(row, "segment"),
                area=pick(row, "area"),
                phone=pick(row, "phone"),
                email=pick(row, "email"),
                website=pick(row, "website"),
                pitch=pick(row, "pitch"),
            ))
    return leads


def get_client():
    """Anthropic client, or None if no credentials are available (stay in dry-run)."""
    try:
        import anthropic
    except ImportError:
        sys.exit("The anthropic package is not installed. Run: pip install anthropic")
    try:
        return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile
    except Exception:
        return None


def ask_claude(client, system: str, user: str, max_tokens: int = 1200) -> str:
    """One Claude call with adaptive thinking. Returns the text, or raises on API error."""
    import anthropic
    try:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            system=system,
            messages=[{"role": "user", "content": user}],
        )
    except anthropic.APIStatusError as e:  # surface a clear reason to the caller
        raise RuntimeError(f"Claude API error ({e.status_code}): {e.message}") from e
    return "".join(b.text for b in resp.content if b.type == "text").strip()
