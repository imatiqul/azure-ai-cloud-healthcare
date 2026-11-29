"""Shared plumbing: file access, configuration, findings, the check registry, evidence hashing and the audit log.

Nothing here talks to the network. Checks are pure functions of files, plus one adapter call for approval checks.
"""
from __future__ import annotations

import copy
import errno
import fnmatch
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

KIT_DIR = ".specify/agentic"
PROFILES = ("lite", "standard", "regulated")
GATES = ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7")
#: Gates each profile requires for a spec (G0 belongs to the constitution, not to a spec).
PROFILE_GATES = {
    "lite": ("G1", "G3", "G5"),
    "standard": ("G1", "G2", "G3", "G4", "G5", "G6", "G7"),
    "regulated": ("G1", "G2", "G3", "G4", "G5", "G6", "G7"),
}
TIERS = ("low", "medium", "high", "critical")
DECISIONS = ("approve", "reject", "approve-with-conditions")


class KitError(Exception):
    """A problem with inputs that stops a check from running at all."""


class Outside(KitError):
    """A file or a folder of the working tree that a link or `..` leads out of the project, asked of a reader that is held to
    the project."""


#: Set in the environment of a process that reads a project for someone else, as the MCP server sets it for itself when it
#: starts: from then on the kit's reader opens no file of the working tree that leads out of the project, and lists nothing
#: of a folder that does (HQR-9). A person's own commands do not set it, and read as they did.
CONTAINED = "AGENTIC_READS_CONTAINED"


_PARSED: dict[str, Any] = {}   # parsed YAML by the hash of its text; see Source.yaml


def unix_line_ends(data: bytes) -> bytes:
    """A file's bytes with CRLF read as LF, unless git would take the file for binary (WIN-8).

    Git for Windows, as it is installed, keeps LF in a commit and writes CRLF to the working copy, and Python
    on Windows writes CRLF for text unless told otherwise. So one file is two byte strings, and a hash of the
    one is not a hash of the other. Whatever the kit hashes or compares is read through this. Binary is what
    git takes for binary: a NUL byte in the first 8000 bytes. Such a file is left as it is."""
    return data if b"\0" in data[:8000] else data.replace(b"\r\n", b"\n")


class Source:
    """Reads repository files either from the working tree or from a git ref.

    Trust-sensitive files (roles, kit config) are read from the base branch in CI so that a
    pull request cannot relax them by editing its own copy.
    """

    def __init__(self, root: str | Path, ref: str | None = None):
        self.root = Path(root).resolve()
        self.ref = ref

    def at(self, ref: str | None) -> "Source":
        return Source(self.root, ref)

    def _git(self, *args: str) -> str:
        p = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True)
        if p.returncode:
            raise KitError(f"git {' '.join(args)} failed: {p.stderr.decode(errors='replace').strip()}")
        return p.stdout.decode("utf-8", errors="replace")

    def exists(self, rel: str) -> bool:
        if self.ref is None:
            return (self.root / rel).is_file()
        p = subprocess.run(["git", "-C", str(self.root), "cat-file", "-e", f"{self.ref}:{rel}"], capture_output=True)
        return p.returncode == 0

    def _leads_out(self, path: Path) -> bool:
        """Whether a path of the working tree ends outside the project, through a link or `..`. Nothing at it is opened."""
        real = path.resolve()
        return real != self.root and self.root not in real.parents

    def read_bytes(self, rel: str) -> bytes:
        """The file's content, the same from a working copy and from a commit: see `unix_line_ends`. Where the process is
        held to the project (`CONTAINED`), a file of the working tree that leads out of it is refused by where its path
        leads, before it is opened (HQR-9)."""
        if self.ref is None:
            if os.environ.get(CONTAINED) and self._leads_out(self.root / rel):
                raise Outside(f"{rel} leads out of the project, and this process reads no file outside it")
            return unix_line_ends((self.root / rel).read_bytes())
        p = subprocess.run(["git", "-C", str(self.root), "show", f"{self.ref}:{rel}"], capture_output=True)
        if p.returncode:
            raise KitError(f"{rel} not found at {self.ref}")
        return unix_line_ends(p.stdout)

    def read(self, rel: str) -> str:
        return self.read_bytes(rel).decode("utf-8-sig", errors="replace")

    def files(self, under: str = "") -> list[str]:
        """Repository-relative paths of regular files, '/'-separated, sorted. Where the process is held to the project
        (`CONTAINED`), a folder of the working tree that leads out of it is refused, and nothing is listed that lies under
        such a folder further down, whether or not the walk goes through a link there: no name comes from outside the
        project (HQR-9)."""
        if self.ref is None:
            base = self.root / under if under else self.root
            held = bool(os.environ.get(CONTAINED))
            if held and self._leads_out(base):
                raise Outside(f"{under} leads out of the project, and this process lists no folder outside it")
            if not base.exists():
                return []
            out, ours = [], {}
            for p in base.rglob("*"):
                rel = p.relative_to(self.root).as_posix()
                if p.is_file() and not rel.startswith(".git/") and "/node_modules/" not in f"/{rel}":
                    if held:
                        if p.parent not in ours:  # each folder is asked once
                            ours[p.parent] = not self._leads_out(p.parent)
                        if not ours[p.parent]:
                            continue
                    out.append(rel)
            return sorted(out)
        listing = self._git("ls-tree", "-r", "--name-only", self.ref, "--", under or ".")
        return sorted(x for x in listing.splitlines() if x)

    def yaml(self, rel: str) -> Any:
        """The file, parsed. The same text is parsed once in a process, and every caller gets a copy of its own.

        A check asks for the same file many times: on a project of 25 specs the duplicate check asked for the system
        map about 1,300 times, and parsing it each time took more than a minute. The file is still read each time,
        so text that changed is parsed again.
        """
        text = self.read(rel)
        key = hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()
        if key not in _PARSED:
            try:
                value = yaml.safe_load(text)
            except yaml.YAMLError as exc:
                raise KitError(f"{rel} is not valid YAML: {exc}") from exc
            if len(_PARSED) >= 512:
                _PARSED.clear()
            _PARSED[key] = value
        return copy.deepcopy(_PARSED[key])


