# Plan: the repository holds source, and its licence statements agree (020, finding M4)

- **Phase and date:** Phase 12, step 5 of the live test, 2026-11-29 (UTC). The owner's answers to its four questions added on 2026-12-01; waiting at gate G3 again
- **Upstream and reference:** spec-kit `v1.4.3`; healthcare repository at commit `e11497d`
- **Requirement IDs exercised:** QLT-3, QLT-6, QLT-9, CHG-16, CHG-18, CHG-19
- **Assumptions:** P1 to P10 under "Decisions this plan makes". P1 and P2 are the owner's, of 2026-11-26 and 2026-11-29; P7 to P10 are his answers of 2026-12-01 to the questions this plan asked at G3; P3 to P6 are mine
- **Unverified:** nothing in the repository was changed. On 2026-11-29 I built a copy of `frontend/` as it is tracked at `e11497d`, with and without the generated type files; "What a build showed" has the result and what was not run. The check this plan adds does not exist yet. The last run of a workflow of the repository's own was on 2026-05-10

## What the repository holds today

Read at `e11497d` on 2026-11-29.

- **One tracked file matches an ignore rule:** `frontend/playwright-report/index.html`, 528,244 bytes, tracked since `311583f` (2026-04-29). `.gitignore` lines 40 to 42 ignore `frontend/test-results/` and `frontend/playwright-report/`. `git ls-files -ci --exclude-standard` prints that one path and nothing else.
- **What that report holds:** one run of `cloud-smoke.spec.ts` on 2026-04-26, 45 tests, all skipped, in 236 ms. Its embedded data is 30,537 bytes. I searched it: no token, no host name, no e-mail address, no attachment. The word "patient" is there four times, in the titles of two tests.
- **134 tracked files are under `frontend/apps/shell/@mf-types`:** 87 `.d.ts` and 47 `.d.ts.map`, 25,972 bytes in all, for seven remotes (encounters 30, engagement 47, pophealth 18, revenue 9, scheduling 9, triage 12, voice 9). The same commit `311583f` brought them in; its subject is a scheduling endpoint. No ignore rule names the folder.
- **Nothing reads those files.** No tracked file outside the folder names `@mf-types`, this spec aside. The shell's `tsconfig.json` includes `src` only, and the shell declares its remotes' modules by hand in `frontend/apps/shell/src/vite-env.d.ts`.
- **The licence statements agree** since pull request 79 (2026-11-24): `LICENSE` begins "MIT License", and the README's section "License" says "MIT - see LICENSE" (`README.md:121-123`). FR-003 is met. Nothing checks that it stays met.
- **No pipeline of the repository's own runs.** The repository has 38 workflow files. On 2026-11-29 GitHub lists 35 of them as disabled by hand, with their last run on 2026-05-10, and the three that run are the kit's. `PR Validation` is one of the 35, and it is where the frontend is built on a pull request (`.github/workflows/pr-validation.yml`, job `frontend-quality`).

## What a build showed

A copy of `frontend/` at `e11497d`, on Linux, with Node 22.23.5, pnpm 9.15.0, TypeScript 5.9.3 and Vite 6.4.2, after `pnpm install --frozen-lockfile --ignore-scripts`. Each command was run twice: with the 134 files as they are tracked, and with the folder removed.

| Command | With the 134 files | Without them |
|---|---|---|
| `turbo run build type-check --filter=shell...`: the shell and the packages it builds with | 6 of 6 tasks passed | 6 of 6 tasks passed |
| `turbo run build --continue --concurrency=1`: every project, one at a time | 8 of 9 passed | 8 of 9 passed |

