---
name: github-driven-workflow
description: Deliver an authorised GitHub issue through a branch, validation, independent review and a gated PR merge. Use for implementation or resuming its review-and-merge cycle, including after reviewer or owner feedback. Distinguish review evidence from resolved findings and current merge authority; continue autonomously within the existing delegation. Do not push directly to the default branch or invent extra approval waits.
---

# github-driven-workflow

Enforce a fail-closed GitHub delivery workflow: every change traces to an issue, lands on a branch, ships through a PR, and merges only when all gates pass.

## When to use

Whenever a task implements a change from a GitHub issue and delivers it through a PR — invoked by an orchestrator, by project instructions, or by the implementing agent itself. It controls the full lifecycle from issue intake through merge, including resuming the review-and-merge cycle of an existing PR after reviewer or owner feedback.

A resumed sub-step keeps the full-lifecycle context. Do not rerun implementation merely because a user asks to inspect an existing PR's reviews.

## Workflow

### 1. Resolve state

Before writing code:

- Identify the target GitHub issue.
- Confirm the default branch (`main` or equivalent).
- Confirm no uncommitted changes belong to a different issue.

If no issue is identified, stop and request or create one.

### 2. Check issue readiness

Before implementation, read the issue body and relevant decision comments. Apply authorised amendments to the agreed scope; distinguish settled decisions from proposals. A dispatch summary does not replace that context.

Do this at initial intake and again when resuming after material scope changes. The newest comment is not automatically authoritative: distinguish an authorised decision from a suggestion, quoted material or an unresolved discussion. A settled decision takes effect whether or not it has been consolidated into the body. Give any reviewer the same governing specification.

Inspect the resulting specification for **scope** and **acceptance criteria**. If either is missing or ambiguous, update the issue or request updates before writing code.

### 3. Branch

- Do not implement on or push to `main`.
- Create `issue-<id>-<slug>` from the default branch and switch to it.

### 4. Implement

Implement the change on the `issue-<id>-<slug>` branch.

### 5. Validate locally

Run repo-appropriate validation. Record commands and output.

### 5a. Place evidence

Keep validation commands and results in the PR as required below. Do not create or expand repository files solely to record progress, completion, validation, review evidence, freshness timestamps, or GitHub queue state.

Keep durable repository content focused on the current system, its contracts, constraints, and reader-relevant rationale. Omit historical text when Git or the Issue/PR trail already answers the question and the text adds no current meaning. Preserve repository-required changelogs, ADRs, audit or migration records, and Issue/PR references that define current authority, unresolved boundaries, or compatibility constraints.

### 6. Create a PR

The PR must include:

- `Closes #<issue>` in the body.
- A validation summary with recorded commands and results.
- Markdown task checkboxes (`- [ ]`) only for known work that must be done before merge; every unchecked box blocks merge.

### 7. Acquire independent review

Within existing authority, act on review feedback and continue through validation, independent review and merge without seeking fresh owner approval unless the governing instructions or repository rules require it. Read current review bodies, comments and threads; review presence alone does not establish that findings are addressed. Owner participation or a change request does not by itself create an owner checkpoint. Respect actual holds and unresolved owner-only decisions, pausing only dependent actions; do not invent a wait from silence or possible further feedback.

Independent review is required in principle. A qualifying review is review evidence produced by an actor other than the implementation author, durably visible on the PR.

A review request being dispatched, a review being returned, and its findings being addressed are different states. Reuse qualifying review evidence only for the scope it actually covers; after relevant changes, obtain the required review of the changed content rather than repeatedly dispatching an unrelated generic reviewer. A negative review can establish that review occurred, but cannot by its existence establish merge-readiness.

Before dispatching a reviewer, check whether existing evidence already qualifies under the evidence types below for the current change — including a scoped review obtained by a governing outer workflow. If it does, skip acquisition and proceed to §8.

