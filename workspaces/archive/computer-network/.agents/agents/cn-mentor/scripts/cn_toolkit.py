"""Dynamic discovery, lecture/book search, and deterministic protocol math CLI."""

from __future__ import annotations

import argparse
import heapq
import ipaddress
import json
import re
from pathlib import Path
from typing import Any

PRIMARY_BOOK_MD_REL = Path("book") / "computer-networking" / "computer networking.md"
IGNORED_DISCOVER_DIRS = frozenset({"imgs", "media", "__pycache__"})


def _is_ignored_asset(path: Path, folder: Path) -> bool:
    """Return True when any relative parent directory is an extracted-asset or cache folder."""
    for part in path.relative_to(folder).parts[:-1]:
        lower = part.lower()
        if lower in IGNORED_DISCOVER_DIRS or lower.startswith("images"):
            return True
    return False


def find_primary_book_md(root: Path) -> Path:
    """Return the required 8th-edition textbook Markdown path or raise FileNotFoundError."""
    candidate = root / PRIMARY_BOOK_MD_REL
    if not candidate.is_file():
        raise FileNotFoundError(f"Primary 8th-edition textbook not found: {candidate}")
    return candidate


def resolve_workspace_root(root: Path | None = None) -> Path:
    """Resolve the Computer Network workspace root dynamically without hardcoded paths."""
    if root is not None:
        resolved = root.expanduser().resolve()
        if not resolved.exists():
            raise FileNotFoundError(f"Workspace root does not exist: {resolved}")
        return resolved

    candidates = [Path.cwd().resolve(), Path(__file__).resolve().parent]
    for base in candidates:
        for parent in [base, *base.parents]:
            if (parent / "lecture").is_dir():
                return parent
    return Path.cwd().resolve()


def discover_assets(root: Path) -> dict[str, list[str]]:
    """Inventory lecture, book, and practice files relative to workspace root."""
    assets: dict[str, list[str]] = {"lecture": [], "book": [], "practice": []}
    for key in assets:
        folder = root / key
        if folder.is_dir():
            files = sorted(
                p.relative_to(root).as_posix()
                for p in folder.rglob("*")
                if p.is_file() and not _is_ignored_asset(p, folder)
            )
            assets[key] = files
    return assets


def extract_pdf_pages(pdf_path: Path, start_page: int, end_page: int) -> list[dict[str, Any]]:
    """Extract 1-indexed inclusive page text from a PDF using PyMuPDF."""
    if start_page < 1 or end_page < start_page:
        raise ValueError("Invalid page range: require 1 <= start_page <= end_page.")
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    import pymupdf

    with pymupdf.open(pdf_path) as doc:
        total = len(doc)
        upper = min(end_page, total)
        return [
            {
                "page": pno,
                "total_pages": total,
                "text": doc[pno - 1].get_text("text").strip(),
            }
            for pno in range(start_page, upper + 1)
        ]


def search_materials(
    root: Path, query: str, scope: str = "all", limit: int = 10
) -> list[dict[str, Any]]:
    """Search lecture PDFs and/or the primary 8th-edition textbook Markdown."""
    if limit <= 0:
        return []
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    hits: list[dict[str, Any]] = []

    if scope in ("lecture", "all"):
        lecture_dir = root / "lecture"
        if lecture_dir.is_dir():
            pdf_files = sorted(lecture_dir.glob("*.pdf"))
            if pdf_files:
                import pymupdf

                for pdf_file in pdf_files:
                    with pymupdf.open(pdf_file) as doc:
                        for idx, page in enumerate(doc, 1):
                            text = page.get_text("text")
                            if pattern.search(text):
                                snippet = " ".join(text.split())[:220]
                                hits.append(
                                    {
                                        "source": pdf_file.relative_to(root).as_posix(),
                                        "locator": f"page {idx}",
                                        "snippet": snippet,
                                    }
                                )
                                if len(hits) >= limit:
                                    return hits

    if scope in ("book", "all"):
        if scope == "book":
            book_md: Path | None = find_primary_book_md(root)
        else:
            candidate = root / PRIMARY_BOOK_MD_REL
            book_md = candidate if candidate.is_file() else None
        if book_md is not None:
            with book_md.open("r", encoding="utf-8", errors="replace") as fh:
                for line_no, line in enumerate(fh, 1):
                    if pattern.search(line):
                        hits.append(
                            {
                                "source": book_md.relative_to(root).as_posix(),
                                "locator": f"line {line_no}",
                                "snippet": line.strip()[:220],
                            }
                        )
                        if len(hits) >= limit:
                            return hits
    return hits


