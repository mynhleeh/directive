"""Convert shared agent fields and preserve destination-owned configuration."""
import json
import re
import tomllib


import sync_claude_mirror as mirror


FIELDS = ("name", "description", "developer_instructions")


def read_agent(raw):
    data = tomllib.loads(raw.decode("utf-8"))
    for key in FIELDS:
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Missing or invalid agent field: {key}")
    return data


def render_agent(shared, existing):
    """Patch simple top-level assignments and verify the whole parsed document."""
    if existing is None:
        return "".join(f"{k} = {json.dumps(shared[k], ensure_ascii=False)}\n"
                       for k in FIELDS).encode()
    original = read_agent(existing)
    lines = existing.decode().splitlines(keepends=True)
    for key, value in shared.items():
        if original[key] == value:
            continue
        for i, line in enumerate(lines):
            if not re.match(rf"^\s*{key}\s*=", line):
                continue
            for end in range(i + 1, len(lines) + 1):
                try:
                    entry = tomllib.loads("".join(lines[i:end]))
                except tomllib.TOMLDecodeError:
                    continue
                if entry.get(key) == original[key]:
                    lines[i:end] = [f"{key} = {json.dumps(value, ensure_ascii=False)}\n"]
                break
            break
    result = "".join(lines).encode()
    if read_agent(result) != {**original, **shared}:
        raise ValueError("Cannot preserve TOML structure; review the destination assignment")
    return result


def shared_fields(raw, side):
    if side == "codex":
        data = read_agent(raw)
        return {k: data[k] for k in FIELDS}
    parsed = mirror.parse_markdown(raw.decode())
    name, description = mirror._require_agent_identity(parsed, side)
    return dict(name=name, description=description, developer_instructions=parsed.body)


def convert_agent(raw, source, target, existing, fields, accepted_unmapped=(), merged_fields=None):
    shared = shared_fields(raw, source)
    if existing is None and set(fields) != set(FIELDS):
        raise ValueError("A new agent needs all three shared fields")
    old = shared_fields(existing, target) if existing is not None else {}
    if old and shared["name"] != old["name"]:
        raise ValueError("Different agent identities at source and target")
    if merged_fields:
        if set(merged_fields) - set(fields) or "name" in merged_fields or not all(
            isinstance(text, str) and text.strip() for text in merged_fields.values()
        ):
            raise ValueError("Reviewed merge must use selected description or instruction fields")
        shared.update(merged_fields)
    if not merged_fields and source != "codex" and target != "codex" and set(fields) == set(FIELDS):
        convert = mirror.transform_agent_to_claude if target == "claude" else mirror.transform_agent_to_agents
        return convert(raw.decode(), existing.decode() if existing is not None else None).encode()
    if source == "codex":
        native = read_agent(raw)
        sensitive = set(native) - set(FIELDS) - {"model", "model_reasoning_effort", "nickname_candidates"}
    else:
        parsed = mirror.parse_markdown(raw.decode())
        sensitive = (set(parsed.fields) | set(parsed.raw_blocks)) & {
            "tools", "disallowedTools", "permissionMode", "sandbox_mode", "hooks",
            "mcpServers", "isolation", "maxTurns", "skills"}
        if target == "codex" and str(parsed.fields.get("subagent", "")).lower() == "false":
            raise ValueError("Source explicitly disables subagent use")
    if sensitive and "codex" in (source, target) and set(accepted_unmapped) != sensitive:
        raise ValueError(f"Review source restrictions before conversion: {sorted(sensitive)}")
    updates = {k: shared[k] for k in fields}
    if target == "codex":
        return render_agent(updates, existing)
    parsed = mirror.parse_markdown(existing.decode() if existing is not None else "")
    props = dict(parsed.fields)
    merged = {**old, **updates}
    props.update(name=merged["name"], description=merged["description"])
    raw_text = mirror.render_markdown(list(props.items()), parsed.raw_blocks,
                                      merged["developer_instructions"], parsed.eol, parsed.raw_inline)
    result = raw_text.encode()
    if shared_fields(result, target) != merged:
        raise ValueError("Cannot represent shared fields in destination Markdown")
    return result
