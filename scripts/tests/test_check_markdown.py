"""Unit tests for scripts/check_markdown.py."""

import ast
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import scripts.check_markdown as cm

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "check_markdown.py"


class TestLintBytes(unittest.TestCase):
    def _assert_fails(self, raw: bytes, needle: str) -> None:
        hits = cm.lint_bytes(raw)
        self.assertTrue(any(needle in h for h in hits), f"Expected {needle!r} in {hits}")

    def test_valid_minimal_lf_and_crlf_with_vietnamese(self):
        doc = "---\nname: demo\n---\n\n# Title\n\nGiải thích rõ ràng chưa hiểu.\n"
        self.assertEqual(cm.lint_bytes(doc.encode("utf-8")), [])
        crlf_doc = doc.replace("\n", "\r\n")
        self.assertEqual(cm.lint_bytes(crlf_doc.encode("utf-8")), [])

    def test_valid_no_frontmatter_and_blank_line_after_frontmatter(self):
        self.assertEqual(cm.lint_bytes(b"# Hello\n\nWorld.\n"), [])
        self.assertEqual(cm.lint_bytes(b"---\na: 1\n---\n\n# Hello\n"), [])
        self._assert_fails(b"---\na: 1\n---\n\n\n# Hello\n", "two or more consecutive blank lines")

    def test_file_boundary_failures(self):
        self._assert_fails(b"\xef\xbb\xbf# Title\n", "UTF-8 BOM")
        self._assert_fails(b"# Title\r\n\nLine.\n", "line endings")
        self._assert_fails(b"# Title\rLine.\n", "line endings")
        self._assert_fails(b"# Title\r", "line endings")
        self._assert_fails(b"\n# Title\n", "leading blank line")
        self._assert_fails(b"# Title", "exactly one newline")
        self._assert_fails(b"# Title\n\n", "exactly one newline")

    def test_whitespace_and_block_failures(self):
        self._assert_fails(b"Hello \n", "trailing whitespace")
        self._assert_fails(b"Hello\tworld\n", "tab character")
        self._assert_fails(b"Hello  world\n", "multiple consecutive spaces")
        self._assert_fails(b"One\n\n\nTwo\n", "two or more consecutive blank lines")
        self._assert_fails(b"One\n\n---\n\nTwo\n", "thematic break")
        self._assert_fails(b"One\n\n***\n\nTwo\n", "thematic break")
        self._assert_fails(b"One\n\n___\n\nTwo\n", "thematic break")
        self._assert_fails(b"Title\n===\n", "setext heading underline")

    def test_fence_rules_and_four_backtick_nesting(self):
        self._assert_fails(b"~~~text\nhi\n~~~\n", "tilde code fence")
        self._assert_fails(b"```\nhi\n```\n", "missing language tag")
        self._assert_fails(b"```text\nhi\n", "unclosed code fence")
        self._assert_fails(b"Intro:\n```text\nhi\n```\n", "missing blank line before code fence")
        self._assert_fails(b"```text\nhi\n```\nOutro.\n", "missing blank line after code fence")
        nested = "````markdown\n```text\nhi\n```\n````\n"
        self.assertEqual(cm.lint_bytes(nested.encode("utf-8")), [])
        tab_in_fence = "```text\na\tb  c\n---\n```\n"
        self.assertEqual(cm.lint_bytes(tab_in_fence.encode("utf-8")), [])

    def test_multi_backtick_inline_span(self):
        doc = 'Show `` `1` `` and `` `"x"` `` cleanly.\n'
        self.assertEqual(cm.lint_bytes(doc.encode("utf-8")), [])
        doc2 = "Wrap in ````` ````markdown ````` safely.\n"
        self.assertEqual(cm.lint_bytes(doc2.encode("utf-8")), [])

    def test_heading_rules(self):
        self._assert_fails(b"#Title\n", "heading missing space")
        self._assert_fails(b"# Title #\n", "closing #")
        self._assert_fails(b"Text\n## Sub\n", "missing blank line before heading")
        self._assert_fails(b"## Sub\nText\n", "missing blank line after heading")
        self._assert_fails(b"# Top\n\n## Sub\n\n#### Deep\n", "heading jump")
        self.assertEqual(cm.lint_bytes(b"# Top\n\n## Sub\n\n### Child\n"), [])

    def test_list_rules_and_nested_ordered_lists(self):
        self._assert_fails(b"* item\n", "use - for unordered list")
        self._assert_fails(b"+ item\n", "use - for unordered list")
        self._assert_fails(b"-  item\n", "multiple spaces after list marker")
        self._assert_fails(b"1.  item\n", "multiple spaces after list marker")
        self._assert_fails(b"- one\n\n- two\n", "blank line between list items")
        self._assert_fails(b"1. one\n\n2. two\n", "blank line between list items")
        self._assert_fails(b"1. one\n3. three\n", "expected ordered item 2., got 3.")
        nested = (
            "1. First item\n"
            "   continuation line\n"
            "   - sub a\n"
            "   - sub b\n"
            "2. Second item\n"
        )
        self.assertEqual(cm.lint_bytes(nested.encode("utf-8")), [])
        across_blocks = (
            "1. First\n\n```bash\necho hi\n```\n\n2. Second\n\n"
            "| A |\n| --- |\n| 1 |\n\n3. Third\n"
        )
        self.assertEqual(cm.lint_bytes(across_blocks.encode("utf-8")), [])
        jump_after_fence = "1. First\n\n```bash\necho hi\n```\n\n3. Third\n"
        self._assert_fails(jump_after_fence.encode("utf-8"), "expected ordered item 2., got 3.")

    def test_table_rules_and_pipes_in_inline_code(self):
        valid = "| A | B |\n| --- | --- |\n| x |  |\n| `a \\| b` | c |\n"
        self.assertEqual(cm.lint_bytes(valid.encode("utf-8")), [])
        self.assertEqual(cm.lint_bytes(b"Pipe `|` outside table is ok.\n"), [])
        self._assert_fails(b"| A  | B |\n| --- | --- |\n", "padded table pipe")
        self._assert_fails(b"|a|b|\n| --- | --- |\n", "unspaced table pipe")
        self._assert_fails(b"| A | B |\n| ---- | --- |\n", "exactly 3 hyphens")
        self._assert_fails(b"| A | B |\n| -- | --- |\n", "exactly 3 hyphens")
        self._assert_fails(b"| A | B |\n| --- | --- |\n| x ||\n", "empty table cell")
        self._assert_fails(b"| A | B |\n| --- | --- |\n| x | |\n", "empty table cell")
        self._assert_fails(b"| A | B |\n| --- | --- |\n| x |   |\n", "empty table cell")
        self._assert_fails(b"Intro\n| A | B |\n| --- | --- |\n", "missing blank line before table")
        self._assert_fails(b"| A | B |\n| --- | --- |\nOutro\n", "missing blank line after table")
        self._assert_fails(b"| A | B |\n| --- | --- |\n\n| 1 | 2 |\n", "blank line inside table")
        self._assert_fails(b"| A | B\n| --- | --- |\n", "missing closing pipe")
        self._assert_fails(b"| A | B |\n| --- | --- |\n| 1 |\n", "table column count")
        pipe_hits = "\n".join(cm.lint_bytes(b"| A | B |\n| --- | --- |\n| `a | b` | c |\n"))
        self.assertIn("unescaped pipe inside table inline code", pipe_hits)
        self.assertIn("table column count", pipe_hits)

    def test_characters_and_emphasis(self):
        self._assert_fails(b"A &amp; B\n", "HTML entity")
        self._assert_fails(b"A &#124; B\n", "HTML entity")
        self._assert_fails("A → B\n".encode("utf-8"), "Unicode arrow")
        self._assert_fails("A ⇒ B\n".encode("utf-8"), "Unicode arrow")
        self._assert_fails("A\u00a0B\n".encode("utf-8"), "invisible space")
        self._assert_fails("A\u200bB\n".encode("utf-8"), "invisible space")
        self._assert_fails(b"Bad ** bold**.\n", "malformed bold")
        self._assert_fails(b"Empty ****.\n", "malformed bold")
        ok = "Allow `&amp;` and `→` and `**bold**` inside code.\n"
        self.assertEqual(cm.lint_bytes(ok.encode("utf-8")), [])

    def test_inline_code_hard_checks(self):
        bad_tokens = [
            ("0", "plain number"), ("1–2", "plain number"), ("1-2", "plain number"),
            ("0.01", "plain number"), ("100%", "plain number"), ("<= 9", "plain number"),
            ("== 0", "plain number"), ("2020-2026", "plain number"),
            ('"text"', "double-wrapped"), ("'text'", "double-wrapped"), (" ", "empty"),
        ]
        for tok, needle in bad_tokens:
            with self.subTest(tok=tok):
                self._assert_fails(f"Value `{tok}` here.\n".encode("utf-8"), needle)
        good_tokens = [
            "01", "001", "2026-03", "2026-12", "192.168.1.1", "0.0.0.0/0", "0x1F",
            "UTF-8", "README.md", "read_file", "--check", "always_on",
        ]
        for tok in good_tokens:
            with self.subTest(tok=tok):
                line = f"Token `{tok}` here.\n".encode("utf-8")
                self.assertEqual(cm.lint_bytes(line), [], f"Unexpected failure for `{tok}`")

    def test_backtick_wrapped_link_labels(self):
        bad_lines = [
            "See [`guide.md`](guide.md).\n",
            "[`guide.md`](guide.md).\n",
            "| H |\n| --- |\n| [`owned`](owned/) |\n",
            "See [`docs/hooks`](https://example.com/hooks).\n",
            "See [`foo`](https://example.com/a_(b)).\n",
            "See [`foo`](https://example.com/a\\\\).\n",
            'See [`foo`](bar.md "a (b").\n',
            "See [`foo`](bar.md 'a (b').\n",
            'See [`foo`](bar.md "a \\" (b").\n',
            "See [`foo`](<a)b>).\n",
            'See [`foo`](<a)b> "c (d").\n',
            "See [[`nested`](a.md)].\n",
            "Adjacent `x`[`y`](z.md).\n",
            "Even \\\\[`foo`](bar.md).\n",
            "Escaped bang \\![`alt`](img.png).\n",
            "Empty [`x`]().\n",
        ]
        for line in bad_lines:
            with self.subTest(bad=line):
                self._assert_fails(line.encode("utf-8"), "backtick-wrapped link label")
        good_lines = [
            "See [guide.md](guide.md).\n",
            "Quoted `[text](url)` stays ok.\n",
            "Double `` [`guide.md`](guide.md) `` example stays ok.\n",
            "See `code` and [label](url).\n",
            "Mixed [`RemoteTrigger` input reference](https://example.com).\n",
            "Mixed [self-paced `/loop`](https://example.com).\n",
            "Escaped \\[`foo`](bar.md) stays ok.\n",
            "Image ![`alt`](img.png) stays ok.\n",
            "Even image \\\\![`alt`](img.png) stays ok.\n",
            "Incomplete [`foo`](bar stays ok.\n",
            "Incomplete [`foo`](https://example.com/a_(b).\n",
            "Incomplete [`foo`](bar\\).\n",
            "Incomplete [`foo`](bar (note).\n",
            "Incomplete [`foo`](bar and `)` later.\n",
            'Incomplete [`foo`](bar.md "a)b\n',
            "Incomplete [`foo`](<a)b\n",
            "```markdown\n[`inside`](fence.md)\n```\n",
        ]
        for line in good_lines:
            with self.subTest(good=line):
                self.assertEqual(cm.lint_bytes(line.encode("utf-8")), [], f"Unexpected failure for {line!r}")


