# Review status probe

`scripts/review-status.py` reads the state of an asynchronous review (§7) from GitHub, so that nobody has to interpret progress comments. It only reads, and it establishes only that terminal evidence exists. §8 still requires reading the review and disposing of its findings.

```sh
scripts/review-status.py <OWNER>/<REPO> <PR> <codex|copilot> [--since <dispatch-time>]
```

| Output | Exit | Meaning and next step |
|---|---|---|
| `evidence <url> <sha>` | 0 | Terminal evidence for the current head. Continue with §8. |
| `pending` | 10 | Trigger request not served, or review in progress. Keep waiting. |
| `stale <sha>` | 11 | Evidence only for another commit. Request review of the current head. |
| `stalled` | 12 | No terminal evidence within the deadline. Follow the stall rule in §7. |
| `refused <url>` | 13 | The route does not serve the account that triggered it. Use *Trigger identity* in §7. |

Errors exit 1 and usage errors 2. The reason for each result is on stderr. To wait until the state changes:

```sh
while scripts/review-status.py <OWNER>/<REPO> <PR> codex; [ $? -eq 10 ]; do sleep 60; done
```

A trigger request that is never served also stays `pending`; the project's stated wait for its trigger actor applies.

## Dispatch time

For Codex, the dispatch is the first `@codex … review` comment after the newest `Review requested: codex @ <sha>` for the current head, or the newest such trigger when the PR has no request comments. An automatic review counts from the last edit of its summary. Pass `--since` when the review was dispatched in another way, and always for Copilot: without it, a Copilot stall is not detected.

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

Copilot has one signal: a formal review by `copilot-pull-request-reviewer[bot]`, terminal for its `commit_id`.
