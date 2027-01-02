"""Select directly affected resources from the reviewed workspace graph."""

from __future__ import annotations

from collections.abc import Iterable, Mapping


TEST_GOVERNANCE = ".agents/skills/directive-testing/tests/test_instruction_library_governance.py"
TEST_WORKFLOW = ".agents/skills/directive-testing/tests/test_workflow_skills_contract.py"
DIRECTIVE_AGENT = ".agents/agents/directive-architect/agent.md"
OPENCODE_DIRECTIVE_AGENT = ".opencode/agents/directive-architect.md"
DOC_EDITOR = ".agents/agents/doc-editor/agent.md"
OPENCODE_DOC_EDITOR = ".opencode/agents/doc-editor.md"
DIRECTIVE_TESTING = ".agents/skills/directive-testing/SKILL.md"

_ACTIVE_RULES = (
    "core-collaboration-charter",
    "decision-autonomy-and-batching",
    "instruction-library-governance",
    "knowledge-grounding-and-citation",
    "chat-issue-presentation",
    "markdown-formatting-and-layout",
    "doc-style-and-consistency",
    "review-fix-convergence",
)
_DOC_EDITOR_RULES = (
    "core-collaboration-charter",
    "knowledge-grounding-and-citation",
    "markdown-formatting-and-layout",
    "doc-style-and-consistency",
)
# Explicit references and structural relationships verified by the workspace trace.
# Grouped rules below add the repository's catalog and shared test consumers.
DEPENDENCY_EDGES: dict[str, tuple[str, ...]] = {
    **{
        f".agents/rules/{name}.rule.md": ("opencode.jsonc",)
        for name in _ACTIVE_RULES
    },
    DIRECTIVE_AGENT: (OPENCODE_DIRECTIVE_AGENT, "opencode.jsonc", "README.md", TEST_WORKFLOW),
    OPENCODE_DIRECTIVE_AGENT: (DIRECTIVE_AGENT, "opencode.jsonc", TEST_WORKFLOW),
    DOC_EDITOR: (OPENCODE_DOC_EDITOR, "README.md", "bundles/markdown-docs/README.md", TEST_WORKFLOW),
    OPENCODE_DOC_EDITOR: (DOC_EDITOR, "README.md"),
    ".agents/skills/agent-workspaces/SKILL.md": (
        DIRECTIVE_AGENT,
        OPENCODE_DIRECTIVE_AGENT,
    ),
    ".agents/skills/directive-research/SKILL.md": (
        DIRECTIVE_AGENT,
        OPENCODE_DIRECTIVE_AGENT,
    ),
    DIRECTIVE_TESTING: (
        DIRECTIVE_AGENT,
        OPENCODE_DIRECTIVE_AGENT,
        ".agents/rules/instruction-library-governance.rule.md",
        "README.md",
        ".agents/skills/directive-testing/references/contracts.md",
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
        ".agents/skills/directive-testing/scripts/directive_testing/hook_install.py",
        TEST_WORKFLOW,
    ),
    ".agents/skills/md-author/SKILL.md": (
        DOC_EDITOR,
        OPENCODE_DOC_EDITOR,
        "bundles/markdown-docs/README.md",
    ),
    ".agents/skills/md-audit-rewrite/SKILL.md": (
        DOC_EDITOR,
        OPENCODE_DOC_EDITOR,
        "README.md",
        ".agents/rules/instruction-library-governance.rule.md",
        ".agents/rules/markdown-formatting-and-layout.rule.md",
        "bundles/markdown-docs/README.md",
    ),
    ".agents/skills/md-family-sync/SKILL.md": (
        DOC_EDITOR,
        OPENCODE_DOC_EDITOR,
        "bundles/markdown-docs/README.md",
    ),
    ".agents/skills/directive-testing/references/contracts.md": (DIRECTIVE_TESTING,),
    ".agents/skills/directive-testing/scripts/directive_testing/casebook.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/push.py",
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_casebook.py",
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/runner.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/review.py",
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_runner.py",
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/executor.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/review.py",
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_executor.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/fixtures.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_fixtures.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/exporter.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/review.py",
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_exporter.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/review.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_review.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py": (
        ".agents/skills/directive-testing/scripts/run_cases.py",
        ".agents/skills/directive-testing/tests/test_case_runner.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/host_antigravity.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/runner.py",
        ".agents/skills/directive-testing/tests/test_antigravity.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/dependencies.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/push.py",
        ".agents/skills/directive-testing/tests/test_runner.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/grading.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_grading.py",
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/reporting.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_report.py",
    ),
    ".agents/skills/directive-testing/scripts/run_cases.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
        ".agents/skills/directive-testing/tests/test_case_runner.py",
        ".agents/skills/directive-testing/SKILL.md",
        "README.md",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/push.py": (
        ".agents/skills/directive-testing/scripts/pre_push.py",
        ".githooks/pre-push",
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
        ".agents/skills/directive-testing/tests/test_pre_push.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/manifest.py": (
        ".agents/skills/directive-testing/scripts/create_manifest.py",
        ".agents/skills/directive-testing/scripts/directive_testing/casebook.py",
        ".agents/skills/directive-testing/scripts/directive_testing/grading.py",
        ".agents/skills/directive-testing/scripts/directive_testing/push.py",
        ".agents/skills/directive-testing/scripts/directive_testing/runner.py",
        ".agents/skills/directive-testing/SKILL.md",
        ".agents/skills/directive-testing/references/contracts.md",
        "README.md",
        ".agents/skills/directive-testing/tests/test_create_manifest.py",
    ),
    ".agents/skills/directive-testing/scripts/directive_testing/hook_install.py": (
        ".agents/skills/directive-testing/scripts/install_hook.py",
        ".agents/skills/directive-testing/SKILL.md",
        "README.md",
        ".agents/skills/directive-testing/tests/test_pre_push.py",
    ),
    ".agents/skills/directive-testing/scripts/create_manifest.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
    ),
    ".agents/skills/directive-testing/scripts/install_hook.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/hook_install.py",
    ),
    ".agents/skills/directive-testing/scripts/pre_push.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/push.py",
    ),
    ".agents/skills/directive-testing/tests/test_create_manifest.py": (
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
        "pytest.ini",
    ),
    ".agents/skills/md-audit-rewrite/scripts/check_md.py": (
        ".agents/agents/doc-editor/agent.md",
        ".agents/rules/instruction-library-governance.rule.md",
        ".agents/rules/markdown-formatting-and-layout.rule.md",
        ".agents/skills/md-author/SKILL.md",
        ".agents/skills/md-family-sync/SKILL.md",
        ".opencode/agents/doc-editor.md",
        "README.md",
    ),
    ".agents/skills/md-audit-rewrite/scripts/check_changed_markdown.py": ("README.md",),
    ".agents/skills/directive-testing/cases/agents.json": (
        ".agents/skills/directive-testing/scripts/directive_testing/casebook.py",
        ".agents/skills/directive-testing/tests/test_casebook.py",
    ),
    ".agents/skills/directive-testing/cases/rules.json": (
        ".agents/skills/directive-testing/scripts/directive_testing/casebook.py",
        ".agents/skills/directive-testing/tests/test_casebook.py",
    ),
    ".agents/skills/directive-testing/cases/skills.json": (
        ".agents/skills/directive-testing/scripts/directive_testing/casebook.py",
        ".agents/skills/directive-testing/tests/test_casebook.py",
    ),
    ".agents/skills/directive-testing/cases/bundles.json": (
        ".agents/skills/directive-testing/scripts/directive_testing/casebook.py",
        ".agents/skills/directive-testing/tests/test_casebook.py",
    ),
    "pytest.ini": (
        ".agents/skills/directive-testing/tests/test_casebook.py",
        ".agents/skills/directive-testing/tests/test_runner.py",
        ".agents/skills/directive-testing/tests/test_pre_push.py",
        ".agents/skills/directive-testing/tests/test_report.py",
        "bundles/academy/.agents/skills/interactive-visualizer/scripts",
        "bundles/academy/.agents/skills/mastery-loop/tests",
        "bundles/markdown-docs/.agents/skills/md-audit-rewrite/tests",
    ),
    ".gitignore": (
        DIRECTIVE_TESTING,
        TEST_WORKFLOW,
    ),
    "scripts/generate_skill_index.py": (
        "skills/INDEX.md",
        ".agents/skills/directive-testing/tests/test_generate_skill_index.py",
    ),
    "skills/INDEX.md": (
        "scripts/generate_skill_index.py",
        "README.md",
    ),
    "bundles/INDEX.md": (
        ".agents/skills/agent-workspaces/SKILL.md",
        ".agents/skills/directive-research/SKILL.md",
        "README.md",
        ".agents/skills/directive-testing/tests/test_instruction_library_governance.py",
    ),
}


