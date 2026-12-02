"""Thin CLI router for the OS Lecturer deterministic toolkit modules."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from banker_deadlock import solve_banker
from course_discovery import discover_course, extract_pdf_pages, search_course
from cpu_scheduler import solve_cpu
from disk_scheduler import solve_disk
from page_replacement import solve_page
from paging_address import solve_paging
from quiz_exporter import export_quiz
from skill_router import discover_skills, select_skills
from study_tracker import export_tsv, log_mistake, queue_add, queue_due, queue_review


def _parse_int_csv(raw: str) -> list[int]:
    return [int(x.strip()) for x in raw.split(",") if x.strip()]


def _parse_page_range(raw: str) -> tuple[int, int]:
    if "-" in raw:
        start_str, end_str = raw.split("-", 1)
        return int(start_str.strip()), int(end_str.strip())
    page_num = int(raw.strip())
    return page_num, page_num


def _load_json_arg(raw: str) -> Any:
    if raw.startswith("@"):
        with open(raw[1:], encoding="utf-8-sig") as fh:
            return json.load(fh)
    return json.loads(raw)


def _add_solver_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_cpu = sub.add_parser("cpu", help="Simulate CPU scheduling")
    p_cpu.add_argument("--algo", required=True, choices=["fcfs", "sjf", "srtf", "rr", "priority_np", "priority_p"])
    p_cpu.add_argument("--processes", required=True, help="JSON list (or @file.json) of processes")
    p_cpu.add_argument("--quantum", type=int, default=None)
    p_cpu.add_argument("--priority-order", choices=["low_wins", "high_wins"], default=None)
    p_cpu.add_argument("--rr-tie", choices=["arrival_first", "requeue_first"], default="arrival_first")
    p_cpu.add_argument("--json", action="store_true", dest="as_json")

    p_page = sub.add_parser("page", help="Simulate page replacement")
    p_page.add_argument("--algo", required=True, choices=["opt", "fifo", "lru", "clock", "eclock"])
    p_page.add_argument("--frames", required=True, type=int)
    p_page.add_argument("--refs", required=True, help="Comma-separated page reference integers")
    p_page.add_argument("--dirty", default="", help="Comma-separated 0-based ref indices with M=1")
    p_page.add_argument("--json", action="store_true", dest="as_json")

    p_paging = sub.add_parser("paging", help="Paging bit-width & logical->physical translation")
    p_paging.add_argument("--page-size", required=True, type=int)
    p_paging.add_argument("--logical-pages", required=True, type=int)
    p_paging.add_argument("--frames", required=True, type=int)
    p_paging.add_argument("--page-table", default=None, help="JSON object mapping page -> frame/null")
    p_paging.add_argument("--addrs", default="", help="Comma-separated logical addresses")
    p_paging.add_argument("--json", action="store_true", dest="as_json")

    p_banker = sub.add_parser("banker", help="Run Banker's safety / request check")
    p_banker.add_argument("--available", required=True, help="Comma-separated available resource vector")
    p_banker.add_argument("--alloc", required=True, help="JSON allocation matrix")
    p_banker.add_argument("--max", required=True, dest="max_need", help="JSON max matrix")
    p_banker.add_argument("--request-pid", type=int, default=None, help="0-based process index")
    p_banker.add_argument("--request", default="", help="Comma-separated request vector")
    p_banker.add_argument("--json", action="store_true", dest="as_json")

    p_disk = sub.add_parser("disk", help="Simulate disk arm scheduling")
    p_disk.add_argument("--algo", required=True, choices=["fcfs", "sstf", "scan", "cscan", "look", "clook"])
    p_disk.add_argument("--head", required=True, type=int)
    p_disk.add_argument("--requests", required=True, help="Comma-separated cylinder requests")
    p_disk.add_argument("--cylinders", type=int, default=200)
    p_disk.add_argument("--direction", choices=["up", "down"], default=None)
    p_disk.add_argument("--no-boundary", action="store_true")
    p_disk.add_argument("--json", action="store_true", dest="as_json")


def _add_course_and_tracker_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_disc = sub.add_parser("discover", help="Discover course files and trackers under root")
    p_disc.add_argument("--root", required=True)
    p_disc.add_argument("--json", action="store_true", dest="as_json")

    p_search = sub.add_parser("search", help="Search course PDFs, CSVs, and Markdown")
    p_search.add_argument("--root", required=True)
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--json", action="store_true", dest="as_json")

    p_pages = sub.add_parser("pages", help="Extract bounded PDF page range")
    p_pages.add_argument("--file", required=True)
    p_pages.add_argument("--range", required=True, dest="page_range", help="Inclusive range like 1-3 or 5")
    p_pages.add_argument("--max-pages", type=int, default=10)
    p_pages.add_argument("--json", action="store_true", dest="as_json")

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
    p_eq.add_argument("--questions", required=True, help="JSON list/object (or @file.json) of quiz items")
    p_eq.add_argument("--out", required=True, help="Output .csv or .xlsx file path")
    p_eq.add_argument("--format", dest="fmt", choices=["csv", "xlsx"], default=None)
    p_eq.add_argument("--layout", choices=["split", "flat"], default=None)
    p_eq.add_argument("--title", default=None)
    p_eq.add_argument("--overwrite", action="store_true")
    p_eq.add_argument("--json", action="store_true", dest="as_json")

    p_skills = sub.add_parser("skills", help="Discover or select workspace/global companion skills")
    p_skills.add_argument("--workspace", action="append", default=None)
    p_skills.add_argument("--global-dir", action="append", default=None)
    p_skills.add_argument("--extra-dir", action="append", default=None)
    p_skills.add_argument("--no-global", action="store_true")
    p_skills.add_argument("--query", default=None)
    p_skills.add_argument("--limit", type=int, default=5)
    p_skills.add_argument("--include-suppressed", action="store_true")
    p_skills.add_argument("--json", action="store_true", dest="as_json")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Operating Systems deterministic toolkit")
    sub = parser.add_subparsers(dest="command", required=True)
    _add_solver_parsers(sub)
    _add_course_and_tracker_parsers(sub)
    return parser


def _handle_banker(args: argparse.Namespace) -> dict[str, Any]:
    req = None
    if args.request_pid is not None or args.request:
        if args.request_pid is None or not args.request:
            raise ValueError("Both --request-pid and --request must be provided together")
        req = (args.request_pid, _parse_int_csv(args.request))
    return solve_banker(
        _parse_int_csv(args.available),
        _load_json_arg(args.alloc),
        _load_json_arg(args.max_need),
        request=req,
    )


def _handle_skills(args: argparse.Namespace) -> dict[str, Any]:
    if args.query is not None:
        return select_skills(
            args.query,
            workspace_roots=args.workspace,
            global_roots=args.global_dir,
            extra_roots=args.extra_dir,
            limit=args.limit,
            include_global=not args.no_global,
            include_suppressed=args.include_suppressed,
        )
    return discover_skills(
        workspace_roots=args.workspace,
        global_roots=args.global_dir,
        extra_roots=args.extra_dir,
        include_global=not args.no_global,
        include_suppressed=args.include_suppressed,
    )


def _dispatch(args: argparse.Namespace) -> Any:
    handlers: dict[str, Any] = {
        "cpu": lambda a: solve_cpu(
            _load_json_arg(a.processes),
            a.algo,
            quantum=a.quantum,
            priority_order=a.priority_order,
            rr_tie=a.rr_tie,
        ),
        "page": lambda a: solve_page(
            _parse_int_csv(a.refs),
            a.frames,
            a.algo,
            dirty_steps=_parse_int_csv(a.dirty) if a.dirty else None,
        ),
        "paging": lambda a: solve_paging(
            a.page_size,
            a.logical_pages,
            a.frames,
            page_table=_load_json_arg(a.page_table) if a.page_table else None,
            addrs=_parse_int_csv(a.addrs) if a.addrs else None,
        ),
        "banker": _handle_banker,
        "disk": lambda a: solve_disk(
            a.head,
            _parse_int_csv(a.requests),
            a.algo,
            cylinders=a.cylinders,
            direction=a.direction,
            visit_boundary=not a.no_boundary,
        ),
        "discover": lambda a: discover_course(a.root),
        "search": lambda a: search_course(a.root, a.query, limit=a.limit),
        "pages": lambda a: extract_pdf_pages(a.file, *_parse_page_range(a.page_range), max_pages=a.max_pages),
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
        "skills": _handle_skills,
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