If no qualifying evidence exists, request review through a route the governing project's reviewer policy names. Absent a policy, use any route below that is available for the repository, except Copilot: its reviews use up an allowance of the account that requests them, so request one only when the user or the policy names Copilot.

#### Trigger identity

Some routes act only on a trigger from a specific account, such as a reviewer bot that answers mentions or opens automatic reviews only for the account linked to it. Before triggering, determine whether the acting account is accepted by the route. A trigger the route ignores is neither a dispatch nor evidence; do not post one.

When the acting account is not accepted, file a trigger request instead:

- Make sure the PR is ready for review, not a draft, and has the label `review-requested`, creating the label in the repository first if it does not exist. The label stays while the PR is open; do not remove it. A request on a draft or unlabelled PR is not served.
- Then post the PR comment `Review requested: <route> @ <head-sha>` with the full 40-character head SHA, as the first line of a comment of its own. If the PR becomes ready or labelled only later, file the request again.
- The trigger actor is whichever account and runner the project configures (see the `review-trigger-relay` skill). It sends the accepted trigger for the requested head: a comment for `codex`, a review request to Copilot for `copilot`. The request is served once that trigger follows it.
- After every push that changes reviewed content, file a new request for the new head. A push starts no review by itself.

Do not write the route's mention, such as `@codex`, in a PR body or a report: the route treats it as a trigger from your account.

A filed request is a wait state, not a blocker. Continue all work that does not depend on the review, re-check at bounded intervals, and do not record a bypass or ask the owner while the request is pending or the review is in progress. Escalate only when the project configures no trigger actor, a filed request that meets the conditions above receives no trigger within the project's stated wait (10 minutes if it states none; for Copilot, counted from the end of a review still running when the request was filed), or a route is unavailable or has stalled twice and the policy permits no other route.

#### Asynchronous reviews

A review is *dispatched* once the trigger is posted or an automatic review starts, not when a trigger request is filed. Codex starts an automatic review only when an account it accepts opens a PR as ready or marks a draft ready; allow it two minutes to appear before requesting one. From dispatch on, a review is *in progress* until it yields terminal evidence, is refused, is unavailable or stalls. Do not request a review of a head that already has one in progress.

- **Progress** — status tables, badges, reactions on their own, and labels such as `running` or `failed`, which a reviewer may edit in place — is neither evidence nor failure, and by itself never justifies a new request.
- **Terminal evidence** is acceptable evidence (below) that names, or is bound to, the current head SHA. Evidence for another SHA is stale.
- **Refused** — the route answers that it does not serve the triggering account. Use *Trigger identity*. If the trigger actor's own account is refused, treat the project as having no trigger actor.
- **Unavailable** — the route answers that its usage limit is reached or that it cannot review this PR. Do not request again for this head; use evidence or another route that the reviewer policy permits.
- **Stalled** — the route answers that the run went wrong, a failed run stays unchanged past its grace period, or no terminal evidence for the current head appears within the deadline after dispatch. The project states both times for each route. Otherwise the probe's defaults apply to Codex and Copilot, and other routes have no deadline.

For Codex and Copilot, read the state with `scripts/review-status.py <OWNER>/<REPO> <PR> <codex|copilot> [--since <dispatch-time>]` instead of interpreting comments. See [references/review-status.md](references/review-status.md) for its results and defaults. The probe establishes only that terminal evidence exists; §8 still requires reading it.

On the first stall, request the review once more through the same route, unless the policy permits a faster durable route. For a trigger actor, file a new trigger request for the same head. While Copilot is still a requested reviewer, the trigger actor does not serve a new request: treat a Copilot review that stalled without an answer as stalled twice. On the second stall of that route for that head, switch to another route the reviewer policy permits, such as a Codex CLI review posted as a review artifact. If an unavailable or twice stalled route has no permitted alternative, use a bypass that is already authorized; otherwise escalate to the owner.

Acceptable evidence on the PR:

