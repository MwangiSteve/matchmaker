"""Outreach-writer agent: drafts a short WhatsApp/SMS opener for each company lead.

    # see what it would do, no API key needed:
    python agents/outreach_writer.py leads.csv --dry-run

    # real drafts written by Claude (needs ANTHROPIC_API_KEY or `ant auth login`):
    python agents/outreach_writer.py leads.csv -o leads_with_messages.csv

Output: a copy of the leads CSV with a `whatsapp_message` column added.
You read each message, tweak if needed, and send it yourself. The agent never
sends anything — no one gets messaged without you pressing send.

To make it run on its own, schedule it (e.g. cron) against a leads file your
lead-finder keeps updating. See agents/README.md.
"""
from __future__ import annotations

import argparse
import csv
import sys

from common import CERAS_CONTEXT, ask_claude, get_client, load_leads

SYSTEM = CERAS_CONTEXT + """
You write first-contact WhatsApp messages from a Ceracs representative to a BUSINESS
(e.g. a property manager or serviced-apartment operator) that could use Ceracs to get
vetted fundis for their buildings. Rules:
- 2-4 short sentences, under 55 words. No emoji spam (one is fine).
- Greet by company name, say who you are, the one clear benefit for THEM, one soft ask.
- Sound like a real Kenyan professional, not a marketing blast. No fake urgency.
- Never invent facts about the company or promise prices.
Return ONLY the message text, nothing else."""


def template_message(lead) -> str:
    """Deterministic fallback used in --dry-run (no API call)."""
    where = f" around {lead.area}" if lead.area else ""
    return (
        f"Hi {lead.company}, this is Ceracs Technologies. We connect property teams"
        f"{where} with vetted, fast-responding fundis — plumbers, electricians, "
        f"cleaners and more — for tenant repairs and turnovers. Could I share how it "
        f"works, no cost to you?"
    )


def draft_for(client, lead) -> str:
    details = (
        f"Company: {lead.company}\nSegment: {lead.segment or 'unknown'}\n"
        f"Area: {lead.area or 'Nairobi'}\nWhy they're a fit: {lead.pitch or 'needs reliable fundis'}"
    )
    return ask_claude(client, SYSTEM, f"Write the opener for this lead:\n{details}", max_tokens=400)


def main() -> None:
    ap = argparse.ArgumentParser(description="Draft WhatsApp openers for company leads.")
    ap.add_argument("leads_csv", help="CSV of leads (from the research step)")
    ap.add_argument("-o", "--out", help="output CSV (default: <input>_with_messages.csv)")
    ap.add_argument("--dry-run", action="store_true", help="use templates, no API calls")
    ap.add_argument("--limit", type=int, default=0, help="only process the first N leads")
    args = ap.parse_args()

    leads = load_leads(args.leads_csv)
    if args.limit:
        leads = leads[: args.limit]
    if not leads:
        sys.exit("No leads found in that CSV.")

    client = None
    if not args.dry_run:
        client = get_client()
        if client is None:
            print("No Anthropic credentials found — falling back to --dry-run templates.\n"
                  "Set ANTHROPIC_API_KEY or run `ant auth login` for Claude-written drafts.",
                  file=sys.stderr)

    out_path = args.out or args.leads_csv.rsplit(".", 1)[0] + "_with_messages.csv"
    rows = []
    for i, lead in enumerate(leads, 1):
        try:
            msg = template_message(lead) if client is None else draft_for(client, lead)
        except RuntimeError as e:
            print(f"  {lead.company}: {e}", file=sys.stderr)
            msg = template_message(lead)
        rows.append({
            "company": lead.company, "segment": lead.segment, "area": lead.area,
            "phone": lead.phone, "email": lead.email, "whatsapp_message": msg,
        })
        print(f"[{i}/{len(leads)}] {lead.company}\n    {msg}\n")

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} messages to {out_path}")
    print("Review each one, then send from your own WhatsApp/SMS. The agent sends nothing.")


if __name__ == "__main__":
    main()
