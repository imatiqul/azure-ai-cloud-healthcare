"""The tool allowlist (AGT-20): agents reach only the MCP servers a person approved, at the version approved.

An MCP server is code that runs with the agent's access and text that the agent reads as instructions. A server
added in passing, or one that quietly changes under a floating version, is a way into the repository that no review
saw. This check compares every MCP server configured for a coding agent with `.specify/agentic/tools.yml`, which
is read from the base branch: a change cannot add a server and approve it in the same breath. Where the base branch
has no allowlist yet, the one a change brings counts for the servers the base branch already has, and for no other
(REV-5).
"""
from __future__ import annotations

import json
import posixpath
import re

from agentic_kit.core import KIT_DIR, PROFILES, Context, KitError, Result, check

TOOLS = f"{KIT_DIR}/tools.yml"
SCHEMA = "agentic-tools/1"
SYS = ("standard", "regulated")
#: Files where coding agents read MCP servers from, and the key that holds them.
CONFIG_FILES = {
    ".mcp.json": "mcpServers",
    ".cursor/mcp.json": "mcpServers",
    ".vscode/mcp.json": "servers",
    ".gemini/settings.json": "mcpServers",
    ".kiro/settings/mcp.json": "mcpServers",
    ".claude/settings.json": "mcpServers",
    ".claude/settings.local.json": "mcpServers",
    ".codex/config.toml": "mcp_servers",
}
RUNNERS = {"npx", "bunx", "pnpx", "uvx", "pipx"}
#: These resolve `name@1` and `name@1.2` as ranges: the newest release that fits, which may be another one tomorrow (REV-6).
NPM_RUNNERS = {"npx", "bunx", "pnpx"}
_VERSIONED = re.compile(r".+(?:@|==)\d[\w.+-]*$")
_EXACT_NPM = re.compile(r".+@\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.+-]+)?$")
_SECRET = re.compile(r"[A-Za-z0-9_\-]{24,}")
SKELETON = f"""schema: {SCHEMA}
# The MCP servers coding agents may use in this repository. Read from the base branch.
# reviewed_by is the id under which the person who allowed the server is listed in roles.yml.
# A server launched through npx, uvx or similar must name an exact version; a container image must name a digest.
mcp_servers: []
#  - {{name: github, command: npx, args: ["-y", "@modelcontextprotocol/server-github@2025.4.8"], reviewed_by: <person>, reason: <why agents need it>}}
#  - {{name: docs, url: "https://mcp.example.com/mcp", reviewed_by: <person>, reason: <why>}}
"""


def _load(ctx: Context, rel: str):
    text = ctx.src.read(rel)
    if rel.endswith(".toml"):
        try:
            import tomllib
        except ImportError:  # Python 3.10
            return None
        return tomllib.loads(text)
    return json.loads(text)


def asked(ctx: Context) -> bool:
    """Whether CK-TOOL-ALLOWLIST runs for this project, by the rule the kit runs any check by: not in Lite."""
    return ctx.profile not in PROFILES or ctx.profile in SYS


def client_files(ctx: Context) -> dict[str, str]:
    """The files coding agents read MCP servers from, and the key that holds them: the eight the kit knows, and those that
    `kit.yml` adds under `team.tools.files`. CK-PATH-DIFF leaves these to this check where it is asked (MSC-1)."""
    extra = {_from_root(f): "mcpServers" for f in ((ctx.kit().get("team") or {}).get("tools") or {}).get("files") or []
             if str(f).strip()}
    return {**CONFIG_FILES, **extra}


def _from_root(path) -> str:
    """A path from the project's root in the form git gives a changed file: no `./`, `/` between parts (MSC-7)."""
    return posixpath.normpath(str(path).strip().replace("\\", "/"))


def configured(ctx: Context) -> tuple[list[dict], list[tuple[str, str]]]:
    """Every MCP server an agent configuration in the repository names: ([{file, name, command, args, url, env}], [(problem, file)])."""
    found, problems = [], []
    for rel, key in client_files(ctx).items():
        if not ctx.src.exists(rel):
            continue
        try:
            data = _load(ctx, rel)
        except (ValueError, Exception) as exc:  # noqa: BLE001 - any parse error is reported the same way
            problems.append((f"cannot be read ({type(exc).__name__}); MCP servers in it cannot be checked", rel))
            continue
        if data is None:
            problems.append(("is TOML, which this Python version cannot read; run the checks on Python 3.11 or later", rel))
            continue
        if not isinstance(data, dict):
            continue
        if data.get("enableAllProjectMcpServers") is True:
            problems.append(("sets enableAllProjectMcpServers: any server added to .mcp.json would be trusted without a person looking", rel))
        servers = data.get(key)
        for name, body in (servers or {}).items() if isinstance(servers, dict) else []:
            if isinstance(body, dict):
                found.append({"file": rel, "name": str(name), "command": str(body.get("command") or ""), "args": [str(a) for a in body.get("args") or []],
                              "url": str(body.get("url") or body.get("httpUrl") or ""), "env": body.get("env") or {}})
    return found, problems


def _launch(server: dict) -> tuple:
    return server["file"], server["name"], server["command"], tuple(server["args"]), server["url"]


def on_base(ctx: Context) -> set[tuple] | None:
    """The servers the base branch configures, when the allowlist under judgement is the change's own: a base branch is
    given and has none. Otherwise None, and the allowlist counts for whatever it names."""
    if ctx.trusted.ref is None or ctx.trusted.exists(TOOLS):
        return None
    base = Context(ctx.trusted, ctx.trusted, ctx.options, ctx.kit())  # the kit.yml this run goes by, also where the base branch has none
    return {_launch(s) for s in configured(base)[0]}


