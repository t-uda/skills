# Review status probe

`scripts/review-status.py` reads the state of an asynchronous review (§7) from GitHub, so that nobody has to interpret progress comments. It only reads.

```sh
scripts/review-status.py <OWNER>/<REPO> <PR> <codex|copilot> [--since <dispatch-time>]
```

| Output | Exit | Meaning and next step |
|---|---|---|
| `evidence <url> <sha>` | 0 | Terminal evidence for the current head. Continue with §8. |
| `pending` | 10 | Trigger request not served yet, or review in progress. Keep waiting. |
| `undispatched` | 14 | No dispatch for the head, or its trigger request is not being served; stderr says which. Request the review, mark the PR ready or add the label and file the request again, or escalate an unserved request (§7). Pass `--since` if the review was dispatched in another way. |
| `stale <sha>` | 11 | Evidence only for another commit. Unless it still covers the final change (§8), request review of the current head. |
| `stalled` | 12 | The route reported an error, a `failed` run stayed unchanged past its grace period, or no terminal evidence came within the deadline. stderr says which. Follow the stall rule in §7; the probe does not count stalls. |
| `refused <url>` | 13 | The route does not serve the account that triggered it. Use *Trigger identity* in §7. |
| `unavailable <url>` | 15 | The usage limit of the route is reached, or it cannot review this PR. Do not request again for this head; use evidence or another route that the policy permits (§7). |

Errors exit 1 and usage errors 2. The reason for each result is on stderr. To wait until the state changes:

```sh
while out=$(scripts/review-status.py <OWNER>/<REPO> <PR> codex); rc=$?; [ $rc -eq 10 ]; do sleep 60; done
echo "$out"; (exit $rc)
```

The loop prints only the final state on stdout. An error ends it with status 1; run it again if the error was transient.

## Dispatch time

For Codex, the dispatch is the newest `@codex … review` comment. If the newest `Review requested: codex @ <sha>` names the current head, only a trigger after it counts. If it names another commit, the first trigger after it does not count. The answers for a usage limit or an error name no commit, so after a push file the new request, or post the trigger, before running the probe. Without a request for the current head, a later edit of the summary for that head counts as its dispatch, which covers automatic reviews; until the summary appears, usually 10–20 s and once 82 s after the PR is opened or marked ready, the probe reports `undispatched`. Pass `--since` when the review was dispatched in another way. The time needs a zone, for example `2026-01-31T09:00:00Z`.

For Copilot, the dispatch is the newest `review_requested` event for Copilot, whoever caused it. The rules for a request that names the current head or another commit are the same. While Copilot is still a requested reviewer from an earlier dispatch, the probe waits for that review, and the deadline runs from that dispatch.

## Deadlines

| Setting | Default | Flag | Environment |
|---|---|---|---|
| Stall deadline after dispatch | Codex 10 min, Copilot 20 min | `--stall-after` | `REVIEW_STALL_MINUTES` |
| Time a `failed` run must stay unchanged to count as stalled | 5 min | `--failed-grace` | `REVIEW_FAILED_GRACE_MINUTES` |
| Wait for the trigger actor after a request | 10 min | `--request-wait` | `REVIEW_REQUEST_WAIT_MINUTES` |

These defaults rest on PRs in five repositories, measured on 2026-12-22 for the period from 2026-12-05. Measure again when the relay or Codex changes.

| Interval | Sample | Median | 99th percentile | Longest |
|---|---|---|---|---|
| Codex trigger to result | 317 | 1.5 min | 3.5 min | 7.4 min |
| Trigger request on a ready, labelled PR to trigger, relay polling every 3 min, first hour of operation excluded | 277 | 1.5 min | 3.1 min | 3.2 min |

In the same period the Codex usage limit was reached on 7 PRs and Codex reported an error on 1. No review stalled in silence and only one trigger request was repeated for the same head, so the rules for these cases are untested.

For Copilot, 38 answers on 35 PRs in two repositories from 2026-04 to 2026-12 came a median of 2.5 min and at most 6.9 min after the `review_requested` event. None of these requests was filed for a trigger actor, repeated for the same head, or stalled, so those cases are untested.

## Codex signals

The format of these comments is not documented and can change. An unknown format yields no evidence, so the probe reports `pending` and then `stalled`.

| Signal | Shape | Terminal |
|---|---|---|
| Summary comment | Starts with `<!-- codex-pull-request-review-summary -->`; one per PR, edited in place. Its `codex-review-state:v1` JSON holds `commit_sha`, `status` (`running`, `failed`, `completed`) and `has_any_findings`, which is also `true` on failed runs. | No. `failed` turned into `running` and `completed` in a November 2026 sample (#203), hence the grace period. `completed` returns to `running` on a new trigger. |
| Formal review | Findings; by `chatgpt-codex-connector[bot]`, with `commit_id` | Yes, for that commit; it wins over a receipt for the same commit |
| Receipt comment | No findings after a manual trigger; `**Reviewed commit:** <sha>`, abbreviated | Yes, for that commit |
| 👍 on the PR | No findings; names no commit. The only result of an automatic review without findings | Only with a summary that was `completed` without findings before it, for the summary's commit |
| 👀 | Review running | No |
| "To use Codex here, create a Codex account…" | Answer to an account that is not linked | Refusal, unless a review started after the dispatch. Any `@codex` mention by such an account draws it |
| "You have reached your Codex usage limits for code reviews" | Answer to a trigger; the summary may show `failed` or be missing | Unavailable |
| "Codex Review: Something went wrong. Try again later…" | The run ended without a result | Stalled |

## Copilot signals

Copilot answers only with a formal review by `copilot-pull-request-reviewer[bot]`. REST shows it as `Copilot` in `review_requested` events; the probe accepts both logins there and in the requested reviewers.

| Review body | State |
|---|---|
| Any other text, not empty | Terminal evidence for its `commit_id` |
| "Copilot was unable to review this pull request because the user who requested the review has insufficient remaining quota…" (seen once) | Unavailable |
| Another first line saying that Copilot was unable or not able to review this pull request or any files | Stalled if it mentions an error, otherwise unavailable (neither seen in the sample) |
