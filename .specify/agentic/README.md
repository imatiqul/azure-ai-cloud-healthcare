# Spec-driven governance for HealthQ Copilot

- **Phase and date:** Phase 7, 2026-11-22. The numbers below are counted from the files beside this one when it is written
- **Upstream and reference:** github/spec-kit `v1.4.3`; this repository
- **Requirement IDs exercised:** GOV-9, GOV-11, MAP-1 to MAP-5, MAP-8, TRC-1, AGT-1 to AGT-3
- **Assumptions:** owners, tiers and classifications in the system map are proposals until a plan is reviewed
- **Unverified:** nothing here is enforced by this repository's pipeline yet

These files were written with [agentic-spec-kit](https://github.com/imatiqul/agentic-spec-kit). Agents draft, build and verify; a named person approves at every gate.

| Path | What it is |
|---|---|
| `.specify/memory/constitution.md` | The constitution: 25 principles, each checked by a machine or judged by a named role |
| `.specify/agentic/` | Kit settings (Regulated profile, HIPAA pack), who holds which role, what checks each principle, the audit log |
| `.specify/agentic/agents/` | 16 agent specs: what each agent may read, write and run, and what it never does |
| `system-map/map.yml` | What exists and what depends on what: 100 components and 206 dependencies |
| `specs/` | 25 specs, one per finding of the review. 7 have a plan; 5 have a task list |
| `.specify/agentic/work/`, `.specify/agentic/runs/` | What agents did, task by task and step by step, for: `004-audit-identity` |
| `.specify/extensions/` | The kit's own code: 8 extensions, as the kit's installer and Spec Kit copied them, last on 2026-12-07. It is not edited here: a change to the kit is made in agentic-spec-kit and installed again |
| `.specify/agentic/connect.yml` | Where requirements come from: this repository's issues with the label `kit-live-test`, and one GitHub Project |
| `.specify/agentic/intake/` | Requirements as they arrived from there, one record each: 1 since 2026-11-27. A record is a request, not a decision; a Product Owner triages it |
| `.github/workflows/agentic-*.yml` | 3 workflows: the kit's checks on every pull request; the intake of requirements, notifications and the mirroring of reviews into decision records, which the repository variable `AGENTIC_MIRROR` turns on; and one that opens a pull request as the workflow's own account |

## State

Spec 020's G1, G2 and G3 are passed. G1 and G2 were first passed by a pull-request review on 2026-11-27, on pull request #87, with their decision records on `main` since #88. Each time the spec changed after that, they were passed again: twice on 2026-11-29, on #90, whose records came after its merge, in #91, and on #93, together with G3; and on 2026-12-01, on #99, all three, after the spec was amended with the owner's answers to the plan's questions. The records of #93 and of #99 were pushed onto those pull requests themselves. They name the owner's first approval there, which the push of the records dismissed, and the checks take his second, with the same lines, in its place. Spec 026's G1 was passed the same way on 2026-12-01, on #100. Decision D-002 of spec 020 names the owner's second approval on #99, which carries its line. No other gate has been passed by a review. What the owner approved in conversation is written at the top of each document, in his words, and is marked there as not being a decision record.

Since 2026-11-26 the kit's code is in this repository, for its pipeline. The 8 extensions are a copy of agentic-spec-kit at commit `3ff6303`, made on 2026-12-07 by that repository's `scripts/install.sh` with the Regulated profile and the HIPAA pack, and, for the eighth, the MCP server `agentic-mcp`, by Spec Kit's `specify extension add`: no profile installs it. The copies before were of `43f672e`, on 2026-11-26, of `ce58712`, on 2026-11-27, and of `8e4e441` and `eee22a0`, both on 2026-11-29; what changed between them is in that repository's `docs/release-notes.md`. To run the checks from a checkout of this repository, with Python 3.10 or later and PyYAML:

```bash
python .specify/extensions/agentic/scripts/agentic.py check
```

Two things are not here, and each is a later step:

- **Spec Kit itself was never set up in this repository** (`specify init`). So no coding agent has the kit's commands, and the check `CK-UPSTREAM-PIN` cannot run.
- **The kit's preset, its gate step and its three Spec Kit workflows are left out.** The installer writes them as well; nothing here can run them without that setup.

The three `agentic-` workflows first ran on 2026-11-27. GitHub Actions had been off for this repository since May 2026; it was switched on again on 2026-11-26, with each of the 35 older workflows disabled on its own, so that only those three can run. On 2026-12-01, after the seventh stage of the kit's live test, Actions were switched off again for the whole repository, and with them the setting that lets a workflow open a pull request: no workflow has run here since, and none does until a person switches them on. `agentic-checks` ends red on `main` and on every pull request it runs on, because checks fail on this repository's own files: 21 of 106 when it first ran, with 2 more that could not run. No rule of this repository requires it, so it holds nothing.

Until agents have a GitHub identity of their own, an approval under the maintainer's account cannot be told from one made by an agent. GitHub does not let the author of a pull request approve it. The workflow `agentic-open-pull-request` opens a pull request as the workflow's own account, so that the maintainer may review a change he pushed; each such approval is recorded as a single-approver exception.
