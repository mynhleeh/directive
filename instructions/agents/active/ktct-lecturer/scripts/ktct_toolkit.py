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

from course_discovery import discover_course, extract_pdf_pages, render_pdf_pages, search_course
from econ_calc import (
    calc_capital_turnover,
    calc_interest_share,
    calc_labor_value,
    calc_money_circulation,
    calc_profit_rate,
    calc_surplus_value,
)
from quiz_exporter import export_quiz
from study_tracker import export_tsv, log_mistake, queue_add, queue_due, queue_review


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


def _add_course_and_tracker_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_disc = sub.add_parser("discover", help="Discover course files and trackers under root")
    p_disc.add_argument("--root", required=True)
    p_disc.add_argument("--json", action="store_true", dest="as_json")

    p_search = sub.add_parser("search", help="Search course PDFs, CSVs, XLSX, and Markdown")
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

    p_log = sub.add_parser("log-mistake", help="Append entry to mistake-log.md")
    p_log.add_argument("--file", required=True)
    p_log.add_argument("--chapter", required=True)
    p_log.add_argument("--concept", required=True)
    p_log.add_argument("--error-type", required=True)
    p_log.add_argument("--trap", required=True)
    p_log.add_argument("--fix", required=True)
    p_log.add_argument("--date", default=None)
    p_log.add_argument("--json", action="store_true", dest="as_json")

    p_qa = sub.add_parser("queue-add", help="Add spaced-repetition card to study-queue.tsv")
    p_qa.add_argument("--file", required=True)
    p_qa.add_argument("--chapter", required=True)
    p_qa.add_argument("--question", required=True)
    p_qa.add_argument("--answer", required=True)
    p_qa.add_argument("--due", default=None)
    p_qa.add_argument("--json", action="store_true", dest="as_json")

    p_qd = sub.add_parser("queue-due", help="List due cards in study-queue.tsv")
    p_qd.add_argument("--file", required=True)
    p_qd.add_argument("--on", default=None)
    p_qd.add_argument("--json", action="store_true", dest="as_json")

    p_qr = sub.add_parser("queue-review", help="Update card interval after review")
    p_qr.add_argument("--file", required=True)
    p_qr.add_argument("--id", required=True, dest="card_id")
    p_qr.add_argument("--result", required=True, choices=["pass", "fail"])
    p_qr.add_argument("--on", default=None)
    p_qr.add_argument("--json", action="store_true", dest="as_json")

    p_exp = sub.add_parser("export-tsv", help="Export 2-column Question<TAB>Answer TSV")
    p_exp.add_argument("--file", required=True)
    p_exp.add_argument("--out", required=True)
    p_exp.add_argument("--json", action="store_true", dest="as_json")

    p_eq = sub.add_parser("export-quiz", help="Export MCQ quiz questions to CSV or XLSX")
    p_eq.add_argument("--questions", required=True, help="JSON list/object (@file.json, or @- stdin) of quiz items")
    p_eq.add_argument("--out", required=True, help="Output .csv or .xlsx file path")
    p_eq.add_argument("--format", dest="fmt", choices=["csv", "xlsx"], default=None)
    p_eq.add_argument("--layout", choices=["split", "flat"], default=None)
    p_eq.add_argument("--title", default=None)
    p_eq.add_argument("--overwrite", action="store_true")
    p_eq.add_argument("--json", action="store_true", dest="as_json")


def _add_econ_calc_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_ec = sub.add_parser("econ-calc", help="Run deterministic Ch 2-3 political economy calculation")
    p_ec.add_argument(
        "--type",
        required=True,
        dest="calc_type",
        choices=[
            "labor-value",
            "money-circulation",
            "surplus-value",
            "capital-turnover",
            "profit-rate",
            "interest-share",
        ],
    )
    p_ec.add_argument("--unit-value", type=float, default=None)
    p_ec.add_argument("--productivity-factor", type=float, default=1.0)
    p_ec.add_argument("--intensity-factor", type=float, default=1.0)
    p_ec.add_argument("--base-quantity", type=float, default=1.0)
    p_ec.add_argument("--pq", type=float, default=None)
    p_ec.add_argument("--g1", type=float, default=0.0)
    p_ec.add_argument("--g2", type=float, default=0.0)
    p_ec.add_argument("--g3", type=float, default=0.0)
    p_ec.add_argument("--velocity", type=float, default=1.0)
    p_ec.add_argument("--actual-money", type=float, default=None)
    p_ec.add_argument("--c", type=float, default=None)
    p_ec.add_argument("--v", type=float, default=None)
    p_ec.add_argument("--m", type=float, default=None)
    p_ec.add_argument("--p", type=float, default=None)
    p_ec.add_argument("--m-prime-pct", type=float, default=None)
    p_ec.add_argument("--t", type=float, default=None)
    p_ec.add_argument("--t-prime", type=float, default=None)
    p_ec.add_argument("--gross-value", type=float, default=None)
    p_ec.add_argument("--organic-ratio", type=float, default=None)
    p_ec.add_argument("--delta-workday", type=float, default=0.0)
    p_ec.add_argument("--labor-value-change-pct", type=float, default=0.0)
    p_ec.add_argument("--cycle-months", type=float, default=None)
    p_ec.add_argument("--year-months", type=float, default=12.0)
    p_ec.add_argument("--fixed-capital", type=float, default=None)
    p_ec.add_argument("--fixed-life-years", type=float, default=None)
    p_ec.add_argument("--circulating-capital", type=float, default=None)
    p_ec.add_argument("--circulating-cycle-months", type=float, default=None)
    p_ec.add_argument("--sectors", default=None, help="JSON list (@file.json, or @- stdin) of sector {c,v,m} dicts")
    p_ec.add_argument("--loan-capital", type=float, default=None)
    p_ec.add_argument("--interest", type=float, default=None)
    p_ec.add_argument("--rent", type=float, default=None)
    p_ec.add_argument("--deposit-rate-pct", type=float, default=None)
    p_ec.add_argument("--dividend", type=float, default=None)
    p_ec.add_argument("--json", action="store_true", dest="as_json")


