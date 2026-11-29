"""The pipeline entry point (PIP-1 to PIP-5): one non-interactive command any CI/CD system can run.

`connect run` runs every check, works out what changed, tells people, and exits with the check result. It takes no
input and asks no question. `connect mirror` turns pull-request reviews that already carry a gate's approval line
into decision records; it creates no approval, and CK-APPROVER and CK-GATE-MIRROR still judge the review itself.
"""
from __future__ import annotations

import argparse
import re

from agentic_kit import adapters
from agentic_kit.checks_gov import record_faults, required_gates
from agentic_kit.core import REGISTRY, Context, KitError, evidence_hash, parse_approval_lines, run_check
from agentic_kit.lanes import approved_records

from . import notify

def run_checks(ctx: Context) -> list:
    return [run_check(cid, ctx) for cid in sorted(REGISTRY) if cid != "CK-SELFTEST"]


def exit_code(ctx: Context, results: list) -> int:
    if any(r.findings for r in results):
        return 1
    if any(r.not_run for r in results):
        try:
            return 0 if ctx.profile == "lite" else 2
        except KitError:
            return 2
    return 0


def summary(ctx: Context, results: list, events: list, deliveries: list, templates: dict | None = None) -> str:
    failed = [r for r in results if r.findings]
    not_run = [r for r in results if r.not_run]
    lines = ["# agentic-spec-kit", "", f"**Checks:** {len(results) - len(failed) - len(not_run)} passed, {len(failed)} failed, {len(not_run)} not run"]
    for r in failed:
        lines += [f"- **{r.check}** failed"] + [f"  - {f.line()}" for f in r.findings[:5]] + ([f"  - and {len(r.findings) - 5} more"] if len(r.findings) > 5 else [])
    for r in not_run:
        lines.append(f"- **{r.check}** did not run: {r.not_run}")
    rows = notify.board(ctx)
    if rows:
        gates = list(dict.fromkeys(g for row in rows for g in row["gates"]))
        lines += ["", "## Gates", "", "| Spec | " + " | ".join(gates) + " |", "|---|" + "---|" * len(gates)]
        for row in rows:
            lines.append(f"| {row['spec']} | " + " | ".join(row["gates"].get(g, "not needed") for g in gates) + " |")
    if events:
        lines += ["", "## What changed"] + [f"- {notify.title(e, templates)}" for e in events]
    if deliveries:
        lines += ["", "## Notifications"] + [f"- {d['event']} to {d['channel']}: {d['status']}" for d in deliveries]
    return "\n".join(lines) + "\n"


def merged_change(ctx: Context, commit: str) -> str | None:
    """The pull request that was merged as this commit, as `pull/<n>`, or None where none was (BWR-5). Asked of the
    enforcement adapter's `pulls`, which lists for a merge commit the pull request merged as it."""
    for row in adapters.enforcement(ctx).pulls([commit]):
        if row.get("state") == "merged" and adapters.same_commit(str(row.get("merge_commit") or ""), commit):
            return str(row.get("change"))
    return None


def merged_from(ctx: Context, commit: str) -> list[tuple[str, str]]:
    """The merged pull requests that hold this commit, each as (`pull/<n>`, the commit it was merged as) (LRV-1). For a
    review that came after the merge, this is how the merge is found from the commit the review is on. Asked of the
    enforcement adapter's `pulls`, as `merged_change` asks it."""
    return [(str(row.get("change")), str(row.get("merge_commit")))
            for row in adapters.enforcement(ctx).pulls([commit]) if row.get("state") == "merged" and row.get("merge_commit")]


_COMMIT_ID = re.compile(r"[0-9a-fA-F]{7,64}")


def message_lines(ctx: Context, merged: str) -> list[tuple[str, str, str]]:
    """The approval lines in the message of the merge commit, as (gate, decision, evidence hash); none where git cannot
    give the message (LRV-3). They are read to say where a line is. Nothing is taken from them: a message is not a review."""
    import subprocess
    if not _COMMIT_ID.fullmatch(merged or ""):  # what is passed to git is the id of a commit and nothing else
        return []
    try:
        done = subprocess.run(["git", "-C", str(ctx.src.root), "log", "-1", "--format=%B", merged], capture_output=True)
    except OSError:
        return []
    return parse_approval_lines(done.stdout.decode("utf-8", errors="replace")) if done.returncode == 0 else []


def line_in_message(spec: str, gate: str, decision: str, change: str, merged: str) -> dict:
    """The row for a gate that no review states and whose line is in the message of the merge commit (LRV-3): where the
    line is, where alone it counts, and what to do. Nothing is taken from the message."""
    if decision == "reject":
        counts, do = "a person's review that requests changes", f"Send {change} back with it in such a review"
    else:
        counts, do = "a person's approving review", f"Approve {change} with it"
    return {"spec": spec, "gate": gate, "decision": decision, "missing": [], "written": False, "approvals": [],
            "note": (f"the line is in the message of the merge commit {merged[:12]}, and a line counts only in the text of {counts}. {do}: "
                     "where the enforcement channel takes a review after the merge, as GitHub takes an approval, the gate is recorded "
                     "from that review")}


def in_history(ctx: Context, commit: str, merged: str) -> bool | None:
    """Is `commit` in the history of `merged`, as a commit merged with a merge commit is? None where the folder is no git
    repository, so git cannot say; that is so in tests only (PRV-14). A commit this clone does not hold is not."""
    import subprocess
    root = str(ctx.src.root)
    try:
        inside = subprocess.run(["git", "-C", root, "rev-parse", "--git-dir"], capture_output=True)
        if inside.returncode != 0:
            return None
        done = subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor", commit, merged], capture_output=True)
    except OSError:
        return None
    return done.returncode == 0


