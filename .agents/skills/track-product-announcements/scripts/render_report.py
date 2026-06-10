#!/usr/bin/env python3
"""Render researched product announcements as a standalone HTML briefing."""

from __future__ import annotations

import argparse
import html
import json
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse


SKILL_DIR = Path(__file__).resolve().parent.parent
CSS_PATH = SKILL_DIR / "assets" / "report.css"
JS_PATH = SKILL_DIR / "assets" / "report.js"
CONFIDENCE_VALUES = {"high", "medium", "low"}
DEFAULT_OUTPUT_DIRECTORY = Path.home() / "Documents" / "product announcements"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"Input not found: {path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}")


def validate_url(value: object, field: str) -> None:
    parsed = urlparse(str(value))
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise SystemExit(f"{field} must be an HTTP(S) URL")


def validate_iso_date(value: object, field: str) -> None:
    try:
        date.fromisoformat(str(value))
    except ValueError:
        raise SystemExit(f"{field} must use YYYY-MM-DD")


def validate_report(report: dict) -> None:
    for field in ("generated_at", "period_start", "period_end", "announcements"):
        if field not in report:
            raise SystemExit(f"Missing required field: {field}")
    try:
        datetime.fromisoformat(str(report["generated_at"]).replace("Z", "+00:00"))
    except ValueError:
        raise SystemExit("generated_at must be an ISO 8601 datetime")
    validate_iso_date(report["period_start"], "period_start")
    validate_iso_date(report["period_end"], "period_end")
    if report["period_start"] > report["period_end"]:
        raise SystemExit("period_start must not be after period_end")
    if not isinstance(report["announcements"], list):
        raise SystemExit("announcements must be a list")

    required_item_fields = {
        "company",
        "headline",
        "announcement_date",
        "summary",
        "why_it_matters",
        "primary_source",
    }
    for index, item in enumerate(report["announcements"]):
        missing = sorted(required_item_fields - item.keys())
        if missing:
            raise SystemExit(
                f"announcements[{index}] is missing: {', '.join(missing)}"
            )
        validate_iso_date(
            item["announcement_date"], f"announcements[{index}].announcement_date"
        )
        score = item.get("significance_score", 0)
        if not isinstance(score, int) or not 0 <= score <= 12:
            raise SystemExit(
                f"announcements[{index}].significance_score must be 0-12"
            )
        confidence = item.get("confidence", "medium")
        if confidence not in CONFIDENCE_VALUES:
            raise SystemExit(
                f"announcements[{index}].confidence must be high, medium, or low"
            )
        primary = item["primary_source"]
        if not isinstance(primary, dict) or not primary.get("title"):
            raise SystemExit(
                f"announcements[{index}].primary_source needs title and url"
            )
        validate_url(primary.get("url"), f"announcements[{index}].primary_source.url")
        for source_index, source in enumerate(item.get("supporting_sources", [])):
            validate_url(
                source.get("url"),
                f"announcements[{index}].supporting_sources[{source_index}].url",
            )


def default_output_path(report: dict) -> Path:
    generated_at = datetime.fromisoformat(
        str(report["generated_at"]).replace("Z", "+00:00")
    )
    timestamp = generated_at.strftime("%Y-%m-%d_%H%M%S")
    coverage = f"{report['period_start']}_to_{report['period_end']}"
    filename = f"{timestamp}_product-announcements_{coverage}.html"
    candidate = DEFAULT_OUTPUT_DIRECTORY / filename
    sequence = 2
    while candidate.exists():
        candidate = DEFAULT_OUTPUT_DIRECTORY / (
            f"{timestamp}_product-announcements_{coverage}_{sequence}.html"
        )
        sequence += 1
    return candidate


