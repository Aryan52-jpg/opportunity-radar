# Opportunity Radar

A bot that hunts for AI internships, entry-level jobs, research positions and fellowships every morning, scores each one against **your** profile with Claude, and sends you a ranked Excel sheet with only the new ones.

It looks in places most students don't check: the job boards of 50+ AI companies directly, the monthly Hacker News *Who is hiring?* thread, and targeted web searches for openings that never reach LinkedIn.

```
 Greenhouse ─┐
 Lever ──────┤                                                ┌─ Excel report
 Ashby ──────┼─> keyword filter ─> skip already seen ─> Claude ─┼─ email
 HN hiring ──┤      (free)             (free)          scores  └─ GitHub run summary
 Web search ─┘                                          0-10
```

## What you get

A daily `opportunities-YYYY-MM-DD.xlsx` with:

| Score | Title | Org | Location | Why it fits | Deadline | Posted | Source | Link | Alumni search |
|---|---|---|---|---|---|---|---|---|---|
| 9 | ML Research Intern | Sarvam AI | Bengaluru | Student research role on Indic LLMs; asks for PyTorch, which you have. | | 2026-11-28 | ashby | Open | Find alumni |

- **Score** is Claude's 0-10 judgment of fit for you (level, role, location, skills).
- **Why it fits** is one sentence you can act on, including the main blocker if there is one.
- **Alumni search** opens a LinkedIn people search for "*company* + *your college*" so you can message one or two people yourself. The bot never scrapes LinkedIn or collects personal contact details.

## Quick start (local)

```bash
git clone https://github.com/Aryan52-jpg/opportunity-radar.git
cd opportunity-radar
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # add your keys
# edit config/profile.yaml  # who you are, what you want

python -m radar.main --no-email      # report lands in output/
```

Useful flags:

| Flag | What it does |
|---|---|
| `--no-llm` | Skip Claude and use rough keyword scoring (free, for testing) |
| `--no-email` | Don't send email |
| `--sources ats,hn` | Pick sources: `ats` (company boards), `hn`, `web` |
| `--all` | Include items already reported on earlier runs |
| `--limit 100` | Max items sent to Claude per run (default 300) |
| `--model claude-sonnet-5-5` | Use a different Claude model (default `claude-opus-5-5`) |

## Run it every day for free (GitHub Actions)

The workflow in `.github/workflows/daily.yml` runs at **7:00 AM IST** daily. Add these in **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Required | Notes |
|---|---|---|
| `ANTHROPIC_API_KEY` | yes | From [console.anthropic.com](https://console.anthropic.com) |
| `TAVILY_API_KEY` | for web search | Free tier at [tavily.com](https://tavily.com) |
| `SMTP_USER` | for email | Your Gmail address |
| `SMTP_PASSWORD` | for email | A Gmail [App Password](https://myaccount.google.com/apppasswords), not your normal password |
| `MAIL_TO` | for email | Where to send the report |
| `RADAR_PROFILE` | optional | Paste your full `profile.yaml` here to keep your details out of this public repo |

Then go to **Actions → Daily radar → Run workflow** to test it once.

Without email set up, each run's Excel file is still downloadable from the run page. On a public repo, though, anyone can download those files, so set up email or `RADAR_PROFILE` if that matters to you.

## Customising

- **`config/profile.yaml`**: your roles, skills, year, locations, plus the free keyword filter and `min_score`.
- **`config/companies.yaml`**: companies to watch. Add any company whose careers page is on `greenhouse.io`, `lever.co` or `ashbyhq.com`; the slug is the part of the URL after the domain.
- **`config/searches.yaml`**: web search queries. `site:` searches against job-board domains find openings at companies you didn't know to watch.

## Cost

| Part | Cost |
|---|---|
| Company boards, HN | Free (public APIs) |
| Tavily search | Free tier (1,000 searches/month) covers 10 queries a day |
| Claude scoring | After the first run, typically 20-80 new items a day, scored 20 per request at low effort. Expect a few cents a day; switch to `--model claude-sonnet-5-5` or `claude-haiku-5-5` to cut it further |
| GitHub Actions | Free for public repos |

## How it works

| File | Job |
|---|---|
| `radar/sources/ats.py` | Reads Greenhouse, Lever and Ashby public job feeds |
| `radar/sources/hn.py` | Pulls AI-related, India/remote/intern-friendly posts from the latest HN *Who is hiring?* thread |
| `radar/sources/web.py` | Runs your Tavily searches for the past week |
| `radar/prefilter.py` | Free keyword filter on title and location, so Claude only sees plausible items |
| `radar/store.py` | Remembers what was already reported (kept in the Actions cache between runs) |
| `radar/scorer.py` | Claude scores each item 0-10 with a reason, using structured JSON output |
| `radar/report.py` | Builds the Excel file and Markdown summary |
| `radar/mailer.py` | Sends the email |

## Roadmap

- [x] **v1**: company boards + HN + web search → Claude scoring → Excel → email, daily on GitHub Actions
- [ ] **v2**: arXiv (new papers + authors in your area), GitHub "good first issue" from AI repos, program deadline tracking (GSoC, MATS, pre-docs)
- [ ] **v3**: small dashboard, plus a drafted cold email for each top opportunity for you to review and send

## A note on outreach

Use the bot to find openings and publicly listed professional contacts (paper authors, professors' university pages, maintainers' public GitHub profiles), then reach out one-to-one with something you've built. Don't add scraping of personal phone numbers or LinkedIn profiles: it violates LinkedIn's terms, runs into India's DPDP Act, and mass messages don't get replies anyway.

## License

MIT
