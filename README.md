# LiveLead Radar

LiveLead Radar is a local Python + Streamlit MVP for finding livestreams and online events with potential customer opportunities, ranking them, and generating professional value-first interaction suggestions.

It is designed for an Information Service Sales / Business Middleman model. The tool helps identify events, companies, speakers, communities, and possible lead opportunities, then suggests useful comments and follow-up messages.

## What It Does

- Searches YouTube livestream/event results when `YOUTUBE_API_KEY` is available.
- Searches Google Events through SerpAPI when `SERPAPI_API_KEY` is available.
- Falls back to mock/sample data when API keys are not configured.
- Supports manual LinkedIn URL input without scraping LinkedIn.
- Supports fully manual event entry.
- Classifies events by industry, sub-industry, target audience, and status.
- Scores lead quality from 0 to 100.
- Assigns priority:
  - A: 80-100
  - B: 60-79
  - C: 40-59
  - D: below 40
- Generates pre-event comments, live comments, post-event comments, follow-up DMs, and next actions.
- Generates a lead-generation angle, status-specific interaction strategy, and a multi-platform interaction plan.
- Uses Gemini AI, when `GEMINI_API_KEY` is available, to reason more deeply about customer presence, best channels, search queries, and interaction strategy.
- Includes an **Ask Gemini** advisor section that answers questions about current results, such as which livestreams may attract headhunters and how to interact without spamming.
- Filters out low-view livestreams when **Require high view/audience signal** is enabled. YouTube results use public current viewers or view count; non-YouTube events need strong scale signals such as large, global, summit, conference, festival, or a well-known event format.
- Supports broad discovery: choose **Any / No limit** and let the keyword define the industry or target customer group.
- Exports a multi-platform template for LinkedIn, Facebook, X/Twitter, Instagram, TikTok, YouTube, Pinterest, Threads, Forum, Discord, Website, and Email follow-up.
- Exports results to Excel with one formatted `Livestream Database` sheet.

## Compliance Note

This MVP does not automate LinkedIn scraping. LinkedIn support is manual-only: paste a LinkedIn post or event URL, add any details you want analyzed, and the app stores/analyzes that manually provided information.

## Project Structure

```text
livelead-radar/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── core/
│   ├── __init__.py
│   ├── scorer.py
│   ├── classifier.py
│   ├── interaction_generator.py
│   └── exporter.py
├── crawlers/
│   ├── __init__.py
│   ├── youtube_crawler.py
│   ├── serpapi_events_crawler.py
│   └── manual_input.py
├── data/
│   ├── sample_events.csv
│   └── output/
└── templates/
    └── comment_templates.py
```

## Setup

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\activate
```

Install requirements:

```powershell
pip install -r requirements.txt
```

Copy the environment example:

```powershell
copy .env.example .env
```

Optional: add API keys to `.env`.

```text
YOUTUBE_API_KEY=your_youtube_api_key
SERPAPI_API_KEY=your_serpapi_api_key
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash-lite
```

Run the app:

```powershell
streamlit run app.py
```

## How To Use

1. Choose an industry in the sidebar.
2. Enter a keyword such as `nonprofit fundraising livestream` or `RWA tokenization summit`.
3. Choose a platform:
   - YouTube
   - SerpAPI/Google Events
   - Manual LinkedIn URL
   - Manual Entry
4. Click **Search**.
5. Review ranked results, lead scores, priorities, suggested comments, and follow-up DMs.
6. If Gemini is enabled, review the AI-enhanced lead reasoning and interaction plan.
7. Use **Ask Gemini** to ask questions such as which livestreams may contain headhunters or how to interact to generate leads.
8. Click **Export to Excel** to generate a workbook in `data/output/`.

For the changed assignment, start with questions such as:

```text
AI headhunt livestream 2026
marketing livestream lead generation 2026
recruiting webinar talent acquisition live
creator commerce livestream brands 2026
```

Use **Only events today/live or upcoming** when you want current opportunities. Turn it off only when you want to study past livestream recordings and post-event follow-up angles.

Use **Require high view/audience signal** to avoid low-view livestreams. The default minimum YouTube threshold is 500 viewers/views, and you can raise it when you only want larger opportunities.

If Gemini shows `429 TooManyRequests`, the API key has hit a rate limit or quota. Reduce **Gemini-analyzed top results** to 1-2, wait a few minutes, or use a higher-quota key. If Gemini shows `503 ServiceUnavailable`, the Gemini service is temporarily overloaded; retry later.

## Excel Export

The main exported workbook includes one sheet:

- Livestream Database

The Livestream Database sheet includes basic priority coloring:

- A = green
- B = yellow
- C = orange
- D = red