def calc_delay(
    length_bits: float,
    rate_bps: float,
    distance_m: float,
    speed_mps: float,
    proc_s: float = 0.0,
    queue_s: float = 0.0,
    hops: int = 1,
) -> dict[str, float]:
    """Compute transmission, propagation, per-hop nodal, and multi-hop total delay."""
    if rate_bps <= 0 or speed_mps <= 0 or hops < 1:
        raise ValueError("Rate, speed, and hops must be positive.")
    d_trans = length_bits / rate_bps
    d_prop = distance_m / speed_mps
    d_nodal = proc_s + queue_s + d_trans + d_prop
    # Store-and-forward across N identical links/routers
    d_total = hops * d_nodal
    return {
        "d_trans_s": d_trans,
        "d_prop_s": d_prop,
        "d_proc_s": proc_s,
        "d_queue_s": queue_s,
        "d_nodal_s": d_nodal,
        "d_total_s": d_total,
    }


def calc_subnet(
    cidr: str,
    split_prefix: int | None = None,
    lpm_prefixes: list[str] | None = None,
) -> dict[str, Any]:
    """Analyze an IPv4 CIDR block, optionally split into subnets or run longest-prefix match."""
    net = ipaddress.ip_network(cidr, strict=False)
    hosts = list(net.hosts())
    result: dict[str, Any] = {
        "input": cidr,
        "network": str(net.network_address),
        "netmask": str(net.netmask),
        "prefix_len": net.prefixlen,
        "broadcast": str(net.broadcast_address),
        "num_addresses": net.num_addresses,
        "usable_hosts": len(hosts),
        "first_usable": str(hosts[0]) if hosts else None,
        "last_usable": str(hosts[-1]) if hosts else None,
    }
    if split_prefix is not None:
        subnets = list(net.subnets(new_prefix=split_prefix))
        result["subnets"] = [str(s) for s in subnets]
    if lpm_prefixes:
        target_ip = ipaddress.ip_interface(cidr).ip
        matches = [
            ipaddress.ip_network(p, strict=False)
            for p in lpm_prefixes
            if target_ip in ipaddress.ip_network(p, strict=False)
        ]
        best = max(matches, key=lambda n: n.prefixlen) if matches else None
        result["lpm_target_ip"] = str(target_ip)
        result["lpm_match"] = str(best) if best else None
    return result


def _xor_mod2(dividend: list[int], divisor: list[int]) -> list[int]:
    """Perform modulo-2 polynomial division and return the (len(divisor)-1)-bit remainder."""
    buf = dividend[:]
    deg = len(divisor) - 1
    for i in range(len(dividend) - deg):
        if buf[i] == 1:
            for j in range(len(divisor)):
                buf[i + j] ^= divisor[j]
    return buf[-deg:] if deg > 0 else []


def calc_crc(data_bits: str, generator_bits: str, verify_frame: str | None = None) -> dict[str, Any]:
    """Compute CRC remainder/transmitted frame and optionally verify a received frame."""
    if not set(data_bits) <= {"0", "1"} or not set(generator_bits) <= {"0", "1"}:
        raise ValueError("Inputs must be binary strings ('0' and '1').")
    if len(generator_bits) < 2 or generator_bits[0] != "1":
        raise ValueError("Generator polynomial must start with '1' and have length >= 2.")

    gen = [int(b) for b in generator_bits]
    r = len(gen) - 1
    padded = [int(b) for b in data_bits] + [0] * r
    rem = _xor_mod2(padded, gen)
    rem_str = "".join(str(b) for b in rem)
    frame = data_bits + rem_str
    res: dict[str, Any] = {
        "data_bits": data_bits,
        "generator": generator_bits,
        "remainder": rem_str,
        "transmitted_frame": frame,
    }
    if verify_frame is not None:
        if not set(verify_frame) <= {"0", "1"}:
            raise ValueError("verify_frame must be a binary string.")
        check_rem = _xor_mod2([int(b) for b in verify_frame], gen)
        res["verify_remainder"] = "".join(str(b) for b in check_rem)
        res["valid"] = all(b == 0 for b in check_rem)
    return res


