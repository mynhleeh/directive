from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.reporting import render


def test_report_escapes_table_delimiters_and_never_embeds_transcript_content() -> None:
    result = {
        "case_id": "CASE-01",
        "run_id": "run-01",
        "status": "BLOCKED",
        "assertions": [
            {
                "assertion_id": "A01",
                "status": "BLOCKED",
                "evidence_refs": [],
                "reason": "Transcript included | and ``` markers\nsecond line",
            }
        ],
        "transcript": "private transcript body",
    }

    markdown = render(result)

    assert "CASE-01" in markdown
    assert "Transcript included \\| and ``` markers second line" in markdown
    assert "private transcript body" not in markdown
    assert "| A01 |" not in markdown
