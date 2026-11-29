# Plan: the repository holds source, and its licence statements agree (020, finding M4)

- **Phase and date:** Phase 12, step 5 of the live test, 2026-11-29 (UTC). Draft, waiting at gate G3
- **Upstream and reference:** spec-kit `v1.4.3`; healthcare repository at commit `e11497d`
- **Requirement IDs exercised:** QLT-3, QLT-6, QLT-9, CHG-16, CHG-18, CHG-19
- **Assumptions:** P1 to P7 under "Decisions this plan makes". P1 and P2 are the owner's, of 2026-11-26 and 2026-11-29; P3 to P7 are mine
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
3. **The generated type files.** Stop tracking the 134 files under `frontend/apps/shell/@mf-types`, and add the ignore rule `@mf-types/`, in one commit (FR-001, AC-001; P5). Show that the build needs none of them (FR-005, AC-005): question 1 below says why that cannot be shown as the spec words it.

The second comes after the first because the check fails on `main` as it is: the report is the one file it would name. It comes before the third so that it guards it: the ignore rule alone, with the files still tracked, makes the check fail, which is the check doing its work.

## Decisions this plan makes

- **P1, the owner's (2026-11-26, D-001 in this spec's decision log):** FR-002 goes first, on its own. FR-001 and FR-005 stay in this spec for a later change.
- **P2, the owner's (2026-11-29):** the check of FR-004 gets a workflow of its own. Every workflow of the repository's own is switched off, `PR Validation` among them, and a job that does not run fails nothing.
- **P3:** three changes and not two. D-001 did not speak of FR-004. The plan gives the check a change of its own, so that the first change is the one file the owner asked for and nothing else.
- **P4:** history is not rewritten, as the spec's A2 says. The report stays in the history of the repository. What it holds is listed above, and nothing in it calls for taking it out of history.
- **P5:** the ignore rule for `@mf-types/` and the end of tracking go in one commit. Apart, either order leaves a commit on which the check fails or the files can come back.
- **P6:** the check is one job of shell steps with git and nothing to install, so that it runs in seconds (NFR-001). `git ls-files -ci --exclude-standard` took half a second on this repository.
- **P7:** this spec's `touches` stays as it is, and question 2 below asks. The workflow is the pipeline's: `.github/workflows` is the node `ci-pipeline` on the system map, which the spec does not list. The kit counts no workflow file against a spec, so no check fails without it.

## Requirements, criteria, and what proves each

| Requirement | Criterion | Proven by | Change |
|---|---|---|---|
| FR-002 | AC-002 | A listing of the tracked files: none is under `frontend/playwright-report/` | 1 |
| FR-004 | AC-004 | Two runs of the check: on a branch that adds an ignored file with `git add --force`, it fails and names the file; without that file, it passes | 2 |
| FR-003 | AC-003 | Two runs of the check: on the README and `LICENSE` as they are, it passes; on a branch whose README names another licence, it fails | 2 |
| NFR-001 | | The duration of the check's job, read from its run | 2 |
| FR-001 | AC-001 | A listing of the tracked files: no path holds a folder `@mf-types` | 3 |
| FR-005 | AC-005 | Open: question 1 below | 3 |

## Risks the plan carries

- **AC-005 cannot be shown as the spec words it.** "The frontend build succeeds" is false on `main` today, with the generated files or without, because `voice-mfe` does not compile. The third change waits for an answer to question 1. The first two do not depend on it.
- **The check would be the first workflow of the repository's own to run since 2026-05-10.** FR-004 holds only while it runs. If Actions are switched off again after the live test, the check stops with them. The plan does not make it a required status check: that is a setting of the branch, and question 3 asks.
- **`CK-INFRA-CHANGE` fails on this plan, and says why.** `infra-change.yml` says that no policy check has run, because the workflow is written by the second change and is linted then; and it names no budget, because that figure is the owner's (question 4). Both findings stay until then.
- **A file that is ignored and tracked on purpose** would fail the check, such as a placeholder kept in an ignored folder. There is none today. Where one is wanted, the ignore rule gets an exception for it, which is what git offers.
- **A working copy keeps what it has.** After the first and the third change, a developer's checkout still holds the report and the folder, now untracked and ignored. Nothing reads either.
- **The check reads the ignore rules as git does on the runner**: the repository's ignore files. A rule in a person's own global ignore file is not the pipeline's.

## Found while planning, and not part of this change

1. **`voice-mfe` does not compile on `main`** (above). `PR Validation` builds every frontend project, so it would fail on any pull request if it were switched on. No spec covers it.
2. **All 35 workflows of the repository's own are disabled by hand.** So nothing builds or tests a pull request: the kit's checks are all that runs on one. Spec 014 is about what the workflows do when they run, not about whether they run.
3. **The 134 files and the report came in with one commit about something else** (`311583f`). That looks like everything in a working copy being added at once, after a development session. The check of the second change is what stops the next one.
4. **What writes `frontend/apps/shell/@mf-types` was not seen.** No build here wrote it. I believe the federation plugin's type step fetches the remotes' types into it while the remotes are being served, as in `pnpm dev`: the lockfile has `@module-federation/vite` 1.14.1, which brings in `@module-federation/dts-plugin` 2.3.1. That is read from the package, not observed.

## For the reviewer at G3

1. **How is AC-005 shown?** It says the frontend build succeeds on a clean checkout with no generated type files. Three ways out, and the plan needs one before the third change:
   - the same projects build before and after the removal, as they did here, and `voice-mfe` is reported as a finding outside this spec. The spec's AC-005 then needs those words, which is an amendment;
   - `voice-mfe` is mended first, by a spec of its own, and the third change waits for it;
   - this spec mends `voice-mfe`. It then changes existing code, and the spec has to say so and pin that code down first.
2. **Does `ci-pipeline` go under this spec's `touches`?** The second change adds a workflow. Listing the node adds `devops-sre` to the roles that approve G3 and G5 and triggers the change pack for a shared component. I tried it with the kit's `impact` command on 2026-11-29 and did not keep the result. Spec 001's plan names the same gap for its own workflow change, and leaves it open.
3. **Should the check be a required status check on `main`?** Without that, a pull request on which it fails can still be merged, and the push to `main` then fails too. With it, nothing merges while Actions are off.
4. **What monthly budget is the repository's configuration held against?** `infra-change.yml` needs the owner's figure, and the system map states none for `repo-config`. The check costs nothing while the repository is public: GitHub does not charge for its standard runners in a public repository.