def mirror(ctx: Context, change: str, commit: str | None, write: bool = False, merged: str | None = None) -> list[dict]:
    """Find reviews on `change` that carry an approval line for the current evidence of a gate, and mirror them.

    A gate is mirrored only when every role it needs is covered by an approving review from a person who holds that
    role, or when someone sent it back. Returns one row per gate looked at. A row that could be recorded and is not
    says why in `note`:

    - a review that approves with conditions: the conditions are the reviewer's to state, and nothing here can pick
      them out of a review (REV-8);
    - a reviewer who also wrote the change, in a project that forbids the single-approver exception. Where the project
      allows it, the record carries the exception, as CK-APPROVER asks (REV-9);
    - with no `commit` given, reviews that carry the line on more than one commit: a record names one (BWR-5);
    - with `merged`, the commit the pull request was merged as: a reviewed commit that is not in its history, as after
      a squash or a rebase. A record names that commit, and the checks of the default branch could not find it (PRV-14);
    - with `merged`, a gate that no review states and whose line is in the message of the merge commit: the row says
      where the line is, and nothing is taken from it (LRV-3);
    - a gate that no review states and whose line is in a review that does not count, such as a comment: the row names
      that review, and nothing is taken from it. It comes before the message of a merge commit (LRV-9).
    A row that waits for a role says the same in `hint`, where the holder of that role wrote such a review.
    """
    from agentic_kit.__main__ import _evidence_files, cmd_record, lines_elsewhere, stated_reviews
    adapter = adapters.enforcement(ctx)
    reviews = [r for r in adapter.reviews(change) if r.account_type == "User"]
    try:
        authors = adapter.authors(change)
    except KitError:
        authors = set()  # who wrote the change is not known here; CK-APPROVER asks again and judges the record
    exception_allowed = (ctx.kit().get("gates") or {}).get("single_approver_exception", "forbidden") == "allowed"
    in_message = message_lines(ctx, merged) if merged else []
    rows = []
    for spec in ctx.specs():
        records = approved_records(ctx, spec)
        for gate in required_gates(ctx, spec):
            files = _evidence_files(ctx, spec, gate, None)
            if not files:
                continue
            digest = evidence_hash(ctx.src, spec, gate, files)
            if gate in records and (records[gate][1].get("evidence") or {}).get("hash") == digest and not record_faults(ctx, *records[gate]):
                continue  # recorded already, and sound: a record that CK-GATE-RECORD rejects is recorded again (HQR-4)
            found = stated_reviews(ctx, spec, gate, change, digest, any_role=False, reviews=reviews)
            if not found["stated"]:
                there = next((decision for g, decision, d in in_message if g == gate and d == digest), None)
                if found["elsewhere"]:  # a person's review carries the line where it does not count: name it (LRV-9)
                    rows.append({"spec": spec, "gate": gate, "decision": found["elsewhere"][-1][1], "missing": [], "written": False,
                                 "approvals": [], "note": lines_elsewhere(change, found["elsewhere"])})
                elif there:  # the line is there, and in the wrong place: say so, and take nothing from it (LRV-3)
                    rows.append(line_in_message(spec, gate, there, change, merged))
                continue
            decision, approvals, missing = found["decision"], found["approvals"], found["missing"]
            row = {"spec": spec, "gate": gate, "decision": decision, "missing": missing, "written": False,
                   "approvals": [f"{who}:{role}:{change}#{r.ref_suffix}" for who, role, r in approvals]}
            wrote = sorted({who for who, _, _ in approvals if who.lower() in authors})
            by_hand = f"`record --spec {spec} --gate {gate} --change {change}`"
            on = sorted({r.commit for _, _, r in approvals})  # with no commit given, the one the reviews are on (BWR-5)
            if missing:
                if found["elsewhere"]:
                    row["hint"] = lines_elsewhere(change, found["elsewhere"])
            elif not commit and (len(on) != 1 or not on[0]):
                row["note"] = f"the reviews that carry the line are not on one commit ({', '.join(c[:12] or 'none' for c in on)}), and a record names one"
            elif merged and in_history(ctx, commit or on[0], merged) is False:
                row["note"] = (f"{change} was merged as {merged[:12]} without a merge commit, so the commit its reviews are on, "
                               f"{(commit or on[0])[:12]}, is not in the history of the default branch, and a record naming it would fail "
                               "CK-GATE-RECORD on the default branch. Merge with a merge commit, or record by hand where that commit can be read")
            elif decision == "approve-with-conditions":
                row["note"] = f"the review approves with conditions, which are the reviewer's to state: a person records it, with {by_hand} and one --condition for each"
            elif wrote and not exception_allowed:
                row["note"] = f"{', '.join(wrote)} wrote this change as well, and this project forbids the single-approver exception"
            else:
                row["exception"] = bool(wrote)
                if write:
                    args = argparse.Namespace(root=str(ctx.src.root), base_ref=ctx.trusted.ref, json=False, spec=spec, gate=gate, decision=decision,
                                              commit=commit or on[0], approval=row["approvals"], condition=None, exception=bool(wrote), file=None)
                    row["written"] = cmd_record(args) == 0
            rows.append(row)
    return rows
