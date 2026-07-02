---
name: track-product-announcements
description: Research major product releases, platform updates, model launches, and strategic technology announcements from a maintained set of official company sources, then produce a sourced, readable HTML briefing. Use when Codex needs to monitor recent news from AWS, Google, Microsoft AI, Microsoft Azure, GitHub, Vercel, Databricks, Palantir Foundry, LangChain, OpenAI, Anthropic, Cloudflare, or a user-maintained company list; compare a date range; find only consequential changes; add or remove tracked companies; update official source links; or turn release research into a polished web report.
---

# Track Product Announcements

Research high-impact technology announcements from official sources, verify the details, and render a standalone HTML briefing. Treat routine changelog entries as discovery signals, not automatic report items.

## Start Here

1. Determine the current date from the runtime or a date tool. Never rely on model memory for "today."
2. Resolve the requested date range. State exact dates in the report.
3. Read `references/source-registry.json`.
4. Read `references/significance-rubric.md`.
5. If the company list changes, update the registry before researching.
6. Browse official sources, shortlist candidates, verify major items, create report JSON, and render HTML to the required output directory below.

Default to the current calendar day when the user gives no date range. Do not invent activity for a company with no qualifying announcements.

## Maintain Sources

Use `scripts/manage_sources.py` instead of manually editing the registry when practical.

```bash
python3 scripts/manage_sources.py list
python3 scripts/manage_sources.py validate
python3 scripts/manage_sources.py remove-company --id vercel
python3 scripts/manage_sources.py update-source \
  --company google \
  --source-id google-deepmind-blog \
  --url "https://deepmind.google/blog/"
python3 scripts/manage_sources.py add-company \
  --id example \
  --name "Example" \
  --scope "Developer platform and AI products" \
  --domains example.com,docs.example.com \
  --source "Example product news|https://example.com/news|product-news|1"
```

For a new company:

1. Search the web for official product news, announcement, release-note, changelog, newsroom, or developer-update pages.
2. Confirm ownership from the company's official site and redirects.
3. Add at least one high-signal announcement source. Add a changelog or release-note source only when useful for discovery or technical verification.
4. Prefer stable category/index pages over individual articles.
5. Set `last_verified` to the actual current date.
6. Run `validate` and regenerate `references/sources.md`.

Do not add unofficial aggregators to the registry. Independent reporting belongs in an individual announcement's supporting sources.

## Research Workflow

### 1. Discover Candidates

Open priority-1 sources first. Use priority-2 release notes and changelogs to find technical details or items the announcement page missed.

Collect candidate title, URL, company, publication date, release status, and a one-sentence description. Keep only candidates inside the requested date range unless an older announcement is necessary context.

Respect robots directives, site terms, authentication boundaries, and reasonable request rates. Do not bypass access controls.

### 2. Filter for Significance

Apply `references/significance-rubric.md`. Include an item only when it:

- scores at least 7 out of 12; or
- is clearly a new flagship product/model, broad general-availability launch, major platform capability, material pricing/business-model change, acquisition, or strategic partnership with direct product impact.

Exclude routine region expansion, patch releases, small UI changes, narrow connector additions, maintenance releases, minor model availability changes, and promotional/customer-story content unless they materially alter adoption or capability.

Deduplicate event-wide announcement clusters. Prefer one comprehensive item with linked sub-features over many repetitive cards.

### 3. Verify and Research

For every included item:

1. Open the canonical official announcement.
2. Verify the exact publication date, availability, audience, status, pricing, limits, migration requirements, and named capabilities.
3. Follow official documentation links for implementation details.
4. Search for independent reporting or analysis when it adds market context, comparison, controversy, or adoption implications.
5. Distinguish sourced fact from analysis. Use cautious language for inferred implications.
6. Record unknown or undisclosed details explicitly instead of guessing.

Use at least one official source per item. Use two sources for consequential or ambiguous claims when possible.

### 4. Build Report Data

Read `references/report-schema.md` and create a UTF-8 JSON file matching the documented structure. Keep summaries concise but make the `details`, `why_it_matters`, `availability`, `limitations`, and source fields comprehensive.

Rank items by significance score, then recency. Add companies with no qualifying update to `no_major_updates`.

### 5. Render HTML

The final HTML report must always be written to `~/Documents/product announcements/`.

Run the renderer without `--output` so it uses that directory:

```bash
python3 scripts/render_report.py report.json
```

The renderer creates:

```text
~/Documents/product announcements/YYYY-MM-DD_HHMMSS_product-announcements_PERIOD-START_to_PERIOD-END.html
```

The generated timestamp appears first so reports sort chronologically by filename. Repeated runs with the same timestamp receive `_2`, `_3`, and later suffixes instead of overwriting an existing report.

Do not pass `--output` or save the final HTML in the workspace, a temporary directory, or any other location unless the user explicitly requests a different output path. If writing to `~/Documents/product announcements/` requires filesystem approval, request it instead of changing the destination.

The renderer creates a responsive, accessible, print-friendly standalone document with navigation, filters, source links, confidence labels, and readable announcement cards.

When an installed frontend/UI skill is available, use it to refine the generated page when the user asks for custom visual treatment. Preserve the report schema, semantic headings, citations, responsive behavior, and accessible contrast. Do not replace substantive research with visual decoration.

## Quality Bar

- Put the exact analysis date and coverage window near the title.
- Lead with an executive summary and the highest-impact developments.
- Link every report item to its canonical official announcement.
- Separate release facts, practical impact, and analyst inference.
- Explain who can use the offering now and what remains preview-only.
- Mention meaningful pricing, platform, security, compatibility, or migration effects.
- Keep prose scannable. Prefer short paragraphs and flat bullet lists.
- Never present a source page's current ordering as proof of publication date.
- Never claim the scan is exhaustive when pages were inaccessible.

## Bundled Resources

- `references/source-registry.json`: machine-readable tracked companies and official sources.
- `references/sources.md`: human-readable source directory generated from the registry.
- `references/significance-rubric.md`: inclusion and ranking rules.
- `references/report-schema.md`: JSON contract for the HTML renderer.
- `references/example-report.json`: synthetic renderer input for testing and adaptation.
- `scripts/manage_sources.py`: add, update, remove, list, validate, and document tracked sources.
- `scripts/render_report.py`: render report JSON as standalone HTML.
- `assets/report.css` and `assets/report.js`: visual and interaction layer used by the renderer.
