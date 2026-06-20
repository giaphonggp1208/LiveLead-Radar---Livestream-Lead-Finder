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
- Exports results to Excel with formatted sheets.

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
6. Click **Export to Excel** to generate a workbook in `data/output/`.

## Excel Export

The exported workbook includes:

- Dashboard
- Livestream Database
- Comment Templates
- Lead CRM
- Weekly Report

The Livestream Database and Lead CRM sheets include basic priority coloring:

- A = green
- B = yellow
- C = orange
- D = red

