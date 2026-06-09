#!/usr/bin/env python3
"""Maintain the official product-announcement source registry."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY = SKILL_DIR / "references" / "source-registry.json"
DEFAULT_MARKDOWN = SKILL_DIR / "references" / "sources.md"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KINDS = {
    "product-news",
    "newsroom",
    "changelog",
    "release-notes",
    "research-and-model-news",
}


def today() -> str:
    return dt.date.today().isoformat()


def load_registry(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"Registry not found: {path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}")


def save_registry(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def valid_domain(hostname: str, domains: list[str]) -> bool:
    host = hostname.lower().rstrip(".")
    return any(host == domain or host.endswith(f".{domain}") for domain in domains)


def validate_registry(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")

    try:
        dt.date.fromisoformat(data.get("last_verified", ""))
    except ValueError:
        errors.append("last_verified must be an ISO date")

    companies = data.get("companies")
    if not isinstance(companies, list):
        return errors + ["companies must be a list"]

    company_ids: set[str] = set()
    for index, company in enumerate(companies):
        prefix = f"companies[{index}]"
        company_id = company.get("id", "")
        if not ID_RE.fullmatch(company_id):
            errors.append(f"{prefix}.id must be lowercase hyphen-case")
        if company_id in company_ids:
            errors.append(f"duplicate company id: {company_id}")
        company_ids.add(company_id)

        if not company.get("name"):
            errors.append(f"{prefix}.name is required")
        if not company.get("scope"):
            errors.append(f"{prefix}.scope is required")

        domains = company.get("official_domains")
        if not isinstance(domains, list) or not domains:
            errors.append(f"{prefix}.official_domains must be a non-empty list")
            domains = []
        normalized_domains = [str(domain).lower().rstrip(".") for domain in domains]

        sources = company.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{prefix}.sources must be a non-empty list")
            continue

        source_ids: set[str] = set()
        priority_one = False
        for source_index, source in enumerate(sources):
            source_prefix = f"{prefix}.sources[{source_index}]"
            source_id = source.get("id", "")
            if not ID_RE.fullmatch(source_id):
                errors.append(f"{source_prefix}.id must be lowercase hyphen-case")
            if source_id in source_ids:
                errors.append(f"duplicate source id for {company_id}: {source_id}")
            source_ids.add(source_id)

            if not source.get("name"):
                errors.append(f"{source_prefix}.name is required")
            if source.get("kind") not in KINDS:
                errors.append(
                    f"{source_prefix}.kind must be one of {', '.join(sorted(KINDS))}"
                )
            if source.get("priority") not in (1, 2):
                errors.append(f"{source_prefix}.priority must be 1 or 2")
            if source.get("priority") == 1:
                priority_one = True

            for url_key in ("url", "feed_url"):
                url = source.get(url_key)
                if not url and url_key == "feed_url":
                    continue
                parsed = urlparse(str(url))
                if parsed.scheme != "https" or not parsed.hostname:
                    errors.append(f"{source_prefix}.{url_key} must be an HTTPS URL")
                elif normalized_domains and not valid_domain(
                    parsed.hostname, normalized_domains
                ):
                    errors.append(
                        f"{source_prefix}.{url_key} host {parsed.hostname} is not "
                        f"listed in official_domains"
                    )

        if not priority_one:
            errors.append(f"{prefix} must contain at least one priority-1 source")

    return errors


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug:
        raise SystemExit(f"Cannot create an id from: {value!r}")
    return slug


def parse_domains(value: str) -> list[str]:
    domains = [part.strip().lower().rstrip(".") for part in value.split(",")]
    return [domain for domain in domains if domain]


def parse_source_spec(spec: str) -> dict:
    parts = [part.strip() for part in spec.split("|")]
    if len(parts) != 4:
        raise SystemExit(
            "--source must be 'Name|https://url|kind|priority', "
            f"received: {spec!r}"
        )
    name, url, kind, priority_text = parts
    try:
        priority = int(priority_text)
    except ValueError:
        raise SystemExit(f"Invalid source priority: {priority_text!r}")
    return {
        "id": slugify(name),
        "name": name,
        "url": url,
        "kind": kind,
        "priority": priority,
        "notes": "",
    }


def find_company(data: dict, company_id: str) -> dict:
    for company in data["companies"]:
        if company["id"] == company_id:
            return company
    raise SystemExit(f"Unknown company id: {company_id}")


def render_markdown(data: dict) -> str:
    lines = [
        "# Official Product Update Sources",
        "",
        f"Last verified: {data['last_verified']}",
        "",
        "Priority 1 pages are primary discovery sources. Priority 2 pages are "
        "high-volume changelogs or release notes used for discovery and verification.",
        "",
    ]
    for company in sorted(data["companies"], key=lambda item: item["name"].lower()):
        lines.extend(
            [
                f"## {company['name']}",
                "",
                company["scope"],
                "",
            ]
        )
        for source in sorted(
            company["sources"], key=lambda item: (item["priority"], item["name"])
        ):
            lines.append(
                f"- [P{source['priority']}] [{source['name']}]({source['url']}) "
                f"({source['kind']})"
            )
            if source.get("feed_url"):
                lines.append(f"  Feed: {source['feed_url']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def regenerate_markdown(data: dict, markdown_path: Path) -> None:
    markdown_path.write_text(render_markdown(data), encoding="utf-8")


def validate_or_exit(data: dict) -> None:
    errors = validate_registry(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


def command_list(data: dict, _args: argparse.Namespace) -> None:
    for company in sorted(data["companies"], key=lambda item: item["name"].lower()):
        print(f"{company['id']}: {company['name']}")
        for source in sorted(
            company["sources"], key=lambda item: (item["priority"], item["name"])
        ):
            print(f"  P{source['priority']} {source['kind']}: {source['url']}")


def command_validate(data: dict, _args: argparse.Namespace) -> None:
    validate_or_exit(data)
    print(
        f"Registry is valid: {len(data['companies'])} companies, "
        f"{sum(len(item['sources']) for item in data['companies'])} sources"
    )


def command_add_company(data: dict, args: argparse.Namespace) -> None:
    if any(company["id"] == args.id for company in data["companies"]):
        raise SystemExit(f"Company already exists: {args.id}")
    company = {
        "id": args.id,
        "name": args.name,
        "scope": args.scope,
        "official_domains": parse_domains(args.domains),
        "sources": [parse_source_spec(spec) for spec in args.source],
    }
    data["companies"].append(company)
    data["companies"].sort(key=lambda item: item["name"].lower())
    data["last_verified"] = args.verified


def command_remove_company(data: dict, args: argparse.Namespace) -> None:
    original_count = len(data["companies"])
    data["companies"] = [
        company for company in data["companies"] if company["id"] != args.id
    ]
    if len(data["companies"]) == original_count:
        raise SystemExit(f"Unknown company id: {args.id}")
    data["last_verified"] = args.verified


def command_add_source(data: dict, args: argparse.Namespace) -> None:
    company = find_company(data, args.company)
    source = parse_source_spec(args.source)
    if any(item["id"] == source["id"] for item in company["sources"]):
        raise SystemExit(
            f"Source already exists for {args.company}: {source['id']}"
        )
    if args.feed_url:
        source["feed_url"] = args.feed_url
    if args.notes:
        source["notes"] = args.notes
    company["sources"].append(source)
    data["last_verified"] = args.verified


def command_remove_source(data: dict, args: argparse.Namespace) -> None:
    company = find_company(data, args.company)
    original_count = len(company["sources"])
    company["sources"] = [
        source for source in company["sources"] if source["id"] != args.source_id
    ]
    if len(company["sources"]) == original_count:
        raise SystemExit(
            f"Unknown source id for {args.company}: {args.source_id}"
        )
    data["last_verified"] = args.verified


def command_update_source(data: dict, args: argparse.Namespace) -> None:
    company = find_company(data, args.company)
    source = next(
        (item for item in company["sources"] if item["id"] == args.source_id),
        None,
    )
    if source is None:
        raise SystemExit(
            f"Unknown source id for {args.company}: {args.source_id}"
        )
    for field in ("name", "url", "feed_url", "kind", "priority", "notes"):
        value = getattr(args, field)
        if value is not None:
            source[field] = value
    data["last_verified"] = args.verified


def add_verified_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--verified",
        default=today(),
        help="ISO verification date; defaults to the runtime's current date",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--markdown", type=Path, default=DEFAULT_MARKDOWN)
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="List companies and sources")
    list_parser.set_defaults(handler=command_list, writes=False)

    validate_parser = subparsers.add_parser("validate", help="Validate the registry")
    validate_parser.set_defaults(handler=command_validate, writes=False)

    add_company = subparsers.add_parser("add-company", help="Add a tracked company")
    add_company.add_argument("--id", required=True)
    add_company.add_argument("--name", required=True)
    add_company.add_argument("--scope", required=True)
    add_company.add_argument("--domains", required=True)
    add_company.add_argument("--source", action="append", required=True)
    add_verified_argument(add_company)
    add_company.set_defaults(handler=command_add_company, writes=True)

    remove_company = subparsers.add_parser(
        "remove-company", help="Remove a tracked company"
    )
    remove_company.add_argument("--id", required=True)
    add_verified_argument(remove_company)
    remove_company.set_defaults(handler=command_remove_company, writes=True)

    add_source = subparsers.add_parser(
        "add-source", help="Add an official source to a company"
    )
    add_source.add_argument("--company", required=True)
    add_source.add_argument("--source", required=True)
    add_source.add_argument("--feed-url")
    add_source.add_argument("--notes")
    add_verified_argument(add_source)
    add_source.set_defaults(handler=command_add_source, writes=True)

    remove_source = subparsers.add_parser(
        "remove-source", help="Remove a source from a company"
    )
    remove_source.add_argument("--company", required=True)
    remove_source.add_argument("--source-id", required=True)
    add_verified_argument(remove_source)
    remove_source.set_defaults(handler=command_remove_source, writes=True)

    update_source = subparsers.add_parser(
        "update-source", help="Update an existing official source"
    )
    update_source.add_argument("--company", required=True)
    update_source.add_argument("--source-id", required=True)
    update_source.add_argument("--name")
    update_source.add_argument("--url")
    update_source.add_argument("--feed-url")
    update_source.add_argument("--kind", choices=sorted(KINDS))
    update_source.add_argument("--priority", type=int, choices=(1, 2))
    update_source.add_argument("--notes")
    add_verified_argument(update_source)
    update_source.set_defaults(handler=command_update_source, writes=True)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if hasattr(args, "id") and not ID_RE.fullmatch(args.id):
        parser.error("--id must use lowercase letters, digits, and hyphens")

    data = load_registry(args.registry)
    args.handler(data, args)

    if args.writes:
        validate_or_exit(data)
        save_registry(args.registry, data)
        regenerate_markdown(data, args.markdown)
        print(f"Updated {args.registry}")
        print(f"Updated {args.markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