- **The ninth is `voice-mfe`, and it fails both ways**, on three lines of its own. `src/components/VoiceSessionController.tsx:1011-1013` read `reasoning`, `recommendedSpecialty` and `confidenceScore` from a `TriageResult` that the same file declares without them (line 407). `1b74f48` last changed the file, on 2026-04-29. The removal of the generated files neither causes nor mends it.
- **No build wrote `frontend/apps/shell/@mf-types`**, and the builds left the 134 files as they were. Each application's build writes `dist/@mf-types`, and `dist/` is ignored (`.gitignore:15`).
- **Not run:** the lint, the unit tests, the end-to-end tests, and a build with the remotes being served.

## The change

Three changes, each a pull request of its own. The order of the first and the third is the owner's (P1).

1. **The report.** Stop tracking `frontend/playwright-report/index.html` (FR-002, AC-002). The file stays on the disk of whoever has it, and the ignore rule that is already there keeps it out from then on. History is not rewritten (P4).
2. **The check.** A workflow of its own, `.github/workflows/repository-hygiene.yml` (FR-004, AC-004; and FR-003's guard, AC-003). It runs on a pull request into `main` and on a push to `main`, reads the repository, writes nothing and uses no secret. It fails, and names each file, where a tracked file matches an ignore rule: where `git ls-files -ci --exclude-standard` prints a path. It fails where the README's section "License" does not name the licence that the first line of `LICENSE` names. Its one action is pinned by commit, and it has no step that may fail unseen, as spec 014 asks of every workflow.
3. **The generated type files.** Stop tracking the 134 files under `frontend/apps/shell/@mf-types`, and add the ignore rule `@mf-types/`, in one commit (FR-001, AC-001; P5). Show that the build needs none of them (FR-005, AC-005): every frontend project is built at the commit before and at the change's own commit, and the same projects build in both (P8).

The second comes after the first because the check fails on `main` as it is: the report is the one file it would name. It comes before the third so that it guards it: the ignore rule alone, with the files still tracked, makes the check fail, which is the check doing its work.

## Decisions this plan makes

- **P1, the owner's (2026-11-26, D-001 in this spec's decision log):** FR-002 goes first, on its own. FR-001 and FR-005 stay in this spec for a later change.
- **P2, the owner's (2026-11-29):** the check of FR-004 gets a workflow of its own. Every workflow of the repository's own is switched off, `PR Validation` among them, and a job that does not run fails nothing.
- **P3:** three changes and not two. D-001 did not speak of FR-004. The plan gives the check a change of its own, so that the first change is the one file the owner asked for and nothing else.
- **P4:** history is not rewritten, as the spec's A2 says. The report stays in the history of the repository. What it holds is listed above, and nothing in it calls for taking it out of history.
- **P5:** the ignore rule for `@mf-types/` and the end of tracking go in one commit. Apart, either order leaves a commit on which the check fails or the files can come back.
- **P6:** the check is one job of shell steps with git and nothing to install, so that it runs in seconds (NFR-001). `git ls-files -ci --exclude-standard` took half a second on this repository.
- **P7, the owner's (2026-12-01):** the spec lists `ci-pipeline` under `touches`. The workflow is the pipeline's: `.github/workflows` is that node on the system map. So `devops-sre` approves G3 and G5 with the roles that did before, and the change pack for a shared component applies. On the map the node has no version and nothing builds with it, so the pack asks nothing more of the second change. I ran both of its checks on 2026-12-01 with a workflow added to this plan's tree, and without: the same lines both ways. `CK-SHARED-SEMVER` fails on `main` already, for the twelve shared components of the map that have no version, `ci-pipeline` among them; `CK-CONSUMER-MATRIX` finds no consumer and passes.
- **P8, the owner's (2026-12-01):** AC-005 is shown by building every frontend project at the commit before the third change and at its own commit: the same projects build in both. `voice-mfe`, which fails both ways, is a finding outside this spec ("Found while planning" below). The spec's AC-005 says so since that day.
- **P9, the owner's (2026-12-01, D-002 in this spec's decision log):** the check is not a required status check on `main`. A pull request on which it fails can still be merged; the push to `main` then fails too.
- **P10, the owner's (2026-12-01):** the repository's configuration is held against a budget of $0 a month. The check costs nothing while the repository is public.

