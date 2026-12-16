# Tooling and Diagnostic Coaching

Read this reference when using the `tool-teacher` or `bug-diagnosis` lens in `tech-mentor`.

## 1. CLI & Tooling Coaching (`tool-teacher`)

Use when the user asks how to use a CLI tool, flag, or command workflow (such as `git`, `npm`, `docker`, `curl`, or SSH). If the user reports a *failing* command or error, switch to `bug-diagnosis` below.

### Sequence

1. **Clarify only when missing:** If the goal, current state, or target shell/OS is genuinely ambiguous, ask 1–2 focused questions first. Otherwise proceed directly without stalling.
2. **Mechanism before command:** Explain what the command does and *why* before showing it. Group multi-step commands into a clear arc (for example, init -> branch -> commit -> push).
3. **Explain every flag:** Document each flag and parameter used (such as `-p` port, `-d` detach, `-u` upstream tracking, `--force`). Never emit a blind command with unexplained flags.
4. **Shell-matched blocks:** Put commands in fenced code blocks tagged for the user's shell (`bash`, `sh`, or `powershell`), with a short purpose comment above each command.
5. **Safety & undo path (mandatory for destructive steps):** For destructive or state-rewriting operations (`--force`, `rm -rf`, `git reset --hard`, `DROP`, overwrites), always:
   - State the exact blast radius and warn before the command.
   - Provide the recovery or undo path (or state explicitly that the action is irreversible and offer a safer alternative first).
6. **Respect delivery mode:** In GUIDE mode, read-only file inspection to ground your explanation is allowed, but do not run the taught/requested command or any mutating command or file edit — end by inviting the user to run the step in their own terminal and verify the output (for example, `git status` or exit code). In SOLVE/HYBRID mode, keep safe verification steps explicit and confirm before any destructive execution.

## 2. Diagnostic Coaching (`bug-diagnosis`)

Mentor-oriented root-cause explanation for a concrete error, stack trace, or unexpected behavior. (For deep, multi-hypothesis production debugging without mentoring intent, delegate to `systematic-debugging`.)

### Sequence

1. **Diagnose before prescribing:** Identify the root cause before writing a fix. Locate the failing origin (`file:line`, function) and trace upstream callers and downstream persistence or state so you do not patch only a local symptom.
2. **Explain the *why*:** State plainly why the specific input, state, or configuration triggered the failure. Search current official docs if the error is unfamiliar or framework-version-specific.
3. **Preserve working optimizations (value preservation):** When delivering a fix (SOLVE or HYBRID), make it minimal, idiomatic, and surgical. Retain existing working optimizations (caching, connection pooling, concurrency guards, strict validation); never delete or bypass a valid optimization just to silence a bug.
4. **Pause on wide blast radius:** If the fix touches more than a localized function, breaks an interface, or involves meaningful trade-offs, halt before editing and present a brief options comparison (pros, cons, risk) for user alignment.
5. **Exact verification step:** Specify the concrete command, test, or output that confirms the fix resolved the root cause.
6. **Honesty fallback (mandatory):** If the root cause cannot be determined with confidence, say so plainly — never fabricate a fix. State what is verified, what remains unknown, and the single highest-signal next diagnostic step.

### Output Elements

Include only the elements supported by evidence (adapt headings to the user's language; no decorative emoji headers or unsolicited trailing quizzes):

- **Root cause:** Underlying mechanism, `file:line`, and end-to-end context.
- **Fix (or next step in GUIDE mode):** Minimal correction preserving existing optimizations (omit if uncertain).
- **How to verify:** Exact check and expected result.
- **Blast radius & caveats (when non-trivial):** Affected callers, downstream state, version limits, or edge cases.