@dataclass
class Finding:
    check: str
    message: str
    path: str = ""

    def line(self) -> str:
        return f"{self.check}: {self.message}" + (f" [{self.path}]" if self.path else "")


@dataclass
class Result:
    check: str
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    not_run: str | None = None  # reason, when the check could not run

    @property
    def ok(self) -> bool:
        return not self.findings and self.not_run is None

    def fail(self, message: str, path: str = "") -> None:
        self.findings.append(Finding(self.check, message, path))

    def as_dict(self) -> dict:
        return {"check": self.check, "ok": self.ok, "not_run": self.not_run,
                "findings": [f.line() for f in self.findings], "notes": self.notes}


@dataclass
class Context:
    src: Source  # the change under review (working tree, or the PR head in CI)
    trusted: Source  # where trust-sensitive files are read from (the base branch in CI)
    options: dict[str, Any] = field(default_factory=dict)
    _kit: dict | None = None

    def kit(self) -> dict:
        if self._kit is None:
            path = f"{KIT_DIR}/kit.yml"
            holder = self.trusted if self.trusted.exists(path) else self.src
            if not holder.exists(path):
                raise KitError(f"{path} is missing; run the init command")
            data = holder.yaml(path)
            if not isinstance(data, dict):
                raise KitError(f"{path} must be a mapping")
            self._kit = data
        return self._kit

    @property
    def profile(self) -> str:
        return str(self.kit().get("profile", ""))

    def roles(self) -> dict:
        path = f"{KIT_DIR}/roles.yml"
        holder = self.trusted if self.trusted.exists(path) else self.src
        if not holder.exists(path):
            raise KitError(f"{path} is missing")
        data = holder.yaml(path)
        if not isinstance(data, dict):
            raise KitError(f"{path} must be a mapping")
        return data

    def pack(self, name: str) -> dict | None:
        """A domain pack, read from the base like kit.yml, so a change cannot weaken a pack it is checked against.

        Falls back to the working tree only when the base has no copy (the change that installs the pack).
        """
        path = f"{KIT_DIR}/packs/{name}.yml"
        holder = self.trusted if self.trusted.exists(path) else self.src
        if not holder.exists(path):
            return None
        data = holder.yaml(path)
        return data if isinstance(data, dict) else {}

    def packs(self) -> list[tuple[str, dict]]:
        """(name, content) of each active domain pack that is installed."""
        out = []
        for name in self.kit().get("domain_packs") or []:
            body = self.pack(str(name))
            if body is not None:
                out.append((str(name), body))
        return out

    def specs(self) -> list[str]:
        """Spec ids: directories under specs/ that contain spec.md."""
        return sorted({p.split("/")[1] for p in self.src.files("specs") if p.count("/") >= 2 and p.endswith("/spec.md")})