def paragraphs(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    return "\n".join(
        f"<p>{esc(paragraph.strip())}</p>"
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    )


def list_html(items: object, css_class: str = "") -> str:
    if not isinstance(items, list) or not items:
        return ""
    class_attr = f' class="{esc(css_class)}"' if css_class else ""
    return (
        f"<ul{class_attr}>"
        + "".join(f"<li>{esc(item)}</li>" for item in items)
        + "</ul>"
    )


def source_link(source: dict, primary: bool = False) -> str:
    label = source.get("title", "Source")
    publisher = source.get("publisher")
    source_type = source.get("source_type")
    meta = " | ".join(str(part) for part in (publisher, source_type) if part)
    meta_html = f"<span>{esc(meta)}</span>" if meta else ""
    primary_class = " source-link--primary" if primary else ""
    return (
        f'<a class="source-link{primary_class}" href="{esc(source["url"])}" '
        f'target="_blank" rel="noreferrer">'
        f"<strong>{esc(label)}</strong>{meta_html}"
        '<span aria-hidden="true">&nearr;</span></a>'
    )


def detail_block(title: str, content: str, css_class: str = "") -> str:
    if not content:
        return ""
    class_attr = f" detail-block {css_class}".strip()
    return (
        f'<section class="{esc(class_attr)}">'
        f"<h4>{esc(title)}</h4>{content}</section>"
    )


def render_card(item: dict, index: int) -> str:
    company = str(item["company"])
    category = str(item.get("category", "Product update"))
    score = int(item.get("significance_score", 0))
    confidence = str(item.get("confidence", "medium"))
    tags = item.get("tags", [])
    details = list_html(item.get("details"))
    implications = list_html(item.get("implications"))
    limitations = list_html(item.get("limitations"))
    supporting = "".join(
        source_link(source) for source in item.get("supporting_sources", [])
    )
    tags_html = "".join(f"<span>{esc(tag)}</span>" for tag in tags)
    status = item.get("status", "Status not specified")
    significance_label = item.get("significance_label", "Major")
    item_id = f"announcement-{index + 1}"

    return f"""
    <article class="announcement-card" id="{item_id}"
      data-company="{esc(company.lower())}"
      data-category="{esc(category.lower())}"
      data-search="{esc((company + ' ' + item['headline'] + ' ' + category + ' ' + ' '.join(map(str, tags))).lower())}">
      <div class="card-accent" aria-hidden="true"></div>
      <header class="card-header">
        <div class="eyebrow">
          <span class="company">{esc(company)}</span>
          <span>{esc(item["announcement_date"])}</span>
          <span>{esc(category)}</span>
        </div>
        <h3>{esc(item["headline"])}</h3>
        <div class="badges">
          <span class="badge badge--score">{esc(significance_label)} - {score}/12</span>
          <span class="badge">{esc(status)}</span>
          <span class="badge badge--{esc(confidence)}">{esc(confidence.title())} confidence</span>
        </div>
      </header>
      <div class="card-summary">{paragraphs(item["summary"])}</div>
      <div class="card-grid">
        {detail_block("What changed", details)}
        {detail_block("Why it matters", paragraphs(item["why_it_matters"]), "detail-block--impact")}
        {detail_block("Implications", implications)}
        {detail_block("Availability", paragraphs(item.get("availability", "Not specified")))}
        {detail_block("Pricing", paragraphs(item.get("pricing", "Not disclosed")))}
        {detail_block("Limits and unknowns", limitations)}
      </div>
      <footer class="card-footer">
        <div class="tags">{tags_html}</div>
        <div class="sources">
          {source_link(item["primary_source"], primary=True)}
          {supporting}
        </div>
      </footer>
    </article>
    """


def render_report(report: dict, css: str, javascript: str) -> str:
    announcements = sorted(
        report["announcements"],
        key=lambda item: (
            int(item.get("significance_score", 0)),
            str(item.get("announcement_date", "")),
        ),
        reverse=True,
    )
    companies = sorted({str(item["company"]) for item in announcements})
    categories = sorted(
        {str(item.get("category", "Product update")) for item in announcements}
    )
    cards = "".join(render_card(item, index) for index, item in enumerate(announcements))
    company_options = "".join(
        f'<option value="{esc(company.lower())}">{esc(company)}</option>'
        for company in companies
    )
    category_options = "".join(
        f'<option value="{esc(category.lower())}">{esc(category)}</option>'
        for category in categories
    )
    no_updates = list_html(report.get("no_major_updates"), "no-updates-list")
    no_updates_section = (
        '<section class="no-updates"><h2>No qualifying major updates</h2>'
        "<p>These companies were checked but had no announcement meeting the "
        "significance threshold in this period.</p>"
        f"{no_updates}</section>"
        if no_updates
        else ""
    )
    requested_count = len(report.get("companies_requested", companies))
    checked_count = report.get("sources_checked", "Not recorded")
    title = report.get("title", "Major Technology Product Announcements")
    subtitle = report.get(
        "subtitle", "High-impact launches and platform changes"
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>{esc(title)}</title>
  <style>{css}</style>
</head>
<body>
  <a class="skip-link" href="#announcements">Skip to announcements</a>
  <header class="hero">
    <div class="hero__inner">
      <p class="kicker">Product intelligence briefing</p>
      <h1>{esc(title)}</h1>
      <p class="subtitle">{esc(subtitle)}</p>
      <div class="date-range">
        <span>Coverage: <strong>{esc(report["period_start"])}</strong> to <strong>{esc(report["period_end"])}</strong></span>
        <span>Analyzed: <strong>{esc(report["generated_at"])}</strong></span>
      </div>
      <div class="metrics" aria-label="Report metrics">
        <div><strong>{len(announcements)}</strong><span>major updates</span></div>
        <div><strong>{requested_count}</strong><span>companies tracked</span></div>
        <div><strong>{esc(checked_count)}</strong><span>official sources checked</span></div>
      </div>
    </div>
  </header>

  <main>
    <section class="summary-panel" aria-labelledby="summary-title">
      <div>
        <p class="section-label">Executive readout</p>
        <h2 id="summary-title">What matters now</h2>
      </div>
      <div class="summary-copy">{paragraphs(report.get("executive_summary", "No executive summary provided."))}</div>
    </section>

    <section class="method-panel">
      <details>
        <summary>Methodology and selection criteria</summary>
        <div>{paragraphs(report.get("methodology", "Not provided."))}</div>
      </details>
    </section>

    <section class="controls" aria-label="Filter announcements">
      <label>
        <span>Search</span>
        <input id="search-input" type="search" placeholder="Product, company, capability...">
      </label>
      <label>
        <span>Company</span>
        <select id="company-filter">
          <option value="">All companies</option>
          {company_options}
        </select>
      </label>
      <label>
        <span>Category</span>
        <select id="category-filter">
          <option value="">All categories</option>
          {category_options}
        </select>
      </label>
      <button id="reset-filters" type="button">Reset</button>
      <p id="result-count" aria-live="polite"></p>
    </section>

    <section id="announcements" class="announcements" aria-labelledby="announcements-title">
      <div class="section-heading">
        <p class="section-label">Ranked by impact and recency</p>
        <h2 id="announcements-title">Major announcements</h2>
      </div>
      <div class="card-list">{cards}</div>
      <div id="empty-state" class="empty-state" hidden>No announcements match these filters.</div>
    </section>

    {no_updates_section}
  </main>

  <footer class="page-footer">
    <p>Generated from researched source data. Follow linked primary sources before making production or purchasing decisions.</p>
  </footer>
  <script>{javascript}</script>
</body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Report JSON file")
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "Output HTML path. Defaults to a date-prefixed file in "
            "~/Documents/product announcements/."
        ),
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    report = load_json(args.input)
    validate_report(report)
    css = CSS_PATH.read_text(encoding="utf-8")
    javascript = JS_PATH.read_text(encoding="utf-8")
    output = render_report(report, css, javascript)
    output_path = args.output.expanduser() if args.output else default_output_path(report)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    print(f"Rendered {len(report['announcements'])} announcements to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