DEPENDENCY_EDGES["opencode.jsonc"] = (
    *(f".agents/rules/{name}.rule.md" for name in _ACTIVE_RULES),
    DIRECTIVE_AGENT,
    OPENCODE_DIRECTIVE_AGENT,
)
DEPENDENCY_EDGES["rules/INDEX.md"] = ("README.md",)
DEPENDENCY_EDGES["skills/INDEX.md"] = ("README.md",)

for _name in _DOC_EDITOR_RULES:
    _source = f".agents/rules/{_name}.rule.md"
    _existing = DEPENDENCY_EDGES.get(_source, ())
    DEPENDENCY_EDGES[_source] = (*_existing, DOC_EDITOR, OPENCODE_DOC_EDITOR)

for _source in (
    "skills/owned/checkpoint-review/SKILL.md",
    "skills/owned/skill-router/SKILL.md",
    "skills/owned/technical-doc-author/SKILL.md",
):
    DEPENDENCY_EDGES[_source] = (*DEPENDENCY_EDGES.get(_source, ()), TEST_WORKFLOW)

_ACADEMY_AGENT = "bundles/academy/.agents/agents/mentor/agent.md"
_ACADEMY_RULES = (
    "chat-issue-presentation",
    "core-collaboration-charter",
    "knowledge-grounding-and-citation",
)
_ACADEMY_SKILLS = (
    "exam-prep",
    "guided-coaching",
    "interactive-visualizer",
    "learning",
    "mastery-loop",
)
for _name in _ACADEMY_RULES:
    DEPENDENCY_EDGES[f"bundles/academy/.agents/rules/{_name}.rule.md"] = (
        _ACADEMY_AGENT,
        "bundles/academy/README.md",
    )
