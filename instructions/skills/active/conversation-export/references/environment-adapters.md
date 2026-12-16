# Environment Adapters — Extended Reference

Read this reference when the delivery environment is ambiguous or when choosing a portable export pattern.

## 1. Environment Detection

| Clue | Environment Class |
| --- | --- |
| Shell command, prompt symbol, or terminal output | CLI |
| Web or desktop AI chat thread | Agent Chat |
| Local code editor project files (`.py`, `.ts`, `.md`) | IDE / Editor |
| Interactive notebook cells (`.ipynb`) | Notebook |
| No clues available | Default: Agent Chat (emit fenced blocks) |

## 2. Delivery Patterns

### CLI / Terminal

Run the bundled helper script (`python -B <SKILL_DIR>/scripts/export-conversation.py --stdin --out <output-dir> --environment CLI`), or pipe Artifact 2 directly to `<output-dir>/conversation-export-YYYY-MM-DD.md` and print Artifact 1 to stdout.

### Agent Chat (Web / Desktop)

No filesystem access is guaranteed. Emit both artifacts as labeled fenced blocks (`text` for Artifact 1, `markdown` for Artifact 2) inside the response.

### IDE / Editor

Write Artifact 2 to `<output-dir>/conversation-export-YYYY-MM-DD.md` using the editor's file-creation tool (creating `<output-dir>` only if confirmed or already present). If file writes are unavailable, emit both fenced blocks.

### Notebook

Render Artifact 1 in a Markdown cell and write Artifact 2 to `<output-dir>/conversation-export-YYYY-MM-DD.md` (with `encoding="utf-8", newline="\n"`).

### API / Programmatic

Return both artifacts inside a JSON payload:

```json
{
  "context_prompt": "{CONTEXT PROMPT CONTENT}",
  "markdown_report": "{MARKDOWN REPORT CONTENT}",
  "metadata": {
    "session_title": "...",
    "date": "YYYY-MM-DD",
    "compression_ratio_pct": 22,
    "turn_count": 14
  }
}
```

### No-Write-Access Fallback

Emit both artifacts as labeled fenced blocks and append a short saving note telling the user to paste Artifact 1 into the next session and save Artifact 2 as `conversation-export-YYYY-MM-DD.md`.
