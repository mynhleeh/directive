from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_codex_directives_are_independent_physical_copies():
    source = ROOT / ".agents/rules"
    target = ROOT / ".codex/directives/rules"
    rules = list(source.glob("*.rule.md"))
    assert rules
    for rule in rules:
        copy = target / rule.name
        assert copy.is_file()
        assert not copy.samefile(rule)
        assert copy.read_text(encoding="utf-8") == rule.read_text(encoding="utf-8")
    original = ROOT / ".agents/agents/directive-architect/agent.md"
    role = ROOT / ".codex/directives/agents/directive-architect/agent.md"
    assert role.is_file()
    assert not role.samefile(original)