def calc_checksum(words_hex: list[str]) -> dict[str, str]:
    """Compute 16-bit one's complement Internet checksum over hex words (e.g., 0x1234)."""
    total = 0
    for w in words_hex:
        val = int(w, 16)
        if not 0 <= val <= 0xFFFF:
            raise ValueError(f"Word out of 16-bit range: {w}")
        total += val
        total = (total & 0xFFFF) + (total >> 16)
    checksum = (~total) & 0xFFFF
    return {
        "sum_16bit": f"0x{total:04X}",
        "checksum": f"0x{checksum:04X}",
        "checksum_bin": f"{checksum:016b}",
    }


def _parse_edges(edges: list[str], directed: bool = False) -> dict[str, dict[str, float]]:
    graph: dict[str, dict[str, float]] = {}
    for item in edges:
        left, weight_s = item.split(":")
        u, v = left.split("-")
        w = float(weight_s)
        graph.setdefault(u, {})[v] = w
        graph.setdefault(v, {})
        if not directed:
            graph[v][u] = w
    return graph


def calc_route(algorithm: str, source: str, edges: list[str]) -> dict[str, Any]:
    """Run step-by-step Dijkstra (link-state) or Bellman-Ford (distance-vector)."""
    graph = _parse_edges(edges, directed=False)
    if source not in graph:
        raise ValueError(f"Source node '{source}' not in graph.")

    nodes = sorted(graph.keys())
    if algorithm == "dijkstra":
        dist = {n: float("inf") for n in nodes}
        prev: dict[str, str | None] = {n: None for n in nodes}
        dist[source] = 0.0
        visited: list[str] = []
        steps: list[dict[str, Any]] = []
        heap: list[tuple[float, str]] = [(0.0, source)]

        while heap:
            d, u = heapq.heappop(heap)
            if u in visited:
                continue
            visited.append(u)
            for v, w in sorted(graph[u].items()):
                if v not in visited and d + w < dist[v]:
                    dist[v] = d + w
                    prev[v] = u
                    heapq.heappush(heap, (dist[v], v))
            steps.append(
                {
                    "visited": visited[:],
                    "distances": {k: (None if val == float("inf") else val) for k, val in dist.items()},
                    "predecessors": prev.copy(),
                }
            )
        return {"algorithm": "dijkstra", "source": source, "steps": steps}

    if algorithm == "bellman-ford":
        dist = {n: float("inf") for n in nodes}
        prev = {n: None for n in nodes}
        dist[source] = 0.0
        steps = []
        for iteration in range(1, len(nodes)):
            updated = False
            for u in nodes:
                for v, w in sorted(graph[u].items()):
                    if dist[u] != float("inf") and dist[u] + w < dist[v]:
                        dist[v] = dist[u] + w
                        prev[v] = u
                        updated = True
            steps.append(
                {
                    "iteration": iteration,
                    "distances": {k: (None if val == float("inf") else val) for k, val in dist.items()},
                    "predecessors": prev.copy(),
                }
            )
            if not updated:
                break
        return {"algorithm": "bellman-ford", "source": source, "steps": steps}

    raise ValueError(f"Unknown routing algorithm: {algorithm}")


