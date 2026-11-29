# agentic-connect

Connections for agentic-spec-kit (slice 0.6). Needs `agentic` and `agentic-product`.

| Direction | What | Where |
|---|---|---|
| In | Requirements become intake records. For an item of Jira, Azure DevOps or GitHub the record also gets a count and a hash of the item's comments, and none of their text | Azure DevOps, Jira, ClickUp, GitHub Issues and Projects, documents (Markdown, text, HTML, CSV, JSON) |
| Run | Checks, events and review mirroring, with no prompt | GitHub Actions, Azure Pipelines, GitLab CI; any system that can run one command |
| Out | People are told | Slack, Teams, email, a note on the originating work item |

## Three rules the extension enforces

1. **A notification is not an approval.** Gates are passed by pull-request reviews. Nothing sent or received here changes a gate.
2. **A notification carries identifiers, a status and a link.** Templates may use `{spec}`, `{gate}`, `{roles}`, `{count}`, `{ids}`, `{status}`, `{decision}` and nothing else (CK-NOTIFY-CONTENT). Requirement text does not leave the repository this way.
3. **Secrets are named, never stored, and never visible to an agent.** `connect.yml` holds variable names. CK-CONNECT-CONFIG and CK-PIPELINE-SECRETS fail a stored secret, a pipeline that exposes secrets to pull-request code, and an agent step that can read a tracker or notification credential.

`connect.yml` is read from the base branch when the pipeline runs, so a change cannot redirect a token to a new address.

## Commands

```
agentic.py connect init --write          # write connect.yml with every option commented out
agentic.py connect check                 # CK-CONNECT-CONFIG, CK-NOTIFY-CONTENT, CK-PIPELINE-SECRETS
agentic.py connect fetch [--source id]   # pipeline: fetch requirements into .specify/agentic/intake/, with a digest of each item's comments
agentic.py connect run --base-ref <ref>  # pipeline: every check, a summary, the check result as exit code
agentic.py connect notify --base-ref <ref> --ledger <file>   # pipeline: tell people what changed
agentic.py connect mirror --change pull/<n> --commit <sha> [--write]   # pipeline: reviews to decision records
agentic.py connect mirror --merged <sha> [--write]     # after the merge: the pull request that was merged as this commit
agentic.py connect mirror --reviewed <sha> [--write]   # after a review that came after the merge: the commit the review is on
agentic.py connect events                # what would be announced now
```

## Not verified

The adapters for Jira, Azure DevOps and ClickUp and the notification channels have not been run against the live service. Each is tested against recorded responses that follow the vendor's published API. `docs/adapters/trackers.md` lists every endpoint and when it was read. The files for Azure Pipelines and GitLab CI have not been run by their CI systems.

The GitHub adapter and the file for GitHub Actions ran for the first time on 2026-11-27, on the reference repository: `connect fetch` read one issue, one Project and the issue's comments, the intake job opened a pull request with the record, and the notify job wrote its summary. The job `mirror`, which pushes records onto the pull request, has not run, and no note has been posted on a live issue. The job `mirror-after-merge` ran on 2026-11-29 (see "Seen on GitHub, 2026-11-29"). `docs/adapters/trackers.md` says which token reads what on GitHub.

Gate approvals are read from GitHub pull-request reviews only. The kit runs in Azure Pipelines and GitLab CI, but approvals made in Azure Repos or GitLab merge requests are not read yet.

## Seen on GitHub, 2026-11-27

What GitHub did with the workflow on the reference repository, which the kit cannot change:

