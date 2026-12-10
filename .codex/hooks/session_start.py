"""Return repository guidance to Codex at session boundaries."""

import json
from pathlib import Path
import sys


def main():
    source = json.load(sys.stdin)["source"]
    guidance_path = Path(__file__).resolve().parents[2] / "AGENTS.md"
    try:
        guidance = guidance_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        sys.exit(f"Cannot read {guidance_path}: {error}")

    reminder = (
        "Initialize the role and read the workspace rules for this new chat."
        if source == "startup"
        else "Recover the selected role, approved decisions and pending step from this chat."
    )
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": f"{reminder}\n\n{guidance}",
    }}))


if __name__ == "__main__":
    main()
