from pathlib import Path
import shutil
import subprocess

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "instructions/rules/active"
SKILLS = ROOT / "instructions/skills/active"
RULES = sorted(p.name for p in BASE.glob("*.rule.md"))
STORES = {
    ".agents": (ROOT / ".agents/rules", "{stem}.rule.md"),
}
MECHANICS_MARKERS = [f"{store}/" for store in STORES] + [
    "--decisions",
    ".json",
    "applyTo",
    "`read_file`",
    "`Read`",
]


def _stem(name):
    for suffix in (".rule.md", ".instructions.md"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return Path(name).stem


def _frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        raise ValueError(f"{path}: missing frontmatter")
    closing = next((i for i in range(1, len(lines))
                    if lines[i].rstrip("\r\n") == "---"), None)
    if closing is None:
        raise ValueError(f"{path}: unclosed frontmatter")
    try:
        header = yaml.safe_load("".join(lines[1:closing]))
    except yaml.YAMLError as error:
        raise ValueError(f"{path}: invalid YAML") from error
    if not isinstance(header, dict):
        raise ValueError(f"{path}: frontmatter must be a mapping")
    return header, lines[closing + 1:]


def _declaration(path):
    header, _ = _frontmatter(path)
    trigger = header.get("trigger")
    if trigger not in ("always_on", "glob"):
        raise ValueError(f"{path}: invalid or missing trigger")
    patterns = ()
    if trigger == "glob":
        globs = header.get("globs")
        if not isinstance(globs, str):
            raise ValueError(f"{path}: glob requires a pattern string")
        patterns = tuple(pattern.strip() for pattern in globs.split(","))
        if not all(patterns):
            raise ValueError(f"{path}: glob patterns cannot be empty")
    return trigger, patterns


def _trigger(path):
    return _declaration(path)[0]


def _body(path):
    _declaration(path)
    _, lines = _frontmatter(path)
    while lines and not lines[0].strip():
        lines.pop(0)
    return "".join(lines)


def _store_path(store, name):
    directory, template = STORES[store]
    return directory / template.format(stem=_stem(name))


def test_rule_sets_match_across_stores():
    assert RULES, "no rules found in the neutral base"
    expected = {_stem(name) for name in RULES}
    for store in STORES:
        found = {_stem(p.name) for p in STORES[store][0].glob("*.md")}
        assert found == expected, f"{store} rule set differs: {sorted(found ^ expected)}"


def test_rule_bodies_are_identical_in_every_store():
    for name in RULES:
        reference = _body(BASE / name)
        for store in STORES:
            path = _store_path(store, name)
            assert path.is_file(), f"{store} has no copy of {name}"
            assert _body(path) == reference, f"{store} body drifted for {name}"


def test_agents_rule_declarations_match_selected_sources():
    for name in RULES:
        assert _declaration(BASE / name) == _declaration(_store_path(".agents", name))


def test_each_directive_rule_has_valid_frontmatter():
    assert RULES, "no selected source rules"
    for name in RULES:
        for path in (BASE / name, _store_path(".agents", name)):
            _declaration(path)


def test_rule_bodies_carry_no_harness_mechanics():
    filenames = [
        _stem(name) + suffix
        for name in RULES
        for suffix in (".rule.md", ".instructions.md")
    ]
    offenders = []
    for name in RULES:
        for store in STORES:
            text = _body(_store_path(store, name))
            for marker in MECHANICS_MARKERS + filenames:
                if marker in text:
                    offenders.append(f"{store}/{name}: {marker}")
    assert offenders == []


def test_mechanics_markers_cover_every_store():
    covered = {marker for marker in MECHANICS_MARKERS if marker.endswith("/")}
    missing = {f"{store}/" for store in STORES} - covered
    assert missing == set(), f"unchecked stores: {sorted(missing)}"


def test_skill_inventory_directory_is_tracked():
    if not shutil.which("git"):
        pytest.skip("git is unavailable")
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "check-ignore", "-q", str(SKILLS)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0, f"{SKILLS} is git-ignored; a clean checkout would fail"


def test_rule_bodies_name_no_skill():
    skills = sorted(p.name for p in SKILLS.iterdir() if p.is_dir())
    assert skills, "no skill directories found; this guard would pass vacuously"
    offenders = []
    for name in RULES:
        for store in STORES:
            text = _body(_store_path(store, name))
            for skill in skills:
                if skill in text:
                    offenders.append(f"{store}/{name}: {skill}")
    assert offenders == []


def test_body_splitter_keeps_text_after_a_later_rule(tmp_path):
    path = tmp_path / "sample.md"
    path.write_text("---\ntrigger: always_on\n---\n\n# Title\n\nBody\n\n---\n\ntail\n", encoding="utf-8")
    body = _body(path)
    assert body == "# Title\n\nBody\n\n---\n\ntail\n"


@pytest.mark.parametrize("header", [
    "", "---\ntrigger: [\n---\n", "---\n- glob\n---\n",
    "---\ndescription: Missing trigger\n---\n",
    "---\ntrigger: manual\n---\n", "---\ntrigger: glob\n---\n",
    "---\ntrigger: glob\nglobs: ''\n---\n",
    "---\ntrigger: glob\nglobs: '**/*.py, ' \n---\n",
])
def test_each_directive_rule_has_valid_trigger_and_globs(tmp_path, header):
    path = tmp_path / "invalid.rule.md"
    path.write_text(header + "# Body\n", encoding="utf-8")
    with pytest.raises(ValueError):
        _trigger(path)


def test_body_comparison_normalizes_only_boundary_blank_lines(tmp_path):
    first, second = tmp_path / "first.md", tmp_path / "second.md"
    first.write_bytes(b"---\ntrigger: always_on\n---\n\n# Title\n\nBody\n")
    second.write_bytes(b"---\r\ntrigger: always_on\r\n---\r\n\r\n\r\n# Title\r\n\r\nBody\r\n")
    assert _body(first) == _body(second)
    second.write_text("---\ntrigger: always_on\n---\n# Title\nBody\n", encoding="utf-8")
    assert _body(first) != _body(second)
