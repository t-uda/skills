# Review status probe

`scripts/review-status.py` reads the state of an asynchronous review (§7) from GitHub, so that nobody has to interpret progress comments. It only reads.

```sh
scripts/review-status.py <OWNER>/<REPO> <PR> <codex|copilot> [--since <dispatch-time>]
```

| Output | Exit | Meaning and next step |
|---|---|---|
| `evidence <url> <sha>` | 0 | Terminal evidence for the current head. Continue with §8. |
| `pending` | 10 | Trigger request not served, or review in progress. Keep waiting. |
| `undispatched` | 14 | No dispatch found for the head. Request the review, or pass `--since` if it was dispatched. |
| `stale <sha>` | 11 | Evidence only for another commit. Unless it still covers the final change (§8), request review of the current head. |
| `stalled` | 12 | No terminal evidence within the deadline, or a `failed` run unchanged past its grace period. Follow the stall rule in §7; the probe does not count stalls. |
| `refused <url>` | 13 | The route does not serve the account that triggered it. Use *Trigger identity* in §7. |

Errors exit 1 and usage errors 2. The reason for each result is on stderr. To wait until the state changes:

```sh
while out=$(scripts/review-status.py <OWNER>/<REPO> <PR> codex); rc=$?; [ $rc -eq 10 ]; do sleep 60; done
echo "$out"; (exit $rc)
```

The loop prints only the final state on stdout. An error ends it with status 1; run it again if the error was transient. A trigger request that is never served stays `pending`, so bound the loop by the project's stated wait for its trigger actor.

## Dispatch time

For Codex, the dispatch is the newest `@codex … review` comment. If the newest `Review requested: codex @ <sha>` names the current head, only a trigger after it counts. Without a request for the current head, a later edit of the summary for that head counts as its dispatch, which covers automatic reviews. Pass `--since` when the review was dispatched in another way, and always for Copilot. The time needs a zone, for example `2026-01-31T09:00:00Z`.

## Deadlines

| Setting | Default | Flag | Environment |
|---|---|---|---|
| Stall deadline after dispatch | 20 min | `--stall-after` | `REVIEW_STALL_MINUTES` |
| Time a `failed` run must stay unchanged to count as stalled | 5 min | `--failed-grace` | `REVIEW_FAILED_GRACE_MINUTES` |

## Codex signals

The format of these comments is not documented and can change. An unknown format yields no evidence, so the probe reports `pending` and then `stalled`.

| Signal | Shape | Terminal |
|---|---|---|
| Summary comment | Starts with `<!-- codex-pull-request-review-summary -->`; one per PR, edited in place. Its `codex-review-state:v1` JSON holds `commit_sha`, `status` (`running`, `failed`, `completed`) and `has_any_findings`. | No. `failed` can turn into `running` and `completed`, and `completed` returns to `running` on a new trigger. |
| Receipt comment | `**Reviewed commit:** <sha>`, abbreviated | Yes, for that commit |
| Formal review | By `chatgpt-codex-connector[bot]`, with `commit_id` | Yes, for that commit |
| 👍 on the PR | No findings; names no commit | Only with a summary that was `completed` without findings before it, for the summary's commit |
| 👀 | Review running | No |
| "To use Codex here, create a Codex account…" | Answer to an account that is not linked | Refusal, unless a review started after the dispatch |

Copilot has one signal: a formal review by `copilot-pull-request-reviewer[bot]`, terminal for its `commit_id`. A review saying that Copilot was unable to review the pull request does not count.
