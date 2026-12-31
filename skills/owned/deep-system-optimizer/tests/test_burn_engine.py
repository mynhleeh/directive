"""TDD test suite for deep-system-optimizer burn_engine.py."""

import json
import os
from pathlib import Path
import sys
import time

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import burn_engine as be  # noqa: E402


def _make_sample_repo(root: Path) -> None:
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / ".git").mkdir(parents=True, exist_ok=True)
    (root / "__pycache__").mkdir(parents=True, exist_ok=True)

    (root / "README.md").write_text("# Sample Project\n", encoding="utf-8")
    (root / "src" / "main.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    (root / "src" / "utils.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (root / "tests" / "test_main.py").write_text("def test_run():\n    assert True\n", encoding="utf-8")
    (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (root / "__pycache__" / "main.cpython-314.pyc").write_bytes(b"\x00\x01\x02")
    (root / "blob.bin").write_bytes(b"x" * 120)


def test_validate_out_dir_rejects_equal_or_nested_source_paths(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()
    (source / "sub").mkdir()

    with pytest.raises(be.EngineError):
        be.validate_out_dir(source, source)

    with pytest.raises(be.EngineError):
        be.validate_out_dir(source, source / "audit")

    with pytest.raises(be.EngineError):
        be.validate_out_dir(source, source / "sub" / ".." / "nested-out")

    sibling = tmp_path / "project-audit"
    resolved = be.validate_out_dir(source, sibling)
    assert resolved == sibling.resolve()

    if os.name == "nt":
        upper_source = Path(str(source).upper())
        with pytest.raises(be.EngineError):
            be.validate_out_dir(source, upper_source / "SUB" / "nested")


def test_validate_out_dir_rejects_symlink_pointing_into_source(tmp_path: Path) -> None:
    import subprocess

    source = tmp_path / "project"
    (source / "sub").mkdir(parents=True)
    link_out = tmp_path / "out-link"
    try:
        link_out.symlink_to(source / "sub", target_is_directory=True)
    except OSError:
        if os.name == "nt":
            res = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link_out), str(source / "sub")],
                capture_output=True,
                text=True,
            )
            assert res.returncode == 0, res.stderr
        else:
            raise

    with pytest.raises(be.EngineError):
        be.validate_out_dir(source, link_out)