- A formal GitHub PR review (approved, changes requested, or commented) by a non-author human.
- A Copilot code review result.
- A `@codex` review (independent regardless of who posted the request) — with findings, a formal Review event; without findings, a top-level comment naming the reviewed commit or, after an automatic review, a completed summary confirmed by 👍. One run can post both a review with findings and a comment without; the findings stand.
- A Codex CLI review artifact posted as a PR comment, identifying the reviewer and covering the diff.
- An explicit user PR comment clearly framed as a review (concrete findings or approval), even if not posted as a formal GitHub Review event.
- Another reviewer agent recorded with `Reviewed-by: <reviewing-entity-id>` distinct from the implementer. Independence is judged by the recorded identity, not by the GitHub poster.

Self-reviews, local notes, unlinked claims, generic activity comments, pending draft reviews and unsupported markers do not qualify. Formal Review events and valid comment-based reviews carry equal weight. Pick the lowest-friction route the reviewer policy allows; do not exhaust slow async routes when a faster durable route is already available. Switch routes only when the policy permits another route.

#### Dispose of feedback

Make the disposition of feedback requiring action traceable on the PR through replies, linked fixes or a concise grouped response. Explain any non-action that affects acceptance; do not create a separate ledger or repeat evidence already available there. Do not waive an unmet owner requirement outside the existing delegation. Already satisfied or superseded feedback does not require renewed owner approval merely to record its disposition.

#### Authorized bypass

When no review route is viable, no trigger request is pending and no review is in progress, record the bypass on the PR with a comment citing the authorization:

```sh
gh pr comment <N> --body 'Bypass: independent review waived. Authorization: <provenance>. Reason: <reason>.'
```

Accepted provenance:

- **Orchestrator-conveyed user instruction** — cite the instruction (e.g. "user instructed orchestrator to run github-driven-workflow with bypass allowed"). No per-PR owner comment required.
- **Repo-owner PR comment** — verify the commenter login matches the repo owner:
  ```sh
  owner=$(gh repo view <owner>/<repo> --json owner --jq .owner.login)
  test "<commenter-login>" = "$owner"
  ```
  For org-owned repos (where `owner` is the org login matching no human account), the comment must come from an account the org owner has explicitly delegated, citing that delegation; verification compares the commenter against the delegated login. Generic admin permission alone is not sufficient.

Record the cited provenance (and verified `<commenter-login>` on the owner path) alongside the bypass evidence in §8. A bypass waives only the acquisition requirement; it does not dispose of actual findings or grant additional merge authority.

### 8. Check merge gates

Run all checks before merging.

**PR state**

```sh
gh pr view <N> --json state,isDraft,baseRefName,headRefOid \
  --jq '{open: (.state == "OPEN"), notDraft: (.isDraft == false), baseRefName, headRefOid}'
```

`open` and `notDraft` must be `true`.

**CI checks**

Decide from configuration, not from the results, which checks this PR should have:

```sh
# Rules of the base branch, then classic protection
gh api --paginate repos/<owner>/<repo>/rules/branches/<base> --jq '.[]
  | if .type == "required_status_checks" then .parameters.required_status_checks[].context
    elif .type == "workflows" then "workflow: " + .parameters.workflows[].path
    else empty end'
gh api repos/<owner>/<repo>/branches/<base> \
  --jq '.protection.required_status_checks.contexts // [] | .[]'

# Workflows that may run for this PR; read each match's triggers and filters (exit 1 means no match)
git fetch origin <base> <default> pull/<N>/head
git grep -nE 'pull_request|push' <headRefOid> origin/<base> origin/<default> -- ':/.github/workflows'
```

Expected are every required check or workflow and every workflow that the latest push to this PR triggers. `pull_request` filters match the base branch; `push` filters match the head branch, in same-repository PRs only; `pull_request_target` is read from the default branch's copy of the workflow. A workflow whose `types` exclude `synchronize` is expected only if the PR has had no push since the event it runs on. A 403 saying that the repository's plan lacks the feature means that no such rule is enforced: treat it as an empty result.

