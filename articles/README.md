# Articles

Editorial articles live here as one JSON file per article:

```json
{"slug": "kebab-case-slug", "title": "...", "date": "YYYY-MM-DD",
 "excerpt": "1-2 sentences", "sources": ["https://..."],
 "body_html": "<p>...</p>"}
```

`build.py` renders the /articles/ index and one page per article
automatically. The queue of planned articles is in the goal
workspace: `~/workspace/goals/tornadowire-automated-tornado-tracker-site/hidden_files/articles-queue.md`.

Rules (spec section 7): facts only from official sources (NWS, SPC,
NCEI, Ready.gov/FEMA, NOAA); casualty figures only as the official
record states them; every article lists its sources.
