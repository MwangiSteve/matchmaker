# Ceracs growth agents

Small programs that help **Ceracs Technologies** grow in Kenya. Each one does a
focused growth job, thinks with Claude, and leaves the final send/decision to a
human. They can run by hand, or on a schedule so they work on their own.

## The honest setup

An agent that runs **by itself** needs three things you own:

1. **Somewhere to run** — a cheap server, or a scheduler (cron, a GitHub Action, a Render cron job).
2. **An Anthropic API key** — so the agent can think with Claude. Get one at
   https://console.anthropic.com, then `export ANTHROPIC_API_KEY=...` (or `ant auth login` once).
3. **For some agents, extra keys** — web-search/Places for finding leads, an SMS/WhatsApp
   provider (e.g. Africa's Talking) if you ever want sending automated (not built yet, on purpose).

Every agent has a `--dry-run` mode that works with **no key**, so you can try it for free first.

## Agents

| Agent | What it does | Status | Needs |
|---|---|---|---|
| `outreach_writer.py` | Drafts a WhatsApp/SMS opener for each company lead | **Working** | Anthropic key (or dry-run) |
| `lead_finder.py` | Pulls new companies from public sources into your leads sheet | Planned | Anthropic + web/Places key |
| `onboarding_helper.py` | Answers a new fundi's questions, helps them sign up | Planned | Anthropic key |
| `followup.py` | Flags leads/pros to follow up and drafts the nudge | Planned | Anthropic key + DB access |

## Run it

```bash
pip install -r ../requirements.txt        # includes anthropic
python agents/outreach_writer.py leads.csv --dry-run      # free, uses templates
python agents/outreach_writer.py leads.csv -o out.csv     # real drafts (needs key)
```

`leads.csv` is the file from the lead-research step (company, segment, area, phone, email, pitch…).

## Make it run on its own

Example: redraft messages every morning at 8am for the latest leads file.

```cron
0 8 * * *  cd /path/to/matchmaker && ANTHROPIC_API_KEY=sk-ant-... \
           python agents/outreach_writer.py data/leads.csv -o data/leads_with_messages.csv
```

The safe rule: **agents draft, humans send.** Nothing reaches a real person without you
pressing send. If you later want true auto-send, add it deliberately, with opt-outs and
rate limits, to respect Kenya's Data Protection Act.