for _name in _ACADEMY_SKILLS:
    DEPENDENCY_EDGES[f"bundles/academy/.agents/skills/{_name}/SKILL.md"] = (
        _ACADEMY_AGENT,
        "bundles/academy/README.md",
    )
DEPENDENCY_EDGES[_ACADEMY_AGENT] = ("bundles/academy/README.md", TEST_WORKFLOW)

_MARKDOWN_AGENT = "bundles/markdown-docs/.agents/agents/doc-editor/agent.md"
_MARKDOWN_RULES = (
    "concise-style-and-consistency",
    "doc-integrity-and-grounding",
    "markdown-structure-and-backticks",
)
_MARKDOWN_SKILLS = ("md-author", "md-audit-rewrite", "md-family-sync")
for _name in _MARKDOWN_RULES:
    DEPENDENCY_EDGES[f"bundles/markdown-docs/.agents/rules/{_name}.rule.md"] = (
        _MARKDOWN_AGENT,
        "bundles/markdown-docs/README.md",
    )
for _name in _MARKDOWN_SKILLS:
    _consumers = [_MARKDOWN_AGENT, "bundles/markdown-docs/README.md"]
    if _name == "md-audit-rewrite":
        _consumers.extend(
            (
                "bundles/markdown-docs/.agents/skills/md-author/SKILL.md",
                "bundles/markdown-docs/.agents/skills/md-family-sync/SKILL.md",
            )
        )
    DEPENDENCY_EDGES[f"bundles/markdown-docs/.agents/skills/{_name}/SKILL.md"] = tuple(_consumers)