class TestReportAdvisorySpans(unittest.TestCase):
    def test_flags_plain_words_phrases_and_caps_only_advisory(self):
        doc = b"See `Evidence`, `Review Loop`, `LEARN`, and `read_file`.\n"
        self.assertEqual(cm.lint_bytes(doc), [])
        hits = cm.report_advisory_spans(doc)
        joined = "\n".join(hits)
        self.assertIn("Evidence", joined)
        self.assertIn("Review Loop", joined)
        self.assertIn("LEARN", joined)
        self.assertNotIn("read_file", joined)


class TestCheckInvariant(unittest.TestCase):
    def test_allowed_inline_wrapper_and_mechanical_edits_pass(self):
        cases = [
            ("Use `3` modes.\n", "Use 3 modes.\n"),
            ("Say `giải thích` now.\n", 'Say "giải thích" now.\n'),
            ("See `Core Charter`.\n", "See *Core Charter*.\n"),
            ("Click `Save`.\n", "Click **Save**.\n"),
            ("See [`guide.md`](guide.md).\n", "See [guide.md](guide.md).\n"),
            ('Use `"text"` here.\n', 'Use "text" here.\n'),
            ("Use `'text'` here.\n", "Use 'text' here.\n"),
            ('Use `"text"` here.\n', "Use text here.\n"),
            ('Use `"text"` here.\n', "Use *text* here.\n"),
            ('Set `"none"` here.\n', "Set `none` here.\n"),
            ("* one\n+ two\n", "- one\n- two\n"),
            ("1. a\n    - sub\n3. b\n", "1. a\n   - sub\n2. b\n"),
            ("## Title ##\n", "## Title\n"),
            ("##Title\n", "## Title\n"),
            ("Title\n===\n", "# Title\n"),
            ("Sub\n---\n", "## Sub\n"),
            ("A\n\n---\n\nB\n", "A\n\nB\n"),
            ("| A | B |\n| ---- | -- |\n| `x | y` | — |\n", "| A | B |\n| --- | --- |\n| `x \\| y` |  |\n"),
            ("|a|b|\n| --- | --- |\n", "| a | b |\n| --- | --- |\n"),
            ("A &amp; B → C ⇒ D\n", "A & B -> C -> D\n"),
            ("~~~text\nhi\n~~~\n", "```text\nhi\n```\n"),
            ("```\necho hi\n```\n", "```bash\necho hi\n```\n"),
            ("Hello\r\n\r\nWorld\r\n", "Hello\nWorld\n"),
            ("```text\na\n```\n\n---\n\n```text\nb\n```\n", "```text\na\n```\n\n```text\nb\n```\n"),
        ]
        for old, new in cases:
            with self.subTest(old=old, new=new):
                self.assertEqual(cm.check_invariant(old.encode("utf-8"), new.encode("utf-8")), [])

    def test_semantic_and_unmatched_edits_fail(self):
        cases = [
            ("You MUST stop.\n", "You SHOULD stop.\n"),
            ("Use `3` modes.\n", "Use `4` modes.\n"),
            ("Line 1\nLine 2\n", "Line 1\n"),
            ("---\na: 1\n---\n\nHi\n", "---\na: 2\n---\n\nHi\n"),
            ("```py\nx = 1\n```\n", "```py\nx = 2\n```\n"),
            ("```python\nx = 1\n```\n", "```bash\nx = 1\n```\n"),
            ("## Title\n", "### Title\n"),
            ("Say `foo`.\n", 'Say "foo.\n'),
            ("Say `foo`.\n", "Say **foo*.\n"),
            ("Say foo.\n", 'Say "foo".\n'),
        ]
        for old, new in cases:
            with self.subTest(old=old, new=new):
                self.assertTrue(cm.check_invariant(old.encode("utf-8"), new.encode("utf-8")))


