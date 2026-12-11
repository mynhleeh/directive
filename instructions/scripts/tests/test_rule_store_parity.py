from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "instructions/rules/active"
RULES = sorted(p.name for p in BASE.glob("*.rule.md"))
STORES = {
    ".agents": (ROOT / ".agents/rules", "{stem}.rule.md"),
    ".codex": (ROOT / ".codex/directives/rules", "{stem}.rule.md"),
    ".claude": (ROOT / ".claude/rules", "{stem}.rule.md"),
    ".github": (ROOT / ".github/instructions/rules", "{stem}.instructions.md"),
}


def _stem(name):
    for suffix in (".rule.md", ".instructions.md"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return Path(name).stem


def _trigger(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not text.startswith("---"):
        return None
    head = text.split("\n---", 1)[0]
    for line in head.split("\n"):
        if line.startswith("trigger:"):
            return line.split(":", 1)[1].strip()
    return None


def _body(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4 :]
    return "\n".join(line for line in text.split("\n") if line.strip())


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


def test_base_is_byte_identical_to_agents():
    for name in RULES:
        base = (BASE / name).read_bytes()
        agents = (ROOT / ".agents/rules" / name).read_bytes()
        assert base == agents, f"{name} differs byte-wise between the base and .agents"


def test_rule_bodies_carry_no_harness_mechanics():
    markers = [
        ".github/",
        ".claude/",
        ".codex/",
        "--decisions",
        ".json",
        "applyTo",
        "`read_file`",
        "`Read`",
    ]
    filenames = [
        _stem(name) + suffix
        for name in RULES
        for suffix in (".rule.md", ".instructions.md")
    ]
    offenders = []
    for name in RULES:
        for store in STORES:
            text = _body(_store_path(store, name))
            for marker in markers + filenames:
                if marker in text:
                    offenders.append(f"{store}/{name}: {marker}")
    assert offenders == []


def test_rule_bodies_name_no_skill():
    skills = sorted(
        p.name for p in (ROOT / ".agents/skills").iterdir() if p.is_dir() and "-" in p.name
    )
    assert skills, "no hyphenated skill directories found; this guard would pass vacuously"
    offenders = []
    for name in RULES:
        for store in STORES:
            text = _body(_store_path(store, name))
            for skill in skills:
                if skill in text:
                    offenders.append(f"{store}/{name}: {skill}")
    assert offenders == []


def test_store_frontmatter_is_preserved():
    for name in RULES:
        github = _store_path(".github", name).read_text(encoding="utf-8").replace("\r\n", "\n")
        assert github.startswith("---\n"), name
        head = github.split("\n---", 1)[0]
        assert "applyTo:" in head, f".github {name} lost applyTo"
        assert "description:" in head, f".github {name} lost description"
        claude = _store_path(".claude", name).read_text(encoding="utf-8").replace("\r\n", "\n")
        if _trigger(BASE / name) == "always_on":
            assert not claude.startswith("---"), f".claude {name} gained frontmatter"
        else:
            assert claude.startswith("---"), f".claude {name} lost its paths frontmatter"
            assert "paths:" in claude.split("\n---", 1)[0], f".claude {name} lost paths"


def test_body_splitter_keeps_text_after_a_later_rule(tmp_path):
    path = tmp_path / "sample.md"
    path.write_text("---\ntrigger: always_on\n---\n\n# Title\n\nBody\n\n---\n\ntail\n", encoding="utf-8")
    body = _body(path)
    assert "# Title" in body
    assert "tail" in body