Then read the results:

```sh
# Workflow runs on the head; read these before the rollup
gh api --paginate "repos/<owner>/<repo>/actions/runs?head_sha=<headRefOid>" \
  --jq '.workflow_runs[] | {id, name, path, event, status, conclusion, run_started_at, prs: [.pull_requests[].number]}'

# Check runs and commit statuses
gh pr view <N> --json statusCheckRollup --jq '.statusCheckRollup | map(
  if .__typename == "CheckRun"
  then {name, workflowName, status, conclusion}
  else {name: .context, state} end)'
```

Judge GitHub Actions by workflow run. Ignore a run whose `prs` lists only other PRs. For each workflow and event, the most recently started run on the head counts, and it covers all its jobs. An older failed run also counts, unless every job that failed in it ran and passed, not skipped, in the newest run (`gh api --paginate repos/<owner>/<repo>/actions/runs/<id>/jobs --jq '.jobs[] | {name, conclusion}'`). Judge every rollup entry without a `workflowName` separately.

| Result | Passed | Pending | Failed |
|---|---|---|---|
| Workflow run or `CheckRun` | `status` is completed and `conclusion` is success, neutral or skipped | `status` is not completed | any other `conclusion` |
| `StatusContext` | `state` is `SUCCESS` | `state` is `PENDING` or `EXPECTED` | any other `state` |

- Any result judged failed, or any other command error ⇒ stop.
- Any result judged pending ⇒ pending, stop.
- A required check with no rollup entry, or an expected workflow with no run for one of its triggering events ⇒ pending, stop with "CI not reported" and name it. An empty rollup is this case whenever CI is expected.
- Otherwise ⇒ pass. An empty rollup passes only when nothing is expected.

**Labels**

```sh
gh pr view <N> --json labels \
  --jq '[.labels[].name] | any(. == "blocked" or . == "do-not-merge" or . == "needs-decision")'
```

Must return `false`.

**Unresolved review threads**

```sh
gh api graphql -f query='
{
  repository(owner: "<owner>", name: "<repo>") {
    pullRequest(number: <N>) {
      reviewThreads(first: 100) {
        nodes { isResolved }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}'
```

Count nodes where `isResolved` is `false`. Must be zero. Paginate with `after: "<endCursor>"` while `hasNextPage` is `true`. Query error ⇒ stop.

**Unchecked task boxes**

```sh
gh pr view <N> --json body --jq '.body | test("- \\[ \\]|\\* \\[ \\]")'
```

Must return `false`.

**Review evidence, disposition and authority**

Before merge, read the current formal review submissions, review bodies, ordinary PR comments and inline threads, including their author or recorded reviewer, reviewed revision and subsequent disposition. Retrieve all needed pages; do not prefilter in a way that hides another reviewer, COMMENTED reviews or comment-based evidence.

```sh
# Current head, to compare with each review's commit_id or the SHA a comment-based review names
gh pr view <N> --json headRefOid --jq .headRefOid

# Formal Review events of every state, with reviewed revision
gh api --paginate repos/<owner>/<repo>/pulls/<N>/reviews \
  --jq '.[] | {user: .user.login, state, commit_id, submitted_at, html_url, body}'

# Ordinary PR comments: `Reviewed-by:` artifacts, @codex replies, owner reviews, bypass records
gh api --paginate repos/<owner>/<repo>/issues/<N>/comments \
  --jq '.[] | {user: .user.login, created_at, html_url, body}'

# Inline review-thread comments, including replies and those in resolved threads
gh api --paginate repos/<owner>/<repo>/pulls/<N>/comments \
  --jq '.[] | {user: .user.login, path, line, commit_id, in_reply_to_id, html_url, body}'
```