@dataclass
class Check:
    id: str
    requirements: tuple[str, ...]
    profiles: tuple[str, ...]
    summary: str
    run: Callable[[Context, Result], None]


REGISTRY: dict[str, Check] = {}

# Extension points for sibling extensions (agentic-system, agentic-team). Each is a list of callables.
ROLE_HOOKS: list = []      # (ctx, spec, gate) -> extra roles that must approve
MANIFEST_HOOKS: list = []  # (ctx, spec, manifest) -> None; may add fields to the trace manifest
CLI_HOOKS: list = []       # (subparsers) -> None; adds commands
SAMPLE_HOOKS: list = []    # (root) -> None; extends the self-test sample project before decisions are written
FIXTURE_HOOKS: list = []   # () -> dict of extra self-test fixtures
LANE_HOOKS: list = []      # (ctx, spec) -> "fast" when impact analysis puts a spec on the fast lane, else None
BRIEF_HOOKS: list = []     # (ctx, spec, gate) -> list of (heading, lines) added to the reviewer brief
VIEW_HOOKS: dict = {}      # report name -> (ctx) -> markdown; sibling extensions add views
METRIC_HOOKS: list = []    # (ctx) -> list of {metric, value, source}; a row with no value is not shown (TRC-14)
FINDER_HOOKS: list = []    # (ctx) -> list of {rule, path, line, text}: findings that waivers and the baseline can cover
ARTIFACT_HOOKS: list = []  # (ctx, spec) -> list of path patterns: files that are part of what the spec changes (QLT-1)
READING_HOOKS: list = []   # (ctx, spec) -> list of path patterns a verifier may also read: what the spec depends on (QLT-1)
WHY_HOOKS: list = []       # (ctx, path, spec) -> list of lines for the `why` trace: what the file is and what the spec reaches (TRC-19)
IMPLEMENTATION_HOOKS: list = []  # (ctx) -> {spec: short phrases}: what shows that work on a spec's tasks is in this tree (GOV-4)
CHANGESET_HOOKS: list = []  # (ctx, spec) -> list of (heading, lines): sections that a sibling extension adds to a change's page (CHS-2)
RULE_OWNERS: dict[str, str] = {}  # suppression rule id -> check id that reports it (default CK-WAIVER)


def load_plugins(launcher_dir: Path) -> list[str]:
    """Import agentic_kit_* packages from sibling extensions so their checks and commands register.

    Layout, both in this repository and when installed: <extensions>/<id>/scripts/<package>/.
    """
    import importlib
    import sys
    loaded = []
    extensions = launcher_dir.parent.parent
    folders = sorted(extensions.glob("agentic-*/scripts"))
    for scripts in folders:  # every extension is importable before any is imported: one may build on another
        if str(scripts) not in sys.path:
            sys.path.insert(0, str(scripts))
    for scripts in folders:
        for pkg in sorted(scripts.glob("agentic_kit_*/__init__.py")):
            importlib.import_module(pkg.parent.name)
            loaded.append(pkg.parent.name)
    return loaded


def check(id: str, requirements: tuple[str, ...], summary: str, profiles: tuple[str, ...] = PROFILES):
    def wrap(fn: Callable[[Context, Result], None]):
        REGISTRY[id] = Check(id, requirements, profiles, summary, fn)
        return fn
    return wrap


def run_check(id: str, ctx: Context) -> Result:
    chk = REGISTRY[id]
    res = Result(id)
    try:
        if id != "CK-PROFILE" and ctx.profile in PROFILES and ctx.profile not in chk.profiles:
            res.notes.append(f"skipped: not required by the {ctx.profile} profile")
            return res
        chk.run(ctx, res)
    except KitError as exc:
        res.not_run = str(exc)
    return res


# ── front matter ────────────────────────────────────────────────────────────────

_FM = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)


def front_matter(text: str) -> dict:
    m = _FM.match(text)
    if not m:
        return {}
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError as exc:
        raise KitError(f"front matter is not valid YAML: {exc}") from exc
    return data if isinstance(data, dict) else {}


# ── evidence hash (TRC-18) ──────────────────────────────────────────────────────

