"""Unit tests for the standalone Markdown validator (check_md.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "check_md.py"
_SPEC = importlib.util.spec_from_file_location("check_md", SCRIPT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
check_md = importlib.util.module_from_spec(_SPEC)
sys.modules["check_md"] = check_md
_SPEC.loader.exec_module(check_md)


def test_clean_document_passes_lint() -> None:
    doc = (
        "---\n"
        "name: sample\n"
        "description: \"Short guide.\"\n"
        "---\n"
        "\n"
        "# Sample Guide\n"
        "\n"
        "Use `pytest -q` and review [notes.md](notes.md) for 3 checks.\n"
        "\n"
        "| Item | Value |\n"
        "| --- | --- |\n"
        "| Alpha | `mode_a` |\n"
        "| Beta |  |\n"
        "\n"
        "```bash\n"
        "python -B check_md.py README.md\n"
        "```\n"
    )
    assert check_md.lint_bytes(doc.encode("utf-8")) == []


def test_detects_boundaries_headings_breaks_and_fences() -> None:
    bad = (
        "\ufeff\n# Title\r\n"
        "### Jump\n"
        "---\n"
        "# Second Title\n"
        "~~~\n"
        "raw\n"
        "~~~\n\n"
    )
    hits = check_md.lint_bytes(bad.encode("utf-8"))
    joined = "\n".join(hits)
    assert "UTF-8 BOM" in joined
    assert "mixed or bare-CR" in joined
    assert "leading blank line" in joined
    assert "exactly one newline" in joined
    assert "heading jump H1 -> H3" in joined
    assert "thematic break" in joined
    assert "multiple H1 headings" in joined
    assert "tilde code fence" in joined
    assert "missing language tag" in joined


def test_detects_tables_lists_chars_and_backtick_abuse() -> None:
    bad = (
        "# Doc\n\n"
        "Plain `3` and `\"quoted\"` and [`notes.md`](notes.md) with &amp; and →.\n\n"
        "| A | B |\n"
        "| ---- | --- |\n"
        "| `x|y` | - |\n"
        "| only |\n\n"
        "* star\n\n"
        "* spaced\n\n"
        "1. first\n"
        "3. wrong\n"
    )
    hits = "\n".join(check_md.lint_bytes(bad.encode("utf-8")))
    assert "plain number wrapped in backticks (`3`)" in hits
    assert "double-wrapped quoted string" in hits
    assert "backtick-wrapped link label (`notes.md`)" in hits
    assert "HTML entity outside code" in hits
    assert "Unicode arrow outside code" in hits
    assert "delimiter must use exactly 3 hyphens" in hits
    assert "unescaped pipe inside table inline code" in hits
    assert "empty table cell must use two spaces (not dash)" in hits
    assert "table column count 1 != 2" in hits
    assert "use - for unordered list" in hits
    assert "blank line between list items" in hits
    assert "expected ordered item 2., got 3." in hits


def test_escaped_backslash_before_pipe_and_valid_iso_month() -> None:
    doc = (
        "# Doc\n\n"
        "Month token `2026-03` stays allowed.\n\n"
        "| A | B |\n"
        "| --- | --- |\n"
        "| `a\\|b` | `-` |\n"
        "| path\\\\ | ok |\n"
    )
    assert check_md.lint_bytes(doc.encode("utf-8")) == []


def test_report_spans_flags_plain_words_and_skips_identifiers() -> None:
    doc = "# Doc\n\nUse `draft mode`, `STATUS`, `check_md.py`, and `my_func`.\n"
    hits = check_md.report_advisory_spans(doc.encode("utf-8"))
    assert any("`draft mode`" in h for h in hits)
    assert any("`STATUS`" in h for h in hits)
    assert not any("check_md.py" in h for h in hits)
    assert not any("my_func" in h for h in hits)


def test_check_links_validates_local_targets_and_ignores_external_or_code(tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text("# Notes\n", encoding="utf-8")
    (tmp_path / "space doc.md").write_text("# Space\n", encoding="utf-8")
    target = tmp_path / "index.md"
    target.write_text(
        "# Index\n\n"
        "Valid [notes](notes.md#intro) and [space](<space doc.md>) and [web](https://example.com).\n"
        "Inline code `[skip](missing_code.md)` and placeholder [p](docs/{name}.md).\n"
        "Broken [bad](missing.md) and ref [r1].\n\n"
        "[r1]: absent.md\n",
        encoding="utf-8",
    )
    hits = check_md.check_links(target)
    assert hits == [
        "L5: broken local link 'missing.md'",
        "L7: broken local link 'absent.md'",
    ]


def test_check_invariant_allows_mechanical_cleanup_and_rejects_meaning_change() -> None:
    old = (
        "---\n"
        "name: test\n"
        "---\n"
        "Title\n"
        "=====\n"
        "\n"
        "Keep `3` and `\"ok\"` with &amp; → next.\n"
        "\n"
        "---\n"
        "\n"
        "* item a\n"
        "1. step\n"
        "3. step two\n"
        "\n"
        "```\n"
        "echo hi\n"
        "```\n"
    ).encode("utf-8")
    good_new = (
        "---\n"
        "name: test\n"
        "---\n"
        "\n"
        "# Title\n"
        "\n"
        "Keep 3 and \"ok\" with & -> next.\n"
        "\n"
        "- item a\n"
        "1. step\n"
        "2. step two\n"
        "\n"
        "```bash\n"
        "echo hi\n"
        "```\n"
    ).encode("utf-8")
    assert check_md.check_invariant(old, good_new) == []

    bad_new = good_new.replace(b"Keep 3", b"Keep 4")
    assert check_md.check_invariant(old, bad_new)


def test_check_parity_and_cli_exit_codes(tmp_path: Path) -> None:
    a = tmp_path / "a.md"
    b = tmp_path / "b.md"
    a.write_bytes(b"---\nname: a\n---\n\n# Hi\r\n")
    b.write_bytes(b"---\nname: b\n---\n\n# Hi\n")
    assert check_md.main(["--check-parity", str(a), str(b)]) == 1
    assert check_md.main(["--check-parity", "--body-only", "--ignore-eol", str(a), str(b)]) == 0
    assert check_md.main(["--check-links", "--report-spans", str(a)]) == 1
    assert check_md.main(["--body-only", str(a)]) == 1
    assert check_md.main([str(b)]) == 0
    bad = tmp_path / "bad.md"
    bad.write_bytes(b"# Title\n\nPlain `2`.\n")
    assert check_md.main([str(bad)]) == 1
    assert check_md.main(["--report-spans", str(tmp_path / "adv.md")]) == 1  # missing file
    adv = tmp_path / "adv.md"
    adv.write_text("# Title\n\nUse `STATUS` here.\n", encoding="utf-8")
    assert check_md.main(["--report-spans", str(adv)]) == 0
    assert check_md.main(["--check-invariant", str(a)]) == 1
    assert check_md.main([]) == 1
    non_utf8 = tmp_path / "latin.md"
    non_utf8.write_bytes(b"\xff\xfe")
    assert check_md.main([str(non_utf8)]) == 1
    same_fmt = tmp_path / "fmt.md"
    same_fmt.write_bytes(b"\xef\xbb\xbf# Title\n")
    clean_fmt = tmp_path / "fmt_clean.md"
    clean_fmt.write_bytes(b"# Title\n")
    assert check_md.main(["--check-invariant", str(same_fmt), str(clean_fmt)]) == 0
    assert check_md.main(["--check-invariant", str(clean_fmt), str(same_fmt)]) == 1


def test_consecutive_tables_vs_blank_line_inside_table() -> None:
    two_tables = (
        "# Doc\n\n"
        "| A | B |\n"
        "| --- | --- |\n"
        "| 1 | 2 |\n\n"
        "| C | D |\n"
        "| --- | --- |\n"
        "| 3 | 4 |\n"
    )
    assert check_md.lint_bytes(two_tables.encode("utf-8")) == []

    broken_table = (
        "# Doc\n\n"
        "| A | B |\n"
        "| --- | --- |\n"
        "| 1 | 2 |\n\n"
        "| 3 | 4 |\n"
    )
    hits = "\n".join(check_md.lint_bytes(broken_table.encode("utf-8")))
    assert "blank line inside table" in hits


def test_spaced_emphasis_table_double_spaces_and_escaped_backslash_pipe() -> None:
    bad = (
        "# Doc\n\n"
        "Bad **bold ** and ** bold** and *italic * and * italic* and * italic *.\n\n"
        "| A | B |\n"
        "| --- | --- |\n"
        "| a  b | ok |\n"
        "| path\\\\| ok |\n"
    )
    hits = check_md.lint_bytes(bad.encode("utf-8"))
    assert any("L3: malformed or spaced emphasis" in h for h in hits)
    assert any("L7: multiple consecutive spaces" in h for h in hits)
    assert any("L8: unspaced table pipe" in h for h in hits)

    for variant in ("**bold **", "** bold**", "*italic *", "* italic*", "* italic *", "****"):
        assert check_md.lint_bytes(f"# Doc\n\nText {variant}.\n".encode("utf-8")), variant

    ok = (
        "# Doc\n\n"
        "Compute 2 * 3 * 4 with **bold** and *italic*.\n\n"
        "- item one\n"
        "- item two\n\n"
        "| Col A | Col B |\n"
        "| --- | --- |\n"
        "| foo* | bar* |\n"
    )
    assert check_md.lint_bytes(ok.encode("utf-8")) == []

    bad_table_em = (
        "# Doc\n\n"
        "| Col A | Col B |\n"
        "| --- | --- |\n"
        "| **bold ** | ok |\n"
        "| * spaced * | ok |\n"
    )
    table_hits = check_md.lint_bytes(bad_table_em.encode("utf-8"))
    assert any("L5: malformed or spaced emphasis" in h for h in table_hits)
    assert any("L6: malformed or spaced emphasis" in h for h in table_hits)


def test_check_links_schemes_encoding_titles_and_fences(tmp_path: Path) -> None:
    (tmp_path / "space doc.md").write_text("# Space\n", encoding="utf-8")
    target = tmp_path / "doc.md"
    file_uri = "file" + ":///tmp/x"
    target.write_text(
        "# Doc\n\n"
        f"[web](HTTPS://example.com) [mail](MAILTO:a@example.com) [uri]({file_uri})\n"
        "[enc](space%20doc.md) [titled](<space doc.md> \"Title\")\n\n"
        "```markdown\n"
        "[ignore](not_a_real_file.md)\n"
        "```\n",
        encoding="utf-8",
    )
    assert check_md.check_links(target) == []


def test_check_invariant_table_cleanup_and_bom_removal() -> None:
    old = (
        "\ufeff---\n"
        "name: tbl\n"
        "---\n\n"
        "|A|B|\n"
        "|:----|---:|\n"
        "|`a|b`|-|\n"
        "|path\\\\|ok|\n"
    ).encode("utf-8")
    new = (
        "---\n"
        "name: tbl\n"
        "---\n\n"
        "| A | B |\n"
        "| :--- | ---: |\n"
        "| `a\\|b` |  |\n"
        "| path\\\\ | ok |\n"
    ).encode("utf-8")
    assert check_md.check_invariant(old, new) == []
    assert check_md.check_invariant(new, old)
    bad_align = new.replace(b"| :--- | ---: |", b"| --- | ---: |")
    assert check_md.check_invariant(old, bad_align)


def test_vietnamese_crlf_fences_and_multi_backtick_spans() -> None:
    doc = "---\nname: demo\n---\n\n# Title\n\nGiải thích rõ ràng chưa hiểu.\n"
    assert check_md.lint_bytes(doc.encode("utf-8")) == []
    assert check_md.lint_bytes(doc.replace("\n", "\r\n").encode("utf-8")) == []
    assert any("consecutive blank lines" in h for h in check_md.lint_bytes(b"---\na: 1\n---\n\n\n# Hi\n"))
    assert check_md.lint_bytes("````markdown\n```text\na\tb  c\n---\n```\n````\n".encode("utf-8")) == []
    assert check_md.lint_bytes('Show `` `1` `` and `` `"x"` `` cleanly.\n'.encode("utf-8")) == []
    assert check_md.lint_bytes("Wrap ````` ````markdown ````` safely.\n".encode("utf-8")) == []
    assert any("empty" in h for h in check_md.lint_bytes(b"Bad ``   `` span.\n"))
    line_start = check_md.lint_bytes(b"```foo``` is literal.\n\nPlain `0`.\n")
    assert not any("fence" in h for h in line_start)
    assert any("plain number" in h for h in line_start)


def test_whitespace_invisible_chars_and_list_counter_regressions() -> None:
    for raw, needle in (
        (b"Hello \n", "trailing whitespace"),
        (b"Hello\tworld\n", "tab character"),
        (b"Hello  world\n", "multiple consecutive spaces"),
        (b"One\n\n\nTwo\n", "consecutive blank lines"),
        (b"One\n\n***\n\nTwo\n", "thematic break"),
        (b"One\n\n___\n\nTwo\n", "thematic break"),
        (b"Title\n===\n", "setext heading underline"),
        (b"#Title\n", "heading missing space"),
        (b"# Title #\n", "closing #"),
        (b"Text\n## Sub\n", "missing blank line before heading"),
        (b"## Sub\nText\n", "missing blank line after heading"),
        (b"+ item\n", "use - for unordered list"),
        (b"-  item\n", "multiple spaces after list marker"),
        (b"1.  item\n", "multiple spaces after list marker"),
        (b"1. First\n\n- Bullet\n\n2. Second\n", "expected ordered item 1., got 2."),
        (b"1. outer\n   1. inner\n  outer cont\n   2. stale\n", "expected ordered item 1., got 2."),
        (b"1. first\n   - sub\n\n2. second\n", "blank line between list items"),
        ("A\u00a0B\n".encode("utf-8"), "invisible space"),
        ("A\u200bB\n".encode("utf-8"), "invisible space"),
    ):
        assert any(needle in h for h in check_md.lint_bytes(raw)), (raw, needle)
    across = b"1. First\n\n```bash\necho hi\n```\n\n2. Second\n\n| A |\n| --- |\n| 1 |\n\n3. Third\n"
    assert check_md.lint_bytes(across) == []
    assert check_md.lint_bytes("Allow `&amp;`, `→`, and `**bold**` inside code.\n".encode("utf-8")) == []
    assert check_md.lint_bytes(b"Pipe `|` outside table is ok.\n") == []
    assert check_md.lint_bytes(b"Literal \\`0\\` is ok.\n") == []
    assert check_md.lint_bytes(b"Backslash span `\\` works.\n") == []


def test_table_boundaries_and_backtick_link_label_edge_cases() -> None:
    for bad_tbl in (
        b"| A  | B |\n| --- | --- |\n",
        b"| A | B |\n| -- | --- |\n",
        b"| A | B |\n| --- | --- |\n| x ||\n",
        b"| A | B |\n| --- | --- |\n| x | |\n",
        b"| A | B |\n| --- | --- |\n| x |   |\n",
        b"Intro\n| A | B |\n| --- | --- |\n",
        b"| A | B |\n| --- | --- |\nOutro\n",
        b"| A | B\n| --- | --- |\n",
        b"| A | B |\n|  |  |\n| 1 | 2 |\n",
        b"| A | B |\n| : | : |\n| 1 | 2 |\n",
        b"| A | B |\n",
    ):
        assert check_md.lint_bytes(bad_tbl), bad_tbl

    for bad_tok in ("0", "1–2", "1-2", "0.01", "100%", "<= 9", "== 0", "2020-2026", '"text"', "'text'", " "):
        assert check_md.lint_bytes(f"Value `{bad_tok}` here.\n".encode("utf-8")), bad_tok
    for ok_tok in ("01", "001", "2026-12", "192.168.1.1", "0.0.0.0/0", "0x1F", "UTF-8", "always_on"):
        assert check_md.lint_bytes(f"Token `{ok_tok}` here.\n".encode("utf-8")) == [], ok_tok

    for bad_link in (
        "See [`docs/hooks`](https://example.com/hooks).\n",
        "See [`foo`](https://example.com/a_(b)).\n",
        'See [`foo`](bar.md "a \\" (b").\n',
        "See [`foo`](<a)b>).\n",
        "See [[`nested`](a.md)].\n",
        "Even \\\\[`foo`](bar.md).\n",
        "Escaped bang \\![`alt`](img.png).\n",
        "Empty [`x`]().\n",
    ):
        assert any("backtick-wrapped link label" in h for h in check_md.lint_bytes(bad_link.encode("utf-8"))), bad_link

    for ok_link in (
        "Mixed [`RemoteTrigger` input reference](https://example.com).\n",
        "Mixed [self-paced `/loop`](https://example.com).\n",
        "Escaped \\[`foo`](bar.md) stays ok.\n",
        "Image ![`alt`](img.png) stays ok.\n",
        "Even image \\\\![`alt`](img.png) stays ok.\n",
        "Incomplete [`foo`](bar stays ok.\n",
        "```markdown\n[`inside`](fence.md)\n```\n",
    ):
        assert check_md.lint_bytes(ok_link.encode("utf-8")) == [], ok_link


def test_invariance_semantic_and_escape_regressions() -> None:
    for old, new in (
        ("You MUST stop.\n", "You SHOULD stop.\n"),
        ("Line 1\nLine 2\n", "Line 1\n"),
        ("---\na: 1\n---\n\nHi\n", "---\na: 2\n---\n\nHi\n"),
        ("```py\nx = 1\n```\n", "```py\nx = 2\n```\n"),
        ("```python\nx = 1\n```\n", "```bash\nx = 1\n```\n"),
        ("## Title\n", "### Title\n"),
        ("Say `foo`.\n", 'Say "foo.\n'),
        ("Say foo.\n", 'Say "foo".\n'),
        ("Use `|  |` cell.\n", "Use `| |` cell.\n"),
        ("Use `a    b`.\n", "Use `a b`.\n"),
        ("Keep \\`foo\\`.\n", "Keep \\foo\\.\n"),
        ("## C#\n", "## C\n"),
        ("| a \\| b |\n", "| a \\\\| b |\n"),
    ):
        assert check_md.check_invariant(old.encode("utf-8"), new.encode("utf-8")), (old, new)

    assert check_md.check_invariant(b"Use  `|  |`  cell.\n", b"Use `|  |` cell.\n") == []
    assert check_md.check_invariant(b"# Head\n---\n\nBody\n", b"# Head\n\nBody\n") == []
    assert check_md.check_invariant(b"- item\n---\n\nBody\n", b"- item\n\nBody\n") == []
    inv_hits = check_md.check_invariant(b"Head\n===\n\n---\n\nKeep\n\nChanged `3`.\n", b"# Head\n\nKeep\n\nChanged 4.\n")
    assert inv_hits and inv_hits[0].startswith("L5:")
    assert not hasattr(check_md, "SETEXT_RE")


def test_check_links_balanced_parens_titles_and_absolute_paths(tmp_path: Path) -> None:
    (tmp_path / "notes_(v2).md").write_text("# V2\n", encoding="utf-8")
    (tmp_path / "plain.md").write_text("# Plain\n", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "child.md").write_text("# Child\n", encoding="utf-8")
    doc = tmp_path / "links.md"
    doc.write_text(
        "# Links\n\n"
        "Good [v2](notes_(v2).md) and [titled](plain.md \"a (b) c\") and [ang](<notes_(v2).md> \"x)y\").\n"
        "Missing [gone](missing_(v2).md).\n"
        "Abs [posix](/etc/passwd) and [win](C:/Windows/win.ini) and [winb](C:\\temp\\a.md).\n"
        "DriveRel [root](<\\Windows\\win.ini>) and [drv](D:foo.md) and [rel](sub/child.md).\n"
        "EscTitle [d](plain.md \"a \\\" (b)\") and [s](plain.md 'a \\' (b)') and [ae](<notes_(v2).md> \"x\\\"y\").\n",
        encoding="utf-8",
    )
    assert check_md._is_non_relative_local("sub\\child.md") is False
    assert check_md.check_links(doc) == [
        "L4: broken local link 'missing_(v2).md'",
        "L5: non-relative local link '/etc/passwd'",
        "L5: non-relative local link 'C:/Windows/win.ini'",
        "L5: non-relative local link 'C:\\temp\\a.md'",
        "L6: non-relative local link '\\Windows\\win.ini'",
        "L6: non-relative local link 'D:foo.md'",
    ]

