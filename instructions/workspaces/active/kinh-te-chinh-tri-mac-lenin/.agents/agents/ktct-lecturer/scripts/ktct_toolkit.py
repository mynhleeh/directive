"""Thin CLI router for the KTCT Mac - Lenin deterministic toolkit modules."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from econ_calc import (
    calc_capital_turnover,
    calc_interest_share,
    calc_labor_value,
    calc_money_circulation,
    calc_profit_rate,
    calc_surplus_value,
)
from ktct_discovery import (
    discover_course,
    extract_pdf_pages,
    render_pdf_pages,
    search_course,
    summarize_knowledge_logs,
)
from ktct_error_bank import (
    get_due_items,
    init_review_queue,
    query_error_bank,
    record_review_outcome,
)
from ktct_hotspots import compute_hotspots, render_markdown
from ktct_mcq_bank import query_mcq_bank
from ktct_nqc import query_nqc_bank
from ktct_quiz import export_quiz
from ktct_side_summary import summarize_side_session


def _parse_page_range(raw: str) -> tuple[int, int]:
    if "-" in raw:
        start_str, end_str = raw.split("-", 1)
        return int(start_str.strip()), int(end_str.strip())
    page_num = int(raw.strip())
    return page_num, page_num


def _load_json_arg(raw: str) -> Any:
    if raw == "@-":
        if hasattr(sys.stdin, "buffer"):
            return json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        return json.load(sys.stdin)
    if raw.startswith("@"):
        with open(raw[1:], encoding="utf-8-sig") as fh:
            return json.load(fh)
    return json.loads(raw)


def _require_flag(val: Any, flag: str, calc_type: str) -> Any:
    if val is None:
        raise ValueError(f"{flag} is required for {calc_type}")
    return val


def _add_course_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_disc = sub.add_parser("discover", help="Discover course files and knowledge logs under root")
    p_disc.add_argument("--root", required=True)
    p_disc.add_argument("--json", action="store_true", dest="as_json")

    p_log = sub.add_parser("log-status", help="Summarize knowledge-logs progress and logged errors under root")
    p_log.add_argument("--root", required=True)
    p_log.add_argument("--json", action="store_true", dest="as_json")

    p_search = sub.add_parser("search", help="Search course PDFs, CSV/TSV, and Markdown files")
    p_search.add_argument("--root", required=True)
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--file", default=None, help="Optional relative or exact file path filter")
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--json", action="store_true", dest="as_json")

    p_pages = sub.add_parser("pages", help="Extract bounded PDF page range")
    p_pages.add_argument("--file", required=True)
    p_pages.add_argument("--range", required=True, dest="page_range", help="Inclusive range like 1-3 or 5")
    p_pages.add_argument("--max-pages", type=int, default=10)
    p_pages.add_argument("--json", action="store_true", dest="as_json")

    p_rnd = sub.add_parser("render-pages", help="Render up to max-pages PDF pages to OS temp PNGs")
    p_rnd.add_argument("--file", required=True)
    p_rnd.add_argument("--range", required=True, dest="page_range", help="Inclusive range like 62-63")
    p_rnd.add_argument("--out-dir", default=None)
    p_rnd.add_argument("--max-pages", type=int, default=3)
    p_rnd.add_argument("--dpi", type=int, default=150)
    p_rnd.add_argument("--json", action="store_true", dest="as_json")


def _add_export_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_eq = sub.add_parser("export-quiz", help="Export MCQ quiz questions to UTF-8 BOM CSV")
    p_eq.add_argument("--questions", required=True, help="JSON list/object (@file.json, or @- stdin) of quiz items")
    p_eq.add_argument("--out", required=True, help="Output .csv file path")
    p_eq.add_argument("--format", dest="fmt", default=None)
    p_eq.add_argument("--title", default=None)
    p_eq.add_argument("--overwrite", action="store_true")
    p_eq.add_argument("--json", action="store_true", dest="as_json")


def _add_practice_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_nqc = sub.add_parser("nqc-bank", help="Parse, filter, and sample Azota Markdown MCQs in mcqs/nqc/*.md")
    p_nqc.add_argument("--root", required=True)
    p_nqc.add_argument("--file", default=None, help="Optional relative or exact NQC Markdown file path")
    p_nqc.add_argument("--chapter", type=int, default=None)
    p_nqc.add_argument("--query", default=None)
    p_nqc.add_argument("--limit", type=int, default=None)
    p_nqc.add_argument("--sample", type=int, default=None)
    p_nqc.add_argument("--seed", type=int, default=None)
    p_nqc.add_argument("--json", action="store_true", dest="as_json")

    p_ss = sub.add_parser("side-summary", help="Summarize a side-question transcript JSONL read-only")
    p_ss.add_argument("--session", required=True, help="Antigravity session UUID or path to transcript.jsonl")
    p_ss.add_argument("--brain-dir", default=None, help="Override Antigravity brain root directory")
    p_ss.add_argument("--json", action="store_true", dest="as_json")

    p_mb = sub.add_parser("mcq-bank", help="Query, filter, and sample across nqc/*.md, 465.pdf, 689.pdf, and 1-6.pdf")
    p_mb.add_argument("--root", required=True)
    p_mb.add_argument("--sources", default=None, help="Comma-separated banks from nqc,465,689,1-6")
    p_mb.add_argument("--chapter", type=int, default=None)
    p_mb.add_argument("--include-unmapped", action="store_true")
    p_mb.add_argument("--query", default=None)
    p_mb.add_argument("--unit", default=None, help="Unit scope like 'C3 P1-K5' (bare 'P1-K5' needs --chapter)")
    p_mb.add_argument("--balanced", action="store_true", help="Deal sampled items round-robin across source banks")
    p_mb.add_argument("--limit", type=int, default=None)
    p_mb.add_argument("--sample", type=int, default=None)
    p_mb.add_argument("--seed", type=int, default=None)
    p_mb.add_argument("--json", action="store_true", dest="as_json")

    p_eb = sub.add_parser("error-bank", help="Read and filter logged mistakes from knowledge-logs/chapter*.md")
    p_eb.add_argument("--root", required=True)
    p_eb.add_argument("--chapter", type=int, default=None)
    p_eb.add_argument("--unit", default=None)
    p_eb.add_argument("--error-type", default=None)
    p_eb.add_argument("--sample", type=int, default=None)
    p_eb.add_argument("--seed", type=int, default=None)
    p_eb.add_argument("--json", action="store_true", dest="as_json")

    p_hs = sub.add_parser("hotspots", help="Rank syllabus units by a continuous weight from logged errors, queue state, and bank inventory")
    p_hs.add_argument("--root", required=True)
    p_hs.add_argument("--chapter", type=int, default=None)
    p_hs.add_argument("--part", type=int, default=None)
    p_hs.add_argument("--order", choices=["priority", "sequential"], default="priority")
    p_hs.add_argument("--sample", type=int, default=None)
    p_hs.add_argument("--stratified", action="store_true")
    p_hs.add_argument("--session", default=None)
    p_hs.add_argument("--seed", type=int, default=None)
    p_hs.add_argument("--format", dest="fmt", choices=["json", "markdown"], default="json")
    p_hs.add_argument("--json", action="store_true", dest="as_json")

    p_rq = sub.add_parser("review-queue", help="Manage opt-in Leitner spaced-repetition queue in knowledge-logs/review-queue.json")
    rq_sub = p_rq.add_subparsers(dest="rq_action", required=True)

    rq_init = rq_sub.add_parser("init", help="Initialize or idempotently merge review-queue.json from error-bank")
    rq_init.add_argument("--root", required=True)
    rq_init.add_argument("--queue-path", default=None)
    rq_init.add_argument("--side-session", default=None)
    rq_init.add_argument("--chapter", type=int, default=None)
    rq_init.add_argument("--brain-dir", default=None)
    rq_init.add_argument("--json", action="store_true", dest="as_json")

    rq_due = rq_sub.add_parser("due", help="List prioritized non-graduated items from review-queue.json")
    rq_due.add_argument("--root", required=True)
    rq_due.add_argument("--queue-path", default=None)
    rq_due.add_argument("--chapter", type=int, default=None)
    rq_due.add_argument("--unit", default=None)
    rq_due.add_argument("--error-type", default=None)
    rq_due.add_argument("--limit", type=int, default=10)
    rq_due.add_argument("--session", default=None)
    rq_due.add_argument("--include-graduated", action="store_true")
    rq_due.add_argument("--json", action="store_true", dest="as_json")

    rq_rec = rq_sub.add_parser("record", help="Record a review outcome for one item in review-queue.json")
    rq_rec.add_argument("--root", required=True)
    rq_rec.add_argument("--queue-path", default=None)
    rq_rec.add_argument("--id", required=True, dest="item_id")
    rq_rec.add_argument("--outcome", required=True, choices=["correct", "partial", "incorrect", "unsure"])
    rq_rec.add_argument("--session", default=None)
    rq_rec.add_argument("--date", default=None, dest="review_date")
    rq_rec.add_argument("--note", default=None)
    rq_rec.add_argument("--json", action="store_true", dest="as_json")


def _add_course_and_quiz_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    _add_course_parsers(sub)
    _add_export_parser(sub)
    _add_practice_parsers(sub)


def _add_econ_calc_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_ec = sub.add_parser("econ-calc", help="Run deterministic Ch 2-3 political economy calculation")
    p_ec.add_argument(
        "--type",
        required=True,
        dest="calc_type",
        choices=["labor-value", "money-circulation", "surplus-value", "capital-turnover", "profit-rate", "interest-share"],
    )
    for flag in (
        "--unit-value", "--pq", "--actual-money", "--c", "--v", "--m", "--p", "--m-prime-pct",
        "--t", "--t-prime", "--gross-value", "--organic-ratio", "--cycle-months",
        "--fixed-capital", "--fixed-life-years", "--circulating-capital", "--circulating-cycle-months",
        "--loan-capital", "--interest", "--rent", "--deposit-rate-pct", "--dividend",
    ):
        p_ec.add_argument(flag, type=float, default=None)
    p_ec.add_argument("--productivity-factor", type=float, default=1.0)
    p_ec.add_argument("--intensity-factor", type=float, default=1.0)
    p_ec.add_argument("--base-quantity", type=float, default=1.0)
    p_ec.add_argument("--g1", type=float, default=0.0)
    p_ec.add_argument("--g2", type=float, default=0.0)
    p_ec.add_argument("--g3", type=float, default=0.0)
    p_ec.add_argument("--velocity", type=float, default=1.0)
    p_ec.add_argument("--delta-workday", type=float, default=0.0)
    p_ec.add_argument("--labor-value-change-pct", type=float, default=0.0)
    p_ec.add_argument("--year-months", type=float, default=12.0)
    p_ec.add_argument("--sectors", default=None, help="JSON list (@file.json, or @- stdin) of sector {c,v,m} dicts")
    p_ec.add_argument("--json", action="store_true", dest="as_json")


def _handle_econ_calc(a: argparse.Namespace) -> dict[str, Any]:
    dispatch = {
        "labor-value": lambda: calc_labor_value(
            _require_flag(a.unit_value, "--unit-value", "labor-value"),
            productivity_factor=a.productivity_factor,
            intensity_factor=a.intensity_factor,
            base_quantity=a.base_quantity,
        ),
        "money-circulation": lambda: calc_money_circulation(
            _require_flag(a.pq, "--pq", "money-circulation"),
            g1=a.g1, g2=a.g2, g3=a.g3, velocity=a.velocity, actual_money=a.actual_money,
        ),
        "surplus-value": lambda: calc_surplus_value(
            c=a.c, v=a.v, m=a.m, m_prime_pct=a.m_prime_pct, t=a.t, t_prime=a.t_prime,
            gross_value=a.gross_value, organic_ratio=a.organic_ratio,
            delta_workday=a.delta_workday, labor_value_change_pct=a.labor_value_change_pct,
        ),
        "capital-turnover": lambda: calc_capital_turnover(
            cycle_months=a.cycle_months, year_months=a.year_months,
            fixed_capital=a.fixed_capital, fixed_life_years=a.fixed_life_years,
            circulating_capital=a.circulating_capital, circulating_cycle_months=a.circulating_cycle_months,
        ),
        "profit-rate": lambda: calc_profit_rate(
            sectors=_load_json_arg(a.sectors) if a.sectors is not None else None,
            c=a.c, v=a.v, m=a.m, p=a.p,
        ),
        "interest-share": lambda: calc_interest_share(
            loan_capital=a.loan_capital, interest=a.interest, rent=a.rent,
            deposit_rate_pct=a.deposit_rate_pct, dividend=a.dividend,
        ),
    }
    handler = dispatch.get(a.calc_type)
    if handler is None:
        raise ValueError(f"Unsupported econ-calc type: {a.calc_type}")
    return handler()


def _handle_review_queue(a: argparse.Namespace) -> dict[str, Any]:
    if a.rq_action == "init":
        return init_review_queue(
            a.root,
            queue_path=a.queue_path,
            side_session=a.side_session,
            chapter=a.chapter,
            brain_dir=a.brain_dir,
        )
    if a.rq_action == "due":
        return get_due_items(
            a.root,
            queue_path=a.queue_path,
            chapter=a.chapter,
            unit=a.unit,
            error_type=a.error_type,
            limit=a.limit,
            session=a.session,
            include_graduated=a.include_graduated,
        )
    if a.rq_action == "record":
        return record_review_outcome(
            a.root,
            item_id=a.item_id,
            outcome=a.outcome,
            session=a.session,
            review_date=a.review_date,
            note=a.note,
            queue_path=a.queue_path,
        )
    raise ValueError(f"Unsupported review-queue action: {a.rq_action}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="KTCT Mac - Lenin deterministic toolkit")
    sub = parser.add_subparsers(dest="command", required=True)
    _add_course_and_quiz_parsers(sub)
    _add_econ_calc_parser(sub)
    return parser


def _dispatch(args: argparse.Namespace) -> Any:
    handlers: dict[str, Any] = {
        "discover": lambda a: discover_course(a.root),
        "log-status": lambda a: summarize_knowledge_logs(a.root),
        "search": lambda a: search_course(a.root, a.query, limit=a.limit, file_filter=a.file),
        "pages": lambda a: extract_pdf_pages(a.file, *_parse_page_range(a.page_range), max_pages=a.max_pages),
        "render-pages": lambda a: render_pdf_pages(
            a.file, *_parse_page_range(a.page_range), out_dir=a.out_dir, max_pages=a.max_pages, dpi=a.dpi
        ),
        "econ-calc": _handle_econ_calc,
        "export-quiz": lambda a: export_quiz(
            _load_json_arg(a.questions), a.out, fmt=a.fmt, overwrite=a.overwrite, title=a.title
        ),
        "nqc-bank": lambda a: query_nqc_bank(
            a.root,
            file_filter=a.file,
            chapter=a.chapter,
            query=a.query,
            limit=a.limit,
            sample=a.sample,
            seed=a.seed,
        ),
        "side-summary": lambda a: summarize_side_session(a.session, brain_dir=a.brain_dir),
        "mcq-bank": lambda a: query_mcq_bank(
            a.root,
            sources=[a.sources] if a.sources else None,
            chapter=a.chapter,
            include_unmapped=a.include_unmapped,
            query=a.query,
            limit=a.limit,
            sample=a.sample,
            seed=a.seed,
            unit=a.unit,
            balanced=a.balanced,
        ),
        "error-bank": lambda a: query_error_bank(
            a.root,
            chapter=a.chapter,
            unit=a.unit,
            error_type=a.error_type,
            sample=a.sample,
            seed=a.seed,
        ),
        "review-queue": _handle_review_queue,
        "hotspots": lambda a: compute_hotspots(
            a.root,
            chapter=a.chapter,
            part=a.part,
            order=a.order,
            sample=a.sample,
            stratified=a.stratified,
            session=a.session,
            seed=a.seed,
        ),
    }
    handler = handlers.get(args.command)
    if handler is None:
        raise ValueError(f"Unknown command: {args.command}")
    return handler(args)


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, route to the target toolkit module, and emit JSON."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfig = getattr(stream, "reconfigure", None)
        if callable(reconfig):
            reconfig(encoding="utf-8")
    args = _build_parser().parse_args(argv)
    try:
        result = _dispatch(args)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    indent = 2 if getattr(args, "as_json", False) else None
    if args.command == "hotspots" and args.fmt == "markdown":
        print(render_markdown(result))
        return 0
    print(json.dumps(result, ensure_ascii=False, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