## Requirements, criteria, and what proves each

| Requirement | Criterion | Proven by | Change |
|---|---|---|---|
| FR-002 | AC-002 | A listing of the tracked files: none is under `frontend/playwright-report/` | 1 |
| FR-004 | AC-004 | Two runs of the check: on a branch that adds an ignored file with `git add --force`, it fails and names the file; without that file, it passes | 2 |
| FR-003 | AC-003 | Two runs of the check: on the README and `LICENSE` as they are, it passes; on a branch whose README names another licence, it fails | 2 |
| NFR-001 | | The duration of the check's job, read from its run | 2 |
| FR-001 | AC-001 | A listing of the tracked files: no path holds a folder `@mf-types` | 3 |
| FR-005 | AC-005 | `turbo run build --continue --concurrency=1` at the commit before the third change and at its commit: the same projects build in both (P8) | 3 |

## Risks the plan carries

- **`voice-mfe` still does not compile.** AC-005 asks that the same projects build before and after the removal, as they did here; the frontend build as a whole fails, with the generated files or without, until something outside this spec mends `voice-mfe` (P8).
- **The check would be the first workflow of the repository's own to run since 2026-05-10.** FR-004 holds only while it runs. If Actions are switched off again after the live test, the check stops with them. It is not a required status check (P9), so it stops nothing from being merged, and nothing waits for it while Actions are off.
- **`CK-INFRA-CHANGE` fails on this plan, and says why.** `infra-change.yml` says that no policy check has run, because the workflow is written by the second change and is linted then. That finding stays until then. The budget is the owner's figure, $0 a month (P10).
- **A file that is ignored and tracked on purpose** would fail the check, such as a placeholder kept in an ignored folder. There is none today. Where one is wanted, the ignore rule gets an exception for it, which is what git offers.
- **A working copy keeps what it has.** After the first and the third change, a developer's checkout still holds the report and the folder, now untracked and ignored. Nothing reads either.
- **The check reads the ignore rules as git does on the runner**: the repository's ignore files. A rule in a person's own global ignore file is not the pipeline's.

## Found while planning, and not part of this change

1. **`voice-mfe` does not compile on `main`** (above). `PR Validation` builds every frontend project, so it would fail on any pull request if it were switched on. No spec covers it. Since 2026-12-01 AC-005 leaves it to a finding of its own (P8), and this is where it is reported.
2. **All 35 workflows of the repository's own are disabled by hand.** So nothing builds or tests a pull request: the kit's checks are all that runs on one. Spec 014 is about what the workflows do when they run, not about whether they run.
3. **The 134 files and the report came in with one commit about something else** (`311583f`). That looks like everything in a working copy being added at once, after a development session. The check of the second change is what stops the next one.
4. **What writes `frontend/apps/shell/@mf-types` was not seen.** No build here wrote it. I believe the federation plugin's type step fetches the remotes' types into it while the remotes are being served, as in `pnpm dev`: the lockfile has `@module-federation/vite` 1.14.1, which brings in `@module-federation/dts-plugin` 2.3.1. That is read from the package, not observed.

## For the reviewer at G3

G3 approved this plan on 2026-11-29 with four questions open. On 2026-12-01 the owner answered them, and the plan changed with the answers alone:

1. **How is AC-005 shown?** By the same projects building before and after the removal, with `voice-mfe` a finding outside this spec (P8). That changed the spec's AC-005, so G1 and G2 are open again too.
2. **Does `ci-pipeline` go under this spec's `touches`?** Yes (P7). `devops-sre` now approves G3 and G5, and `impact.md` is written anew from the map.
3. **Should the check be a required status check on `main`?** No (P9). The decision log holds it as D-002, decided by the owner.
4. **What monthly budget is the repository's configuration held against?** $0 (P10), in `infra-change.yml`.