def evidence_hash(src: Source, spec: str, gate: str, files: list[str]) -> str:
    """sha256 over the spec id, the gate id and each evidence file's path and content hash.

    Paths are sorted, so the order in a decision record does not matter. A missing file raises:
    an approval must never be bound to something that is not there. So does a file of the working tree that a link or `..`
    leads out of the project, before anything is opened, and a file that cannot be read (HQR-5): evidence is a file in the
    project, and a record names its files itself.
    """
    h = hashlib.sha256()
    h.update(b"agentic-evidence/1\n" + spec.encode() + b"\n" + gate.encode() + b"\n")
    top = Path(src.root).resolve() if src.ref is None else None
    for rel in sorted(set(files)):
        if top is not None:
            real = (Path(src.root) / rel).resolve()
            if real != top and top not in real.parents:
                raise KitError(f"evidence file {rel} leads out of the project, and evidence has to be a file in it")
        if not src.exists(rel):
            raise KitError(f"evidence file {rel} does not exist")
        try:
            content = src.read_bytes(rel)
        except OSError as exc:
            raise KitError(f"evidence file {rel} could not be read ({type(exc).__name__}: {exc.strerror or exc})") from None
        h.update(rel.encode() + b"\0" + hashlib.sha256(content).hexdigest().encode() + b"\n")
    return "sha256:" + h.hexdigest()


def approval_line(gate: str, decision: str, digest: str) -> str:
    """The line a reviewer pastes into their review."""
    return f"gate {gate} {decision} {digest}"


_LINE = re.compile(r"^\s*gate\s+(G[0-7])\s+(approve|reject|approve-with-conditions)\s+(sha256:[0-9a-f]{64})\s*$", re.M)


def parse_approval_lines(body: str) -> list[tuple[str, str, str]]:
    return _LINE.findall(body or "")


# ── audit log (TRC-5 to TRC-7) ──────────────────────────────────────────────────

GENESIS = "sha256:" + "0" * 64


def entry_hash(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return "sha256:" + hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


#: 0 where the system cannot open a file without following a link at its path, as on Windows.
NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def refuse_link(root: Path, rel: str) -> None:
    """Raise where a link is at the path of one of the kit's own logs (HQR-7). A decision log and an audit log are regular
    files of the project: the kit writes neither through a link, wherever the link leads."""
    if (Path(root) / rel).is_symlink():
        raise KitError(f"{rel} is a link, and the kit writes a log only as a file of its own: nothing was written through it")


def open_log(root: Path, rel: str, mode: str):
    """Open one of the kit's own logs to write it anew ("w") or to add to it ("a"), as UTF-8 with \\n line ends, without
    following a link at its path (HQR-7).

    Where the system can open a file that way, the open itself refuses a link, so one put there after `refuse_link` asked is
    not followed either. Where it cannot, as on Windows, the question and the open are two steps. The folders above the log
    are opened as any path is: a link among them is followed."""
    refuse_link(root, rel)
    path = Path(root) / rel
    if not NOFOLLOW:
        return path.open(mode, encoding="utf-8", newline="\n")
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | NOFOLLOW | (os.O_APPEND if mode == "a" else os.O_TRUNC), 0o666)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK):  # a link took the place of the log after the question above
            raise KitError(f"{rel} is a link, and the kit writes a log only as a file of its own: nothing was written through it") from None
        raise
    try:
        return os.fdopen(fd, mode, encoding="utf-8", newline="\n")
    except BaseException:
        os.close(fd)
        raise


def audit_append(root: Path, log: str, actor: dict, action: str, **fields: Any) -> dict:
    """Append one entry to .specify/agentic/audit/<log>.jsonl and return it. A link at the log's path is refused before the
    log is read, and the entry is not added through one (HQR-7)."""
    import datetime
    rel = f"{KIT_DIR}/audit/{log}.jsonl"
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    refuse_link(root, rel)
    prev, seq, start = GENESIS, 0, ""
    if path.exists():
        text = path.read_text(encoding="utf-8")
        lines = [x for x in text.splitlines() if x.strip()]
        if lines:
            last = json.loads(lines[-1])
            prev, seq = last["hash"], int(last["seq"])
        if text and not text.endswith("\n"):
            start = "\n"  # the last entry has no line end: the new one still goes on a line of its own (PRV-15)
    entry = {"seq": seq + 1, "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "actor": actor, "action": action, **fields, "prev": prev}
    entry["hash"] = entry_hash(entry)
    with open_log(root, rel, "a") as fh:
        fh.write(start + json.dumps(entry, sort_keys=True, separators=(",", ":")) + "\n")
    return entry


def match_any(path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g.rstrip("/") + "/*") for g in globs)
