# Threads Analyzer — OpenClaw Skill

Analyze Threads profiles, posts, engagement patterns, and generate content recommendations.

## When to use

Use this skill when the user asks to:
- Analyze a Threads profile (their own or someone else's)
- Understand what content works best for a specific user
- Get topic suggestions and thread theses
- Analyze trends in a specific niche
- Get content strategy recommendations

## Prerequisites

- Python 3.10-3.12 recommended
- `threads-api` and dependencies installed (`python3 -m pip install -r requirements.txt`)
- Instagram credentials (for Threads API authentication)
- `.env` file with `INSTAGRAM_USERNAME` and `INSTAGRAM_PASSWORD`

## Setup

1. Install dependencies:
   ```bash
   cd ~/.openclaw/skills/openclaw-threads-analyzer && python3 -m pip install -r requirements.txt
   ```

2. Create `.env` file:
   ```bash
   cp .env.example .env
   # Edit .env with your Instagram credentials
   ```

## Commands

### Analyze a profile

```bash
python3 src/profile_analyzer.py <username>
```

Fetches profile info, threads, and engagement metrics. Saves raw data to `data/`.

### Get content recommendations

```bash
python3 src/topic_generator.py <username> [topic]
```

Analyzes content patterns, extracts keywords, categorizes posts, and generates:
- Content strategy recommendations
- Topic suggestions
- Thread theses
- Detailed outline (if topic specified)

## Workflow

### 1. Profile Analysis

Run profile analyzer to get:
- Profile metadata (bio, followers, etc.)
- Recent threads with engagement metrics
- Top performing posts
- Content pattern analysis (post length, categories)

### 2. Content Recommendations

Run topic generator to get:
- Keyword analysis
- Content category distribution
- Personalized recommendations
- Suggested thread topics/theses
- Detailed outline for specific topic

### 3. AI Analysis (agent step)

After running the scripts, read the generated JSON files and provide:
- **Niche identification**: What is this account about? What themes dominate?
- **Best performing content**: What type of posts get most engagement? Why?
- **Audience insights**: What does the engagement pattern suggest about the audience?
- **Content gaps**: What's missing? What could be explored?
- **Actionable recommendations**: Specific next steps for content strategy
- **Topic + theses**: If asked, suggest a topic and 3-5 thread theses

## Data format

Profile analysis output (`data/profile_<username>_<timestamp>.json`):
```json
{
  "profile": { ... },
  "threads": [
    {
      "text": "post text",
      "like_count": 42,
      "reply_count": 7,
      "repost_count": 3,
      "timestamp": "2026-05-19T12:00:00"
    }
  ],
  "analyzed_at": "2026-05-19T12:00:00"
}
```

Topic analysis output (`data/analysis_<username>_<timestamp>.json`):
```json
{
  "keywords": [["word", 15], ...],
  "categories": {"question": 5, "opinion": 12, ...},
  "suggestions": [["title", "text"], ...],
  "theses": ["thesis 1", "thesis 2", ...]
}
```

## Notes

- Authentication uses Instagram credentials (Threads is owned by Meta)
- Token is cached in `data/.token` to reduce login attempts
- Rate limits apply — don't make too many requests in short time
- Only public profiles can be analyzed without following
- The unofficial API may break if Threads changes their backend

## File locations

- Skill directory: `~/.openclaw/skills/openclaw-threads-analyzer/`
- Data output: `~/.openclaw/skills/openclaw-threads-analyzer/data/`
- Token cache: `~/.openclaw/skills/openclaw-threads-analyzer/data/.token`
- Credentials: `~/.openclaw/skills/openclaw-threads-analyzer/.env`
