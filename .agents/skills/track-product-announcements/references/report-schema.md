# Report JSON Schema

The renderer accepts one JSON object.

## Top-Level Fields

```json
{
  "title": "Major Technology Product Announcements",
  "subtitle": "High-impact launches and platform changes",
  "generated_at": "2026-06-09T14:30:00-04:00",
  "period_start": "2026-05-10",
  "period_end": "2026-06-09",
  "executive_summary": "Two or three concise paragraphs are allowed.",
  "methodology": "How sources were scanned, filtered, and verified.",
  "sources_checked": 27,
  "companies_requested": ["AWS", "Google"],
  "no_major_updates": ["Example Company"],
  "announcements": []
}
```

Use ISO 8601 dates. `generated_at`, `period_start`, `period_end`, and `announcements` are required.

## Announcement Fields

```json
{
  "company": "Example",
  "headline": "Example launches a major platform",
  "announcement_date": "2026-06-01",
  "significance_score": 10,
  "significance_label": "Major",
  "status": "Generally available",
  "category": "Developer platform",
  "summary": "A short factual summary.",
  "details": [
    "Major capability one",
    "Major capability two"
  ],
  "why_it_matters": "Practical and strategic significance.",
  "implications": [
    "Likely implication, clearly phrased as analysis",
    "Migration, architecture, cost, or competitive impact"
  ],
  "availability": "Who can access it, where, and when.",
  "pricing": "Known pricing or 'Not disclosed'.",
  "limitations": [
    "Preview limits, region limits, compatibility constraints, or unknowns"
  ],
  "primary_source": {
    "title": "Official announcement",
    "url": "https://example.com/news/launch"
  },
  "supporting_sources": [
    {
      "title": "Official documentation",
      "url": "https://docs.example.com/product",
      "publisher": "Example",
      "source_type": "official documentation"
    }
  ],
  "confidence": "high",
  "tags": ["AI", "Agents"]
}
```

## Requirements

- Keep `significance_score` between 0 and 12.
- Use `high`, `medium`, or `low` for `confidence`.
- Use an empty list for unknown optional lists.
- Use factual language in `summary` and `details`.
- Prefix uncertain implications with language such as "This may," "This suggests," or "Likely."
- Include one canonical `primary_source` for every announcement.
- Include official documentation and independent analysis in `supporting_sources` when useful.