class TestCheckParity(unittest.TestCase):
    def test_exact_ignore_eol_and_body_only(self):
        a = "---\na: 1\n---\n\n# Body\nXin chào.\n".encode("utf-8")
        b_crlf = a.replace(b"\n", b"\r\n")
        c_fm = "---\na: 2\n---\n\n# Body\nXin chào.\n".encode("utf-8")
        d_body = "---\na: 1\n---\n\n# Changed\nXin chào.\n".encode("utf-8")
        self.assertEqual(cm.check_parity(a, a), [])
        self.assertTrue(cm.check_parity(a, b_crlf))
        self.assertEqual(cm.check_parity(a, b_crlf, ignore_eol=True), [])
        self.assertTrue(cm.check_parity(a, c_fm))
        self.assertEqual(cm.check_parity(a, c_fm, body_only=True), [])
        self.assertTrue(cm.check_parity(a, d_body, body_only=True, ignore_eol=True))


class TestCli(unittest.TestCase):
    def test_cli_modes_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_ok = Path(tmp) / "ok.md"
            p_bad = Path(tmp) / "bad.md"
            p_old = Path(tmp) / "old.md"
            p_ok.write_bytes(b"# Hi\n\nUse `read_file` and 3 steps.\n")
            p_bad.write_bytes(b"# Hi\n\nUse `3` steps.\n")
            p_old.write_bytes(b"# Hi\n\nUse `read_file` and `3` steps.\n")
            with patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(cm.main([str(p_ok)]), 0)
                self.assertEqual(cm.main([str(p_bad)]), 1)
                self.assertEqual(cm.main(["--report-spans", str(p_ok)]), 0)
                self.assertEqual(cm.main(["--check-invariant", str(p_old), str(p_ok)]), 0)
                self.assertEqual(cm.main(["--check-invariant", str(p_old), str(p_bad)]), 1)
                self.assertEqual(cm.main(["--check-parity", str(p_ok), str(p_ok)]), 0)
                self.assertEqual(cm.main(["--check-parity", str(p_ok), str(p_bad)]), 1)
                self.assertEqual(cm.main(["--check-invariant", str(p_ok)]), 1)