def calc_tcp(
    cwnd: int,
    ssthresh: int,
    events: list[str],
) -> list[dict[str, Any]]:
    """Trace TCP Reno cwnd/ssthresh across RTT events (ack, dup3, timeout)."""
    trace: list[dict[str, Any]] = []
    cur_cwnd = float(cwnd)
    cur_ssthresh = float(ssthresh)
    for rtt, ev in enumerate(events, 1):
        if ev == "ack":
            phase = "slow-start" if cur_cwnd < cur_ssthresh else "congestion-avoidance"
            cur_cwnd = cur_cwnd * 2 if cur_cwnd < cur_ssthresh else cur_cwnd + 1
        elif ev == "dup3":
            phase = "fast-recovery"
            cur_ssthresh = max(2.0, cur_cwnd / 2.0)
            cur_cwnd = cur_ssthresh + 3.0
        elif ev == "timeout":
            phase = "timeout-reset"
            cur_ssthresh = max(2.0, cur_cwnd / 2.0)
            cur_cwnd = 1.0
        else:
            raise ValueError(f"Unsupported TCP event '{ev}'. Use ack, dup3, or timeout.")
        trace.append(
            {
                "rtt": rtt,
                "event": ev,
                "phase": phase,
                "cwnd": cur_cwnd,
                "ssthresh": cur_ssthresh,
            }
        )
    return trace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Computer Network study & math toolkit.")
    parser.add_argument("--root", type=Path, default=None, help="Optional workspace root override.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("discover", help="List lecture, book, and practice files.")

    p_search = sub.add_parser("search", help="Search lecture PDFs and book Markdown.")
    p_search.add_argument("query")
    p_search.add_argument("--scope", choices=["lecture", "book", "all"], default="all")
    p_search.add_argument("--limit", type=int, default=10)

    p_pages = sub.add_parser("pages", help="Extract page range from a lecture PDF.")
    p_pages.add_argument("pdf_name")
    p_pages.add_argument("start", type=int)
    p_pages.add_argument("end", type=int)

    p_calc = sub.add_parser("calc", help="Deterministic networking calculations.")
    calc_sub = p_calc.add_subparsers(dest="calc_cmd", required=True)

    p_delay = calc_sub.add_parser("delay")
    p_delay.add_argument("--length-bits", type=float, required=True)
    p_delay.add_argument("--rate-bps", type=float, required=True)
    p_delay.add_argument("--distance-m", type=float, required=True)
    p_delay.add_argument("--speed-mps", type=float, required=True)
    p_delay.add_argument("--proc-s", type=float, default=0.0)
    p_delay.add_argument("--queue-s", type=float, default=0.0)
    p_delay.add_argument("--hops", type=int, default=1)

    p_sub = calc_sub.add_parser("subnet")
    p_sub.add_argument("cidr")
    p_sub.add_argument("--split-prefix", type=int, default=None)
    p_sub.add_argument("--lpm", nargs="*", default=None)

    p_crc = calc_sub.add_parser("crc")
    p_crc.add_argument("data_bits")
    p_crc.add_argument("generator_bits")
    p_crc.add_argument("--verify", default=None)

    p_cs = calc_sub.add_parser("checksum")
    p_cs.add_argument("words", nargs="+")

    p_rt = calc_sub.add_parser("route")
    p_rt.add_argument("algorithm", choices=["dijkstra", "bellman-ford"])
    p_rt.add_argument("source")
    p_rt.add_argument("edges", nargs="+", help="Format: A-B:2")

    p_tcp = calc_sub.add_parser("tcp")
    p_tcp.add_argument("--cwnd", type=int, required=True)
    p_tcp.add_argument("--ssthresh", type=int, required=True)
    p_tcp.add_argument("--events", nargs="+", required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = resolve_workspace_root(args.root)

    if args.command == "discover":
        print(json.dumps(discover_assets(root), indent=2))
    elif args.command == "search":
        print(json.dumps(search_materials(root, args.query, args.scope, args.limit), indent=2))
    elif args.command == "pages":
        pdf_path = root / "lecture" / args.pdf_name
        print(json.dumps(extract_pdf_pages(pdf_path, args.start, args.end), indent=2))
    elif args.command == "calc":
        if args.calc_cmd == "delay":
            out = calc_delay(
                args.length_bits,
                args.rate_bps,
                args.distance_m,
                args.speed_mps,
                args.proc_s,
                args.queue_s,
                args.hops,
            )
        elif args.calc_cmd == "subnet":
            out = calc_subnet(args.cidr, args.split_prefix, args.lpm)
        elif args.calc_cmd == "crc":
            out = calc_crc(args.data_bits, args.generator_bits, args.verify)
        elif args.calc_cmd == "checksum":
            out = calc_checksum(args.words)
        elif args.calc_cmd == "route":
            out = calc_route(args.algorithm, args.source, args.edges)
        elif args.calc_cmd == "tcp":
            out = calc_tcp(args.cwnd, args.ssthresh, args.events)
        else:
            parser.error("Unknown calc subcommand")
            return 2
        print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