DEPENDENCY_EDGES[_MARKDOWN_AGENT] = ("bundles/markdown-docs/README.md",)
DEPENDENCY_EDGES[".agents/rules/core-collaboration-charter.rule.md"] = (
    *DEPENDENCY_EDGES[".agents/rules/core-collaboration-charter.rule.md"],
    DOC_EDITOR,
    OPENCODE_DOC_EDITOR,
)
DEPENDENCY_EDGES[".agents/rules/knowledge-grounding-and-citation.rule.md"] = (
    *DEPENDENCY_EDGES[".agents/rules/knowledge-grounding-and-citation.rule.md"],
    DOC_EDITOR,
    OPENCODE_DOC_EDITOR,
)
DEPENDENCY_EDGES[".agents/rules/markdown-formatting-and-layout.rule.md"] = (
    *DEPENDENCY_EDGES[".agents/rules/markdown-formatting-and-layout.rule.md"],
    DOC_EDITOR,
    OPENCODE_DOC_EDITOR,
)
DEPENDENCY_EDGES[".agents/rules/doc-style-and-consistency.rule.md"] = (
    *DEPENDENCY_EDGES[".agents/rules/doc-style-and-consistency.rule.md"],
    DOC_EDITOR,
    OPENCODE_DOC_EDITOR,
)
DEPENDENCY_EDGES[".agents/rules/instruction-library-governance.rule.md"] = (
    *DEPENDENCY_EDGES[".agents/rules/instruction-library-governance.rule.md"],
    ".agents/skills/agent-workspaces/SKILL.md",
    DIRECTIVE_TESTING,
)


def _normalize_path(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.replace("\\", "/").strip()
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.strip("/")


def build_dependency_graph(resource_nodes: Iterable[str]) -> dict[str, set[str]]:
    """Build the reviewed graph, adding catalog and shared-test consumers."""
    normalized_nodes = {
        normalized
        for path in resource_nodes
        if (normalized := _normalize_path(path)) is not None
    }
    graph = {node: set() for node in normalized_nodes}

    for node in normalized_nodes:
        if node.startswith("rules/") and node.endswith(".rule.md"):
            graph[node].add("rules/INDEX.md")
        if node.startswith("skills/owned/") and node.endswith("/SKILL.md"):
            graph[node].add("skills/INDEX.md")
        if node.startswith((".agents/", ".opencode/agents/", "rules/", "skills/owned/", "bundles/")):
            graph[node].add(TEST_GOVERNANCE)
        if node == "bundles/academy":
            graph[node].update(
                {
                    "bundles/INDEX.md",
                    "bundles/academy/README.md",
                    "bundles/academy/.agents/skills/interactive-visualizer/scripts",
                    "bundles/academy/.agents/skills/mastery-loop/tests",
                }
            )
        elif node == "bundles/markdown-docs":
            graph[node].update(
                {
                    "bundles/INDEX.md",
                    "bundles/markdown-docs/README.md",
                    "bundles/markdown-docs/.agents/skills/md-audit-rewrite/tests",
                }
            )
        elif node.startswith("bundles/academy/"):
            graph[node].add("bundles/academy/README.md")
        elif node.startswith("bundles/markdown-docs/"):
            graph[node].add("bundles/markdown-docs/README.md")

    for raw_source, raw_consumers in DEPENDENCY_EDGES.items():
        source = _normalize_path(raw_source)
        if source is None:
            continue
        graph.setdefault(source, set()).update(
            consumer
            for raw_consumer in raw_consumers
            if (consumer := _normalize_path(raw_consumer)) is not None
        )
    return graph


def select_affected(
    changed_paths: Iterable[str], dependency_graph: Mapping[str, Iterable[str]]
) -> set[str]:
    """Return changed resources and direct consumers, never transitive ones."""
    graph: dict[str, set[str]] = {}
    for raw_resource, raw_consumers in dependency_graph.items():
        resource = _normalize_path(raw_resource)
        if resource is None:
            continue
        consumers = {
            normalized
            for item in raw_consumers
            if (normalized := _normalize_path(item)) is not None
        }
        graph[resource] = consumers

    resource_nodes = set(graph)
    for consumers in graph.values():
        resource_nodes.update(consumers)

    changed = {
        normalized
        for path in changed_paths
        if (normalized := _normalize_path(path)) is not None
    }
    selected = changed & resource_nodes
    for resource in changed & set(graph):
        selected.update(graph[resource])
    return selected