def _handle_econ_calc(a: argparse.Namespace) -> dict[str, Any]:
    if a.calc_type == "labor-value":
        if a.unit_value is None:
            raise ValueError("--unit-value is required for labor-value")
        return calc_labor_value(
            a.unit_value,
            productivity_factor=a.productivity_factor,
            intensity_factor=a.intensity_factor,
            base_quantity=a.base_quantity,
        )
    if a.calc_type == "money-circulation":
        if a.pq is None:
            raise ValueError("--pq is required for money-circulation")
        return calc_money_circulation(
            a.pq,
            g1=a.g1,
            g2=a.g2,
            g3=a.g3,
            velocity=a.velocity,
            actual_money=a.actual_money,
        )
    if a.calc_type == "surplus-value":
        return calc_surplus_value(
            c=a.c,
            v=a.v,
            m=a.m,
            m_prime_pct=a.m_prime_pct,
            t=a.t,
            t_prime=a.t_prime,
            gross_value=a.gross_value,
            organic_ratio=a.organic_ratio,
            delta_workday=a.delta_workday,
            labor_value_change_pct=a.labor_value_change_pct,
        )
    if a.calc_type == "capital-turnover":
        return calc_capital_turnover(
            cycle_months=a.cycle_months,
            year_months=a.year_months,
            fixed_capital=a.fixed_capital,
            fixed_life_years=a.fixed_life_years,
            circulating_capital=a.circulating_capital,
            circulating_cycle_months=a.circulating_cycle_months,
        )
    if a.calc_type == "profit-rate":
        sectors = _load_json_arg(a.sectors) if a.sectors is not None else None
        return calc_profit_rate(sectors=sectors, c=a.c, v=a.v, m=a.m, p=a.p)
    if a.calc_type == "interest-share":
        return calc_interest_share(
            loan_capital=a.loan_capital,
            interest=a.interest,
            rent=a.rent,
            deposit_rate_pct=a.deposit_rate_pct,
            dividend=a.dividend,
        )
    raise ValueError(f"Unsupported econ-calc type: {a.calc_type}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="KTCT Mac - Lenin deterministic toolkit")
    sub = parser.add_subparsers(dest="command", required=True)
    _add_course_and_tracker_parsers(sub)
    _add_econ_calc_parser(sub)
    return parser


def _dispatch(args: argparse.Namespace) -> Any:
    handlers: dict[str, Any] = {
        "discover": lambda a: discover_course(a.root),
        "search": lambda a: search_course(a.root, a.query, limit=a.limit, file_filter=a.file),
        "pages": lambda a: extract_pdf_pages(a.file, *_parse_page_range(a.page_range), max_pages=a.max_pages),
        "render-pages": lambda a: render_pdf_pages(
            a.file,
            *_parse_page_range(a.page_range),
            out_dir=a.out_dir,
            max_pages=a.max_pages,
            dpi=a.dpi,
        ),
        "econ-calc": _handle_econ_calc,
        "log-mistake": lambda a: log_mistake(a.file, a.chapter, a.concept, a.error_type, a.trap, a.fix, date_str=a.date),
        "queue-add": lambda a: queue_add(a.file, a.chapter, a.question, a.answer, due_date=a.due),
        "queue-due": lambda a: queue_due(a.file, on_date=a.on),
        "queue-review": lambda a: queue_review(a.file, a.card_id, a.result, on_date=a.on),
        "export-tsv": lambda a: export_tsv(a.file, a.out),
        "export-quiz": lambda a: export_quiz(
            _load_json_arg(a.questions),
            a.out,
            fmt=a.fmt,
            layout=a.layout,
            overwrite=a.overwrite,
            title=a.title,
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
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        result = _dispatch(args)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    indent = 2 if getattr(args, "as_json", False) else None
    print(json.dumps(result, ensure_ascii=False, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