- **No run for a pull request that the bot opened.** GitHub starts no `workflow_run` after a run of `agentic-checks` whose actor is the workflow's own bot, whether a person approved that run or not. Two of two such runs started none; each of the eleven runs that the owner caused started one within five seconds. So notify and mirror do not see a pull request that `agentic-open-pull-request` opened. GitHub's page on triggering a workflow says that events the workflow's own token causes start no new run, and names the exceptions; `workflow_run` is not among them.
- **The cache write is refused after a run on a pull request.** In the notify job GitHub answered "token has no writable scopes" when the job tried to keep its ledger after a run on a pull request, and kept it after a run on a push. So the ledger of what was sent is kept from runs on a push.
- **Approve the held run before the pull request is merged.** GitHub holds the checks of a pull request that a bot opened until a person clicks "Approve workflows to run". Merged first, the held run ends as "failure", with no jobs.
- **The pipeline's own token is not told who may bypass a ruleset**, so `CK-ENFORCE-SETUP` notes that it cannot check whether administrators are exempt.
- **The mirror job and a repository that dismisses stale approvals.** The job `mirror` pushes its records onto the pull request's branch. Where the default branch dismisses an approval when a commit is pushed, that push dismisses the review the records cite. Since 2026-11-28 the kit takes either of two ways there (`docs/design/both-ways-to-record.md`): with `AGENTIC_MIRROR` set to `true`, each reviewer approves again with the same line, and the checks accept that approval in place of the dismissed one; with `after-merge`, the job `mirror-after-merge` mirrors the reviews after the merge and opens a pull request with the records, on a branch of its own. That job records only for a pull request merged with a merge commit; after a squash or a rebase the reviewed commit is not in the default branch's history, and it records nothing and says why. `docs/design/first-gate-on-github.md` has what was seen.

## Seen on GitHub, 2026-11-29

The way after the merge ran for the first time, on the reference repository, with `AGENTIC_MIRROR` set to `after-merge` and the kit at `8e4e441`. `docs/design/late-review.md` has what was seen and what changed.

- **The job `mirror-after-merge` ran, as it was that day.** Pull request 90 had been merged with its two gate lines in the message of the merge commit and with no review. The job found the pull request and recorded nothing, which was right: a line counts only in a review. The owner then approved the merged pull request with the lines. Run again by hand, the job recorded both gates on `agentic/records-c8fbd8e1e073` and opened pull request 91, on which `CK-APPROVER`, `CK-GATE-MIRROR` and `CK-AUDIT-CHAIN` passed. After the merge of pull request 91 it found nothing to record and pushed no branch.
- **GitHub takes an approval on a merged pull request.** Its form offered one, and the review started `agentic-checks` and then this workflow. GitHub's REST reference does not speak of reviews on a merged pull request.
- **A pull request merged before its review: approve it with the lines after the merge.** Since `docs/design/late-review.md` the job starts again after that review, from the head of the default branch, and opens a pull request with the records. Run it again by hand in two cases. The pull request came from a fork: the job does not start after a review on one, so re-run the job `mirror-after-merge` in the run of this workflow that followed the merge, as was done by hand on 2026-11-29; that job reads the project as it was at the merge, so it is for a gate that is still open. Or the job said that a pull request of records is still open: merge or close that one, then re-run the same job. This part of the job has not run on GitHub: its script has run with bash, a stand-in for `gh` and a local repository.
- **A line in the message of the merge commit is not a review.** `connect mirror` says where it found one, in the job's log and on the run's page, and takes nothing from it.
- **A second approval stood for a dismissed one**, on pull request 93 of the reference repository. The records were pushed onto the pull request, GitHub dismissed the owner's approval, he approved again with the same lines, and `CK-APPROVER` and `CK-GATE-MIRROR` passed with a note that the later review stands for the dismissed one. After the merge the job `mirror-after-merge` found nothing to record. `docs/limits.md` has it, under "Found by the first run of the way on the pull request".
- **GitHub lets nobody approve a pull request they opened.** The owner opened pull request 92 himself, and his gate lines could only go into a comment, which records nothing. Since `docs/design/late-review.md`, LRV-7 to LRV-9, `record --change` and `connect mirror` name such a review and say what to do. The kit's workflow `agentic-open-pull-request` opened the same branch again, as number 93, and there he could approve.
- **GitHub held only the run that the workflow's own account started.** The first checks of pull request 93 waited for "Approve workflows to run". The checks after the owner's review, and after his push onto the pull request, started by themselves.
- **Which pull requests GitHub lists for a run.** For a run that a review on an open pull request started, it lists that pull request; for one that a review on a merged pull request started, it lists none. Asked again later, it lists the pull requests that are open then: after pull request 92 was closed and 93 opened for the same branch, the runs of 92 listed 93. The job `mirror-after-merge` uses the list only to stay out where a pull request is still open.