def test_init_scans_readonly_creates_output_structure_and_clusters(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    _make_sample_repo(source)
    out = tmp_path / "repo-audit"

    state = be.init_run(source, out, max_cluster_bytes=200, max_file_bytes=80)

    assert state["domain"] == "code-repo"
    assert (out / "state.json").is_file()
    assert (out / "README.md").is_file()
    assert (out / "index.html").is_file()
    assert (out / "manifests" / "inventory.json").is_file()
    assert (out / "manifests" / "clusters.json").is_file()
    for sub in ("logs", "audits", "findings", "proposals", "proposals/patches", "reports", "artifacts", "sandbox"):
        assert (out / sub).is_dir()

    inventory = json.loads((out / "manifests" / "inventory.json").read_text(encoding="utf-8"))
    indexed_paths = {item["path"] for item in inventory["files"]}
    assert "README.md" in indexed_paths
    assert "src/main.py" in indexed_paths
    assert "src/utils.py" in indexed_paths
    assert "tests/test_main.py" in indexed_paths
    assert ".git/HEAD" not in indexed_paths
    assert "__pycache__/main.cpython-314.pyc" not in indexed_paths
    assert "blob.bin" not in indexed_paths

    clusters = json.loads((out / "manifests" / "clusters.json").read_text(encoding="utf-8"))
    assert len(clusters["clusters"]) >= 1
    assert all(c["status"] == "pending" for c in clusters["clusters"])

    ro_result = be.verify_readonly(out)
    assert ro_result["passed"] is True


def test_verify_readonly_detects_edits_and_cache_pollution_but_warns_mtime(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    source.mkdir()
    (source / "src").mkdir()
    readme = source / "README.md"
    main_py = source / "src" / "main.py"
    utils_py = source / "src" / "utils.py"
    readme.write_text("# Clean\n", encoding="utf-8")
    main_py.write_text("def run():\n    return 1\n", encoding="utf-8")
    utils_py.write_text("def helper():\n    return 2\n", encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out)

    assert be.verify_readonly(out)["passed"] is True

    future = time.time() + 120
    os.utime(readme, (future, future))
    mtime_only = be.verify_readonly(out)
    assert mtime_only["passed"] is True
    assert "README.md" in mtime_only["mtime_warnings"]

    main_py.write_text("def run():\n    return 99\n", encoding="utf-8")
    edited = be.verify_readonly(out)
    assert edited["passed"] is False
    assert "src/main.py" in edited["modified"]

    main_py.write_text("def run():\n    return 1\n", encoding="utf-8")
    cache_dir = source / "src" / "__pycache__"
    cache_dir.mkdir()
    (cache_dir / "main.cpython-314.pyc").write_bytes(b"pyc")
    cached = be.verify_readonly(out)
    assert cached["passed"] is False
    assert "src/__pycache__" in cached["cache_dirs_created"]

    (cache_dir / "main.cpython-314.pyc").unlink()
    cache_dir.rmdir()
    stray = source / "stray.txt"
    stray.write_text("oops\n", encoding="utf-8")
    added = be.verify_readonly(out)
    assert added["passed"] is False
    assert "stray.txt" in added["added"]

    stray.unlink()
    utils_py.unlink()
    removed = be.verify_readonly(out)
    assert removed["passed"] is False
    assert "src/utils.py" in removed["removed"]


def test_resume_performs_delta_resync_and_marks_stale_findings(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    (source / "src").mkdir(parents=True)
    a_py = source / "src" / "a.py"
    b_py = source / "src" / "b.py"
    a_py.write_text("def a():\n    return 1\n", encoding="utf-8")
    b_py.write_text("def b():\n    return 2\n", encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out, max_cluster_bytes=1)

    clusters_path = out / "manifests" / "clusters.json"
    clusters_doc = json.loads(clusters_path.read_text(encoding="utf-8"))
    assert len(clusters_doc["clusters"]) == 2
    for cluster in clusters_doc["clusters"]:
        cluster["status"] = "audited"
    clusters_path.write_text(json.dumps(clusters_doc, indent=2), encoding="utf-8")

    cluster_a = next(c["cluster_id"] for c in clusters_doc["clusters"] if "src/a.py" in c["files"])
    cluster_b = next(c["cluster_id"] for c in clusters_doc["clusters"] if "src/b.py" in c["files"])

    finding_a = {
        "id": "F-001",
        "cluster_id": cluster_a,
        "severity": "medium",
        "category": "bug",
        "title": "Check a return",
        "location": "src/a.py:1",
        "evidence": "returns 1",
        "confidence": "direct",
        "status": "active",
    }
    finding_b = {
        "id": "F-002",
        "cluster_id": cluster_b,
        "severity": "low",
        "category": "style",
        "title": "Check b",
        "location": "src/b.py:1",
        "evidence": "returns 2",
        "confidence": "direct",
        "status": "active",
    }
    (out / "findings" / "findings.jsonl").write_text(
        json.dumps(finding_a) + "\n" + json.dumps(finding_b) + "\n",
        encoding="utf-8",
    )

    a_py.write_text("def a():\n    return 42\n", encoding="utf-8")
    (source / "src" / "c.py").write_text("def c():\n    return 3\n", encoding="utf-8")

    resumed = be.resume_run(out)

    updated_clusters = {
        c["cluster_id"]: c for c in json.loads(clusters_path.read_text(encoding="utf-8"))["clusters"]
    }
    assert updated_clusters[cluster_a]["status"] == "pending"
    assert updated_clusters[cluster_b]["status"] == "audited"
    assert any("src/c.py" in c["files"] and c["status"] == "pending" for c in updated_clusters.values())
    assert cluster_b not in resumed["pending_clusters"]
    assert cluster_a in resumed["pending_clusters"]

    findings = [
        json.loads(line)
        for line in (out / "findings" / "findings.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_id = {f["id"]: f for f in findings}
    assert by_id["F-001"]["status"] == "stale_source_changed"
    assert by_id["F-002"]["status"] == "active"


def test_append_only_loggers_and_monotonic_finding_ids(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    _make_sample_repo(source)
    out = tmp_path / "repo-audit"
    be.init_run(source, out, max_cluster_bytes=80, max_file_bytes=80)

    ev = be.log_event(out, wave="wave-1", kind="cluster_start", message="Reading C-001", meta={"files": 2})
    assert ev["wave"] == "wave-1"

    sub = be.log_subagent(
        out,
        wave="wave-1",
        role="Cluster Auditor",
        scope="C-001",
        status="completed",
        summary="Audited main entry",
    )
    assert sub["role"] == "Cluster Auditor"

    f1 = be.log_finding(
        out,
        cluster_id="C-001",
        severity="high",
        category="security",
        title="Unchecked input",
        location="src/main.py:1",
        evidence="returns constant without validation",
        confidence="direct",
        recommendation="Validate input bounds",
    )
    f2 = be.log_finding(
        out,
        cluster_id="C-001",
        severity="medium",
        category="performance",
        title="Repeated loop <script>",
        location="src/utils.py:1",
        evidence="linear scan",
        confidence="derived",
    )
    assert f1["id"] == "F-001"
    assert f2["id"] == "F-002"

    clusters = json.loads((out / "manifests" / "clusters.json").read_text(encoding="utf-8"))["clusters"]
    first_id = clusters[0]["cluster_id"]
    updated = be.mark_cluster(out, first_id, status="audited", notes="Done reading")
    assert updated["status"] == "audited"

    with pytest.raises(be.EngineError):
        be.mark_cluster(out, first_id, status="invalid_status")

    state = json.loads((out / "state.json").read_text(encoding="utf-8"))
    assert state["progress"]["total_findings"] == 2
    assert state["progress"]["total_subagents"] == 1
    assert state["progress"]["audited_clusters"] == 1


def test_stage_sandbox_excludes_secrets_and_creates_isolated_caches(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    (source / "src").mkdir(parents=True)
    (source / ".git").mkdir()
    (source / ".venv").mkdir()
    (source / "node_modules").mkdir()

    (source / "src" / "calc.py").write_text("def square(x):\n    return x * x\n", encoding="utf-8")
    (source / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    (source / ".venv" / "lib.py").write_text("x = 1\n", encoding="utf-8")
    (source / "node_modules" / "pkg.js").write_text("module.exports = 1;\n", encoding="utf-8")
    (source / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
    (source / ".env.local").write_text("TOKEN=secret2\n", encoding="utf-8")
    (source / "id_rsa.key").write_text("PRIVATE KEY\n", encoding="utf-8")
    (source / "cert.pem").write_text("CERT\n", encoding="utf-8")
    (source / "secrets.json").write_text('{"secret": 1}\n', encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out)

    staged = be.stage_sandbox(out, all_code=True)
    sandbox = out / "sandbox"

    assert (sandbox / "src" / "calc.py").is_file()
    assert not (sandbox / ".git").exists()
    assert not (sandbox / ".venv").exists()
    assert not (sandbox / "node_modules").exists()
    assert not (sandbox / ".env").exists()
    assert not (sandbox / ".env.local").exists()
    assert not (sandbox / "id_rsa.key").exists()
    assert not (sandbox / "cert.pem").exists()
    assert not (sandbox / "secrets.json").exists()
    for cache_sub in ("pycache", "pytest_cache", "tmp"):
        assert (sandbox / ".cache" / cache_sub).is_dir()
    assert "src/calc.py" in staged["copied"]
    assert len(staged["blocked"]) >= 5
    assert staged["recommended_env"]["PYTHONDONTWRITEBYTECODE"] == "1"
    state = json.loads((out / "state.json").read_text(encoding="utf-8"))
    assert state["wave"] == "wave-3-sandbox"
    assert be.verify_readonly(out)["passed"] is True


def test_render_recovers_from_partial_wave1_and_truncated_jsonl(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    (source / "src").mkdir(parents=True)
    (source / "src" / "alpha.py").write_text("x = 1\n", encoding="utf-8")
    (source / "src" / "beta.py").write_text("y = 2\n", encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out, max_cluster_bytes=1)
    clusters = json.loads((out / "manifests" / "clusters.json").read_text(encoding="utf-8"))["clusters"]
    assert len(clusters) == 2

    be.mark_cluster(out, clusters[0]["cluster_id"], status="audited")
    be.log_finding(
        out,
        cluster_id=clusters[0]["cluster_id"],
        severity="critical",
        category="correctness",
        title="XSS <script>alert(1)</script> check",
        location="src/alpha.py:1",
        evidence="raw input",
        confidence="direct",
    )
    (out / "audits" / f"{clusters[0]['cluster_id']}.md").write_text("# Cluster Audit\nLine 1 ok.\n", encoding="utf-8")
    (out / "proposals" / "P-001-refactor.md").write_text("# P-001: Refactor Alpha\nDetails.\n", encoding="utf-8")
    (out / "proposals" / "patches" / "P-001.patch").write_text("--- a/src/alpha.py\n+++ b/src/alpha.py\n", encoding="utf-8")

    with open(out / "findings" / "findings.jsonl", "a", encoding="utf-8") as handle:
        handle.write('{"id": "F-999", "broken_truncated_json"\n')

    rendered = be.render_outputs(out)
    readme_text = rendered["readme"].read_text(encoding="utf-8")
    html_text = rendered["index"].read_text(encoding="utf-8")
    state = json.loads((out / "state.json").read_text(encoding="utf-8"))

    assert state["progress"]["coverage_pct"] == 50.0
    assert state["progress"]["total_findings"] == 1
    assert state["progress"]["corrupt_finding_lines_ignored"] == 1
    assert "50.0%" in readme_text
    assert "P-001-refactor.md" in html_text
    assert "XSS &lt;script&gt;alert(1)&lt;/script&gt; check" in html_text or "\\u003cscript\\u003e" in html_text
    assert "http://" not in html_text and "https://" not in html_text


def test_advance_deepening_triggers_saturation_on_zero_new_high_medium(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    _make_sample_repo(source)
    out = tmp_path / "repo-audit"
    be.init_run(source, out)

    d1 = be.advance_deepening(out, lens="cross-module-architecture", status="completed", new_high_medium=2)
    assert d1["pass_number"] == 1
    assert d1["saturated"] is False

    d2 = be.advance_deepening(out, lens="security-and-failure-modes", status="completed", new_high_medium=0)
    assert d2["pass_number"] == 2
    assert d2["saturated"] is True
    assert d2["completed_lenses"] == ["cross-module-architecture", "security-and-failure-modes"]

    for idx, lens in enumerate(("simplification-and-efficiency", "deep-test-and-tooling"), start=3):
        dn = be.advance_deepening(out, lens=lens, status="completed", new_high_medium=1)
        if idx >= 4:
            assert dn["saturated"] is True


def test_cli_end_to_end_subcommands_via_main(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "repo"
    _make_sample_repo(source)
    out = tmp_path / "repo-audit"

    assert be.main(["init", "--source", str(source), "--out", str(out)]) == 0
    assert be.main(["log-event", "--out", str(out), "--wave", "wave-1", "--kind", "note", "--message", "ok"]) == 0
    assert be.main(["log-subagent", "--out", str(out), "--wave", "wave-1", "--role", "Critic", "--scope", "P-001", "--status", "done"]) == 0
    assert be.main([
        "log-finding",
        "--out", str(out),
        "--cluster", "C-001",
        "--severity", "low",
        "--category", "style",
        "--title", "Docstring gap",
        "--location", "src/main.py:1",
        "--evidence", "missing docstring",
        "--confidence", "direct",
    ]) == 0
    assert be.main(["mark-cluster", "--out", str(out), "--cluster", "C-001", "--status", "audited"]) == 0
    assert be.main(["advance-deepening", "--out", str(out), "--lens", "cross-module-architecture", "--status", "completed", "--new-high-medium", "0"]) == 0
    assert be.main(["stage-sandbox", "--out", str(out), "--all-code"]) == 0
    assert be.main(["verify-readonly", "--out", str(out)]) == 0
    assert be.main(["render", "--out", str(out)]) == 0
    assert be.main(["resume", "--out", str(out)]) == 0

    (source / "src" / "main.py").write_text("def run():\n    return 123\n", encoding="utf-8")
    assert be.main(["verify-readonly", "--out", str(out)]) == 1
    capsys.readouterr()


def test_cli_subprocess_entrypoint_runs_init_and_verify(tmp_path: Path) -> None:
    import subprocess

    source = tmp_path / "repo"
    _make_sample_repo(source)
    out = tmp_path / "repo-audit"
    script = SCRIPTS_DIR / "burn_engine.py"

    init_proc = subprocess.run(
        [sys.executable, "-B", str(script), "init", "--source", str(source), "--out", str(out)],
        capture_output=True,
        text=True,
    )
    assert init_proc.returncode == 0, init_proc.stderr

    ro_proc = subprocess.run(
        [sys.executable, "-B", str(script), "verify-readonly", "--out", str(out)],
        capture_output=True,
        text=True,
    )
    assert ro_proc.returncode == 0, ro_proc.stderr


def test_stage_sandbox_blocks_secret_dirs_case_empty_oversize_and_mutual_excl(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    (source / "src").mkdir(parents=True)
    (source / "secrets").mkdir()
    (source / "Credentials").mkdir()
    (source / ".git").mkdir()

    (source / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (source / "secrets" / "api.json").write_text('{"token": "abc"}\n', encoding="utf-8")
    (source / "Credentials" / "prod.yaml").write_text("key: xyz\n", encoding="utf-8")
    (source / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    (source / "src" / "huge.py").write_text("x = 1\n" * 50, encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out, max_file_bytes=40)

    staged_all = be.stage_sandbox(out, all_code=True)
    sandbox = out / "sandbox"
    assert (sandbox / "src" / "app.py").is_file()
    assert not (sandbox / "secrets" / "api.json").exists()
    assert not (sandbox / "Credentials" / "prod.yaml").exists()
    assert not (sandbox / "src" / "huge.py").exists()
    assert any(b["path"] == "secrets/api.json" for b in staged_all["blocked"])
    assert any(b["path"] == "Credentials/prod.yaml" for b in staged_all["blocked"])

    staged_paths = be.stage_sandbox(
        out,
        rel_paths=[
            "",
            "/",
            "../outside.txt",
            ".GIT/config",
            "secrets/api.json",
            "Credentials/prod.yaml",
            "src/huge.py",
            "src/app.py",
        ],
    )
    assert staged_paths["copied"] == ["src/app.py"]
    assert not (sandbox / "src" / "huge.py").exists()
    assert any(b["reason"] == "exceeds_max_bytes" for b in staged_paths["blocked"])
    assert any(b["reason"] in ("invalid_path", "invalid_or_outside_source") for b in staged_paths["blocked"])

    with pytest.raises(SystemExit) as exc_info:
        be.main(["stage-sandbox", "--out", str(out), "--all-code", "--paths", "src/app.py"])
    assert exc_info.value.code != 0


def test_stage_sandbox_blocks_symlink_to_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    source = tmp_path / "repo"
    (source / "src").mkdir(parents=True)
    (source / ".git").mkdir()
    (source / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    secret_env = source / ".env"
    secret_env.write_text("API_KEY=secret\n", encoding="utf-8")
    (source / "src" / "alias.txt").write_text("placeholder\n", encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out)

    if os.name == "nt":
        dir_link = source / "src" / "gitlink"
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dir_link), str(source / ".git")],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, res.stderr
        staged_dir = be.stage_sandbox(out, rel_paths=["src/gitlink/config"])
        assert staged_dir["copied"] == []
        assert not (out / "sandbox" / "src" / "gitlink" / "config").exists()
        assert any("symlink" in b["reason"] or "ignored_dir" in b["reason"] for b in staged_dir["blocked"])

    orig_is_symlink = Path.is_symlink
    monkeypatch.setattr(
        Path,
        "is_symlink",
        lambda self: True if self.name == "alias.txt" else orig_is_symlink(self),
    )
    staged = be.stage_sandbox(out, rel_paths=["src/alias.txt"])
    assert staged["copied"] == []
    assert not (out / "sandbox" / "src" / "alias.txt").exists()
    assert any(b["reason"] == "symlink_blocked" for b in staged["blocked"])


def test_resume_resets_saturation_deletes_empty_clusters_and_anchors_proposals(tmp_path: Path) -> None:
    source = tmp_path / "repo"
    (source / "src").mkdir(parents=True)
    a_py = source / "a.py"
    beta_py = source / "src" / "beta.py"
    lonely_py = source / "src" / "lonely.py"
    a_py.write_text("def a():\n    return 1\n", encoding="utf-8")
    beta_py.write_text("def beta():\n    return 2\n", encoding="utf-8")
    lonely_py.write_text("def lonely():\n    return 3\n", encoding="utf-8")

    out = tmp_path / "repo-audit"
    be.init_run(source, out, max_cluster_bytes=1)
    clusters_path = out / "manifests" / "clusters.json"
    clusters = json.loads(clusters_path.read_text(encoding="utf-8"))["clusters"]
    for c in clusters:
        be.mark_cluster(out, c["cluster_id"], status="audited")

    d1 = be.advance_deepening(out, lens="cross-module-architecture", status="completed", new_high_medium=0)
    assert d1["saturated"] is True

    (out / "proposals" / "P-001-a.md").write_text("# P-001\nFix bug in `a.py` line 1.\n", encoding="utf-8")
    (out / "proposals" / "P-002-beta.md").write_text("# P-002\nRefactor `src/beta.py` helper.\n", encoding="utf-8")

    a_py.write_text("def a():\n    return 99\n", encoding="utf-8")
    lonely_py.unlink()

    resumed = be.resume_run(out)
    state = json.loads((out / "state.json").read_text(encoding="utf-8"))
    remaining_clusters = json.loads(clusters_path.read_text(encoding="utf-8"))["clusters"]
    all_remaining_files = [f for c in remaining_clusters for f in c["files"]]

    assert "src/lonely.py" not in all_remaining_files
    assert state["deepening"]["saturated"] is False
    assert state["wave"] == "wave-1-auditing"
    assert resumed["wave"] == "wave-1-auditing"
    assert "P-001-a.md" in resumed["delta"]["stale_proposals"]
    assert "P-002-beta.md" not in resumed["delta"]["stale_proposals"]