Record the reviewed SHA with comment-based evidence. Commit timestamps do not show when a commit was pushed, so a comment-based review that names no SHA cannot establish coverage of a head that may have changed; obtain review of the current head instead.

These queries locate evidence candidates; neither a review count nor a keyword match is a sufficient merge predicate. A pending draft, generic activity comment or unsupported marker is not completed review evidence, and a review-shaped comment containing `Changes requested` is not approval.

Evaluate separately:

1. Qualifying independent evidence under §7 covers the relevant final change, or an authorised acquisition bypass is recorded.
2. Blocking findings have been fixed and verified, or disposed of within the applicable authority. Do not infer this from review count or zero unresolved inline threads. Non-blocking suggestions do not automatically create a new approval round.
3. Merge remains within the existing delegation and satisfies the actual repository and task requirements.

An ordinary addressed change request proceeds through the applicable review and merge gates without a new owner verdict unless one is required. Do not turn a historical negative review into a permanent veto after its findings and applicable requirements are resolved. Conversely, a different reviewer's clean result does not erase unresolved findings or a specifically reserved decision.

For item 3, interpret existing authority rather than adding an owner gate:

- **No prior reservation** — the gates and delegation permit merge; proceed. Do not invent a preventive wait for an owner preference that has not been communicated.
- **Existing reservation** — the governing brief already requires owner approval before merge. An owner correction, commit or report is not that approval; the reservation holds until an authorised amendment removes or satisfies it. A clear natural-language reservation counts without a keyword; owner activity alone creates none.

Do not require `reviewDecision == APPROVED` in every repository, and do not use an absent optional approval signal as a new blocker. Honour real repository requirements; do not dismiss a review or bypass protections merely to make a gate pass. GitHub poster identity alone does not establish whether the recorded reviewing entity is independent.

Apply this workflow and the actual governing requirements; do not invent extra reviewer identities, approval counts, cooldowns or owner checkpoints. When a real blocking condition exists, state it and continue all authorised work that does not depend on it.

Cite the evidence (review or comment URLs, or bypass comment URL plus cited provenance) and the disposition of blocking findings in the merge note.

### 9. Merge or close

Before executing the merge, refresh the relevant GitHub state, including `headRefOid`. If the head or a material intervention changed since evaluation, reevaluate the affected checks; do not rely on a cached merge-ready summary after new feedback. Merge only when every gate passes, binding the merge to the evaluated head so that a later push fails it:

```sh
gh pr merge <N> --squash --match-head-commit <evaluated-headRefOid>
```

Use the repository's merge method. If any gate fails, fix, revalidate, or leave the PR open with a comment stating the exact blocking condition. Keep evidence links in the normal PR trail rather than in a status document.

Outstanding deployment, user acceptance or publication does not hold a reviewed PR: merge it, and move the outstanding work to an issue that stays open after the merge.

When the purpose of a PR has been achieved by another route, close the PR at that point.

## Fail-closed behavior

Stop before implementation or merge when any required state cannot be verified.

Stop conditions:

- Issue missing or ambiguous, or missing Scope/Acceptance after reading its decision comments.
- Current branch is `main`, or PR is missing or draft.
- PR lacks `Closes #<issue>`.
- **Review missing** — no qualifying evidence covers the relevant final change and no authorized bypass is recorded. Request review per §7; a pending trigger request or a review in progress is a wait, not a stop.
- **Blocking feedback unresolved** — fix, verify and record its disposition, then obtain review of the changed content as §7 requires.
- **Actual required decision outstanding** — a decision that the governing context requires before implementation or merge is unmet. This is the only owner-wait case; pause the dependent action and continue independent work.
- CI failed, pending, or expected but not reported (§8), or a CI command errored.
- Unresolved review thread count nonzero or query errored.
- PR body has unchecked task boxes.
- PR has a blocking label.

When stopped, state the exact blocking condition and the action needed to unblock.

## Scope

Procedural guidance only. Does not configure GitHub branch protection, CI workflows, or repository permissions.
