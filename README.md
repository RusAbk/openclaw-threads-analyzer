# Threads Analyzer — OpenClaw Skill

Analyze Threads profiles, understand what content works, and get AI-powered recommendations for your next posts.

## Features

- **Profile Analysis** — Fetch and analyze any Threads profile
- **Engagement Metrics** — Likes, replies, reposts per post
- **Content Categorization** — Questions, opinions, informational, personal, promo
- **Keyword Extraction** — Most used words and themes
- **Trend Analysis** — What's working in the niche
- **Topic Suggestions** — AI-generated thread topics and theses
- **Content Strategy** — Personalized recommendations based on data

## Requirements

- Python 3.10-3.12 recommended
- Instagram account (for Threads API authentication)

## Installation

```bash
git clone https://github.com/<your-username>/openclaw-threads-analyzer.git
cd openclaw-threads-analyzer
python3 -m pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Instagram credentials
```

## Usage

### Analyze a profile

```bash
python3 src/profile_analyzer.py username
```

### Get content recommendations

```bash
python3 src/topic_generator.py username
```

### Get topic-specific outline

```bash
python3 src/topic_generator.py username "your topic here"
```

## How it works

1. Authenticates via Instagram credentials (cached for 24h)
2. Fetches profile data, threads, and engagement metrics
3. Analyzes content patterns, keywords, and categories
4. Generates personalized recommendations and topic suggestions
5. Saves all data as JSON for further AI analysis

## Data

All analysis data is saved to `data/` directory:
- `profile_<username>_<timestamp>.json` — Raw profile + threads data
- `analysis_<username>_<timestamp>.json` — Keywords, categories, suggestions

## Disclaimer

Uses unofficial Threads API. May break if Threads changes their backend. Use at your own risk.
