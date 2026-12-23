from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from .adapters.ashby import AshbyPublicAdapter
from .adapters.greenhouse import GreenhouseAdapter
from .adapters.lever import LeverAdapter
from .adapters.remotive import RemotiveAdapter
from .dedupe import dedupe_jobs
from .models import CandidateProfile, Job, MatchResult
from .policy.guard import PolicyGuard
from .report import write_csv, write_html, write_json
from .scoring.matcher import score_job
from .storage.db import Database
from .truth import validate_generated_text
from .verification import verify_job


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _resolve_path(raw: str, base_dir: Path) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p
    if p.exists():
        return p
    return base_dir / p


def load_yaml(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_profile(path: str | Path) -> CandidateProfile:
    raw = load_yaml(path)
    cand = raw.get("candidate", {})
    exp = raw.get("experience", {})
    prefs = raw.get("preferences", {})
    links = raw.get("links", {})

    grouped_targets = sum(
        [v for v in prefs.get("target_role_groups", {}).values() if isinstance(v, list)],
        [],
    )
    flat_targets = prefs.get("target_roles", []) if isinstance(prefs.get("target_roles"), list) else []
    target_roles = list(dict.fromkeys([*flat_targets, *grouped_targets]))

    return CandidateProfile(
        name=cand.get("name", ""),
        email=cand.get("email", ""),
        phone=cand.get("phone", ""),
        country=cand.get("country", ""),
        city=cand.get("city", ""),
        timezone=cand.get("timezone", "Asia/Karachi"),
        linkedin=cand.get("linkedin") or links.get("linkedin", ""),
        headline=cand.get("headline", ""),
        total_years=exp.get("total_years", 0),
        seniority=exp.get("seniority", ""),
        roles=[x.get("title", x) if isinstance(x, dict) else x for x in exp.get("roles", [])],
        skills=raw.get("skills", {}),
        target_roles=target_roles,
        excluded_roles=prefs.get("excluded_roles", []),
        countries_allowed=prefs.get("countries_allowed", ["WORLDWIDE_REMOTE"]),
        remote_only=prefs.get("remote_only", True),
        salary_min=prefs.get("salary_min"),
        currencies=prefs.get("currencies", ["USD", "EUR", "GBP"]),
        employment_types=prefs.get("employment_types", ["full_time", "contract"]),
    )


def process_jobs(
    profile: CandidateProfile,
    jobs: list[Job],
    settings: dict,
    *,
    aggregate_db: bool = True,
    run_label: str = "discovery",
) -> tuple[list[Job], list[tuple[Job, MatchResult]]]:
    verified_batch = dedupe_jobs([verify_job(j) for j in jobs])
    search_cfg = settings.get("search", {})

    with Database(settings["storage"]["sqlite_path"]) as db:
        db.upsert_jobs(verified_batch)
        db.event("discovery_run", f"{run_label}: upserted {len(verified_batch)} jobs")

        pool = dedupe_jobs(db.list_jobs()) if aggregate_db else verified_batch
        all_pairs = [(j, score_job(profile, j, search_cfg=search_cfg)) for j in pool]
        db.save_matches([m for _, m in all_pairs])

    pairs = [
        (j, m)
        for j, m in all_pairs
        if m.priority != "reject" and j.verification_status != "rejected"
    ]
    pairs.sort(key=lambda x: x[1].score, reverse=True)

    top_n = int(settings["report"]["top_n"])
    write_csv(pairs, settings["report"]["csv_path"])
    write_html(pairs[:top_n], settings["report"]["html_path"])
    write_json(pairs[:top_n], settings["report"]["json_path"])
    return verified_batch, pairs


def _discover_source(
    source: str,
    token: str,
    guard: PolicyGuard,
    *,
    search: str | None = None,
) -> list[Job]:
    decision = guard.decide(source, "discover")
    if not decision.allowed:
        raise PermissionError(f"PolicyGuard blocked discovery for '{source}': {decision.reason}")
    if source == "greenhouse":
        with GreenhouseAdapter(token) as adapter:
            return adapter.list_jobs()
    if source == "ashby":
        with AshbyPublicAdapter(token) as adapter:
            return adapter.list_jobs()
    if source == "lever":
        with LeverAdapter(token) as adapter:
            return adapter.list_jobs()
    if source == "remotive":
        with RemotiveAdapter(category=token or None, search=search or None) as adapter:
            return adapter.list_jobs()
    raise ValueError(f"Unsupported discovery source: {source}")


def _print_summary(batch_count: int, pairs: list[tuple[Job, MatchResult]]) -> None:
    high_count = sum(m.priority in {"high", "exceptional"} for _, m in pairs)
    try:
        from rich.console import Console
        from rich.table import Table

        console = Console()
        table = Table(title="Remote Hunter Summary")
        table.add_column("Priority", style="bold")
        table.add_column("Score", justify="right")
        table.add_column("Company")
        table.add_column("Title")
        table.add_column("Source")
        for job, match in pairs[:15]:
            table.add_row(
                match.priority.upper(),
                f"{match.score:.0%}",
                job.company,
                job.title,
                job.source,
            )
        console.print(table)
        console.print(
            f"[bold]Batch discovered:[/bold] {batch_count} | "
            f"[bold]Report rows:[/bold] {len(pairs)} | "
            f"[bold]High/Exceptional:[/bold] {high_count}"
        )
    except Exception:
        print(f"Batch discovered: {batch_count} | report rows: {len(pairs)} | high/exceptional: {high_count}")


def main(argv: list[str] | None = None) -> int:
    repo_root = _default_repo_root()
    parser = argparse.ArgumentParser(description="Remote Hunter — Policy-first remote tech job discovery")
    parser.add_argument("--config", default="config/settings.yaml", help="Path to settings YAML")
    parser.add_argument("--policies", default="config/source_policies.yaml", help="Path to source policies YAML")
    parser.add_argument("--registry", default="config/source_registry.yaml", help="Path to source registry YAML")

    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db", help="Initialize the SQLite database")
    sub.add_parser("run-all", help="Discover across all enabled boards in source_registry.yaml")

    gh = sub.add_parser("greenhouse", help="Discover jobs from a public Greenhouse board")
    gh.add_argument("board_token")

    ab = sub.add_parser("ashby", help="Discover jobs from a public Ashby job board")
    ab.add_argument("job_board_name")

    lv = sub.add_parser("lever", help="Discover jobs from a public Lever postings site")
    lv.add_argument("company_slug")

    rm = sub.add_parser("remotive", help="Discover jobs from Remotive public API")
    rm.add_argument("--category", default="software-dev")
    rm.add_argument("--search", default=None)

    vd = sub.add_parser("validate-draft", help="Check generated application text against truth guard")
    vd.add_argument("text_file", help="Path to draft text/markdown file")

    args = parser.parse_args(argv)
    settings_path = _resolve_path(args.config, repo_root)
    policies_path = _resolve_path(args.policies, repo_root)
    registry_path = _resolve_path(args.registry, repo_root)

    settings = load_yaml(settings_path)
    if args.cmd == "init-db":
        with Database(settings["storage"]["sqlite_path"]):
            pass
        print("Database ready")
        return 0

    if args.cmd == "validate-draft":
        draft = Path(args.text_file).read_text(encoding="utf-8")
        ok, issues = validate_generated_text(draft)
        if ok:
            print("PASS: No forbidden legal/authorization claims detected.")
            return 0
        print("BLOCKED — Human checkpoint required:")
        for issue in issues:
            print(f"  - {issue}")
        return 2

    guard = PolicyGuard(load_yaml(policies_path)) if policies_path.exists() else PolicyGuard({})
    profile_path = _resolve_path(settings["candidate"]["profile_path"], repo_root)
    profile = load_profile(profile_path)

    jobs: list[Job] = []
    if args.cmd == "greenhouse":
        jobs = _discover_source("greenhouse", args.board_token, guard)
        run_label = f"greenhouse:{args.board_token}"
    elif args.cmd == "ashby":
        jobs = _discover_source("ashby", args.job_board_name, guard)
        run_label = f"ashby:{args.job_board_name}"
    elif args.cmd == "lever":
        jobs = _discover_source("lever", args.company_slug, guard)
        run_label = f"lever:{args.company_slug}"
    elif args.cmd == "remotive":
        jobs = _discover_source("remotive", args.category, guard, search=args.search)
        run_label = f"remotive:{args.category}"
    elif args.cmd == "run-all":
        registry = load_yaml(registry_path).get("sources", {})
        run_label = "run-all"
        if registry.get("greenhouse", {}).get("enabled"):
            for token in registry["greenhouse"].get("boards", []):
                jobs.extend(_discover_source("greenhouse", token, guard))
        if registry.get("ashby", {}).get("enabled"):
            for board in registry["ashby"].get("job_boards", []):
                jobs.extend(_discover_source("ashby", board, guard))
        if registry.get("lever", {}).get("enabled"):
            for company in registry["lever"].get("companies", []):
                jobs.extend(_discover_source("lever", company, guard))
        if registry.get("remotive", {}).get("enabled"):
            rcfg = registry["remotive"]
            jobs.extend(
                _discover_source(
                    "remotive",
                    rcfg.get("category", "software-dev"),
                    guard,
                    search=rcfg.get("search") or None,
                )
            )
    else:
        parser.error(f"Unknown command: {args.cmd}")
        return 2

    batch, pairs = process_jobs(profile, jobs, settings, aggregate_db=True, run_label=run_label)
    _print_summary(len(batch), pairs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