def allowlist(ctx: Context) -> tuple[dict[str, dict] | None, list[str]]:
    """The servers that may run, by name, and what is wrong with the allowlist. Which servers may run is read from the base
    branch where it has an allowlist (AGT-20); the allowlist's form is judged as the change brings it (MSC-6), so that a
    name that is no person fails on the change that brings it, and a change that mends one passes."""
    holder = ctx.trusted if ctx.trusted.exists(TOOLS) else ctx.src
    if not holder.exists(TOOLS):
        return None, []
    allowed, problems = _read_allowlist(ctx, holder)
    if holder is not ctx.src and ctx.src.exists(TOOLS):
        problems = _read_allowlist(ctx, ctx.src)[1]
    return allowed, problems


def _read_allowlist(ctx: Context, holder) -> tuple[dict[str, dict], list[str]]:
    data = holder.yaml(TOOLS)
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return {}, [f"must be a mapping with schema {SCHEMA}"]
    out, problems = {}, []
    people = None
    for entry in data.get("mcp_servers") or []:
        if not isinstance(entry, dict) or not entry.get("name"):
            problems.append("each mcp_servers entry needs a name")
            continue
        if not entry.get("reviewed_by") or not str(entry.get("reason") or "").strip():
            problems.append(f"server {entry['name']} needs reviewed_by and reason: someone decided agents may use it, and why")
        else:  # the one who allowed it is a person of roles.yml, as the roles file stands on the base branch (MSC-2)
            if people is None:
                people = _people(ctx)
            names = entry["reviewed_by"] if isinstance(entry["reviewed_by"], list) else [entry["reviewed_by"]]
            for name in names:
                if isinstance(people, str):
                    problems.append(f"server {entry['name']}: reviewed_by cannot be checked, {people}")
                    break
                if str(name).strip().lower() not in people:
                    problems.append(f"server {entry['name']}: reviewed_by names {name}, who is no person in roles.yml. "
                                    "The person who allowed a server is named by their id there")
        out[str(entry["name"])] = entry
    return out, problems


def _people(ctx: Context) -> set[str] | str:
    """The ids of the people of roles.yml, in lower case; or why roles.yml could not be read."""
    try:
        roles = ctx.roles()
    except KitError as exc:
        return str(exc)
    return {str(p.get("id", "")).strip().lower() for p in roles.get("people") or [] if isinstance(p, dict) and p.get("id")}


def unpinned(command: str, args: list[str]) -> str | None:
    """Why this launch could run different code tomorrow, or None."""
    base = command.rsplit("/", 1)[-1].lower()
    if any(a.endswith("@latest") or a.endswith(":latest") for a in args):
        return "it asks for 'latest'"
    if base in RUNNERS:
        package = next((a for a in args if not a.startswith("-") and a not in ("run", "exec", "dlx")), None)
        if package is None:
            return "it names no package"
        if not (_EXACT_NPM if base in NPM_RUNNERS else _VERSIONED).fullmatch(package):
            return f"{package} names no exact version"
    if base in ("docker", "podman") and not any("@sha256:" in a for a in args):
        return "its container image is not named by digest"
    return None


@check("CK-TOOL-ALLOWLIST", ("AGT-20",), "every MCP server configured for an agent is on the allowlist, unchanged, and pinned to a version", profiles=SYS)
def ck_tool_allowlist(ctx: Context, res: Result) -> None:
    found, problems = configured(ctx)
    for message, rel in problems:
        res.fail(f"{rel} {message}", rel)
    allowed, bad = allowlist(ctx)
    for message in bad:
        res.fail(message, TOOLS)
    if not found:
        if allowed is None:
            res.notes.append("no MCP server is configured for an agent in this repository")
        return
    if allowed is None:
        res.fail(f"{len(found)} MCP server(s) are configured for agents and there is no allowlist. Create {TOOLS} and have each server reviewed", found[0]["file"])
        return
    before = on_base(ctx)
    for s in found:
        where = s["file"]
        entry = allowed.get(s["name"])
        if entry is None:
            res.fail(f"MCP server '{s['name']}' is not on the allowlist. A server is code that runs with the agent's access; add it to {TOOLS} in a change of its own", where)
            continue
        if before is not None and _launch(s) not in before:
            res.fail(f"MCP server '{s['name']}' and the allowlist that approves it arrive in the same change. The allowlist is read from the base branch, "
                     f"which has none yet: merge the allowlist first, then add or change the server in a change of its own", where)
            continue
        if s["url"]:
            if s["url"] != str(entry.get("url") or ""):
                res.fail(f"MCP server '{s['name']}' points at a different address from the one that was reviewed", where)
            if not s["url"].startswith("https://"):
                res.fail(f"MCP server '{s['name']}' is not reached over https", where)
        else:
            if s["command"] != str(entry.get("command") or "") or s["args"] != [str(a) for a in entry.get("args") or []]:
                res.fail(f"MCP server '{s['name']}' is launched differently from what was reviewed "
                         f"({' '.join([s['command']] + s['args'])[:140]}). Review the new launch and update the allowlist first", where)
            why = unpinned(s["command"], s["args"])
            if why:
                res.fail(f"MCP server '{s['name']}' is not pinned: {why}. What runs must be what was reviewed", where)
        for key, value in (s["env"] or {}).items():
            if isinstance(value, str) and "${" not in value and not value.startswith("$") and _SECRET.fullmatch(value):
                res.fail(f"MCP server '{s['name']}' has what looks like a credential stored in {key}; reference an environment variable instead", where)
