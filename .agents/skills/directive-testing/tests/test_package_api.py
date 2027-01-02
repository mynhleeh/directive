from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_domain_logic_is_importable_from_shared_package() -> None:
    from directive_testing.casebook import materialize_cases
    from directive_testing.grading import grade
    from directive_testing.host_antigravity import inspect_session_evidence
    from directive_testing.runner import create_run_record
    from directive_testing.reporting import render
    from directive_testing.dependencies import build_dependency_graph
    from directive_testing.manifest import create_manifest
    from directive_testing.push import check_push

    assert all(
        callable(item)
        for item in (
            materialize_cases,
            grade,
            inspect_session_evidence,
            create_run_record,
            render,
            build_dependency_graph,
            create_manifest,
            check_push,
        )
    )