class TestReviewerRegressions(unittest.TestCase):
    def test_top_level_bullet_resets_ordered_counter(self):
        doc_ok = b"1. First\n\n- Bullet\n\n1. New\n"
        self.assertEqual(cm.lint_bytes(doc_ok), [])
        doc_bad = b"1. First\n\n- Bullet\n\n2. Second\n"
        self.assertTrue(any("expected ordered item 1., got 2." in h for h in cm.lint_bytes(doc_bad)))

    def test_hyphenless_delimiter_and_single_row_table_fail(self):
        for bad in [
            b"| A | B |\n|  |  |\n| 1 | 2 |\n",
            b"| A | B |\n| : | : |\n| 1 | 2 |\n",
            b"| A | B |\n",
        ]:
            with self.subTest(bad=bad):
                self.assertTrue(cm.lint_bytes(bad))
        self.assertTrue(cm.check_invariant(b"| A | B |\n| --- | --- |\n", b"| A | B |\n|  |  |\n"))

    def test_invariance_preserves_repeated_spaces_inside_inline_code(self):
        self.assertTrue(cm.check_invariant(b"Use `|  |` cell.\n", b"Use `| |` cell.\n"))
        self.assertTrue(cm.check_invariant(b"Use `a    b`.\n", b"Use `a b`.\n"))
        self.assertEqual(cm.check_invariant(b"Use  `|  |`  cell.\n", b"Use `|  |` cell.\n"), [])

    def test_line_start_multi_backtick_span_not_fence(self):
        doc = b"```foo``` is literal.\n\nPlain text with `0` error.\n"
        hits = cm.lint_bytes(doc)
        self.assertFalse(any("fence" in h for h in hits), hits)
        self.assertTrue(any("plain number" in h for h in hits), hits)

    def test_escaped_backticks_outside_code_spans(self):
        self.assertEqual(cm.lint_bytes(b"Literal \\`0\\` is ok.\n"), [])
        hits = cm.lint_bytes(b"One \\` tick and `0` number.\n")
        self.assertTrue(any("plain number" in h for h in hits), hits)
        self.assertTrue(cm.check_invariant(b"Keep \\`foo\\`.\n", b"Keep \\foo\\.\n"))
        self.assertEqual(cm.lint_bytes(b"Backslash span `\\` works.\n"), [])

    def test_heading_hash_without_space_and_setext_after_non_paragraph(self):
        self.assertTrue(cm.check_invariant(b"## C#\n", b"## C\n"))
        self.assertEqual(cm.check_invariant(b"# Head\n---\n\nBody\n", b"# Head\n\nBody\n"), [])
        self.assertEqual(cm.check_invariant(b"- item\n---\n\nBody\n", b"- item\n\nBody\n"), [])

    def test_escaped_table_pipe_not_doubled_in_invariance(self):
        self.assertTrue(cm.check_invariant(b"| a \\| b |\n", b"| a \\\\| b |\n"))

    def test_multi_backtick_whitespace_only_span_fails(self):
        self.assertTrue(any("empty" in h for h in cm.lint_bytes(b"Bad ``   `` span.\n")))

    def test_cli_mutual_exclusion_flag_scope_and_io_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ok.md"
            p_u16 = Path(tmp) / "u16.md"
            p.write_bytes(b"# Hi\n")
            p_u16.write_bytes("# Hi\n".encode("utf-16"))
            missing = str(Path(tmp) / "nope.md")
            with patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(cm.main(["--check-invariant", "--check-parity", str(p), str(p)]), 1)
                self.assertEqual(cm.main(["--check-invariant", "--body-only", str(p), str(p)]), 1)
                self.assertEqual(cm.main([missing]), 1)
                self.assertEqual(cm.main([str(p_u16)]), 1)
                self.assertEqual(cm.main([]), 1)
            p_crlf = Path(tmp) / "crlf.md"
            p_fm = Path(tmp) / "fm.md"
            p.write_bytes(b"---\na: 1\n---\n\n# Hi\n")
            p_crlf.write_bytes(b"---\na: 1\n---\r\n\r\n# Hi\r\n".replace(b"a: 1\n", b"a: 1\r\n").replace(b"---\n", b"---\r\n", 1))
            p_fm.write_bytes(b"---\na: 2\n---\n\n# Hi\n")
            with patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(cm.main(["--check-parity", str(p), str(p_crlf)]), 1)
                self.assertEqual(cm.main(["--check-parity", "--ignore-eol", str(p), str(p_crlf)]), 0)
                self.assertEqual(cm.main(["--check-parity", "--body-only", str(p), str(p_fm)]), 0)

    def test_minor_list_line_number_and_alignment_fixes(self):
        dedent_inner = b"1. outer\n   1. inner\n  outer cont\n   2. stale\n"
        hits = cm.lint_bytes(dedent_inner)
        self.assertTrue(any("expected ordered item 1., got 2." in h for h in hits), hits)
        blank_after_sub = b"1. first\n   - sub\n\n2. second\n"
        hits2 = cm.lint_bytes(blank_after_sub)
        self.assertTrue(any("blank line between list items" in h for h in hits2), hits2)
        old = b"Head\n===\n\n---\n\nKeep\n\nChanged `3`.\n"
        new = b"# Head\n\nKeep\n\nChanged 4.\n"
        inv_hits = cm.check_invariant(old, new)
        self.assertTrue(inv_hits and inv_hits[0].startswith("L5:"), inv_hits)
        self.assertTrue(cm.check_invariant(b"| A | B |\n| :--- | --- |\n", b"| A | B |\n| --- | ---: |\n"))
        self.assertFalse(hasattr(cm, "SETEXT_RE"))


class TestFunctionLengthCap(unittest.TestCase):
    def test_every_function_at_most_25_lines(self):
        tree = ast.parse(SCRIPT_PATH.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                span = node.end_lineno - node.lineno + 1
                self.assertLessEqual(span, 25, f"{node.name} is {span} lines")


if __name__ == "__main__":
    unittest.main()
