---
name: github-actions-quota
description: Measure and protect the included GitHub Actions allowance that private repositories consume. Use before adding or changing a workflow in a private repository, before work that will trigger many CI runs there (long PR series, autonomous loops), when CI jobs do not start because of billing or a spending limit, and when asked about Actions minutes, quota, billing, gross/net amounts or "the meter". Not for public repositories on standard runners, which are free.
---

# GitHub Actions quota

## Facts

- Standard GitHub-hosted runners are free in public repositories and do not draw on the allowance. **Private (and internal) repositories do.** Never count those free public minutes as quota pressure.
- Two less common uses also draw on it: larger runners, even in public repositories, and Copilot sandbox compute and memory.
- The allowance belongs to the **repository owner** (an organisation or a personal account), not to the person who triggers a run. All members of an organisation share one fixed amount; it does not grow with seats. Each owner has a separate allowance.
- It is a monthly dollar amount: $18 on Pro and Team, $12 on Free, personal or organisation. At $0.006 a minute on a standard Linux runner, that is about 3,000 or 2,000 minutes.
- When it runs out and extra spending is blocked, jobs do not start: "recent account payments have failed or your spending limit needs to be increased".
- In billing data `gross - discount = net`. The discount covers both free public usage and the private allowance. So **net stays 0 even when the allowance is used up, and total gross overstates it.** Neither is the meter.
- **The meter is the gross amount of the usage that draws on the allowance**: normally, private repositories only.

Source: <https://docs.github.com/en/billing/concepts/product-billing/github-actions>. Check it if a price or allowance matters; they change.

## Read the meter

```sh
python3 scripts/meter.py <org> [--month YYYY-MM] [--allowance USD]
```

Run it from this skill's directory. It is read-only and needs `gh` logged in as an organisation owner or billing manager. It classifies repositories by their *current* visibility and counts unknown (deleted) ones as private. Recent runs may not be billed yet.

In the web UI: organisation Settings → Billing & Licensing → Usage, grouped by repository; add up the private ones, plus any larger-runner or sandbox usage.

To find what uses the minutes in one repository, group job run times by job name, event (`pull_request` / `push`) and conclusion. Measure before choosing what to cut: the job that looks odd is often not the expensive one.

## Keep private-repository CI light

1. Do not rebuild on `push` to the default branch what the PR already tested. If the merged tree equals the PR head and its check succeeded, skip the build; otherwise build. To decide, find the PR from the pushed commit (`repos/{repo}/commits/{sha}/pulls`), compare `git rev-parse {head}^{tree}` with `HEAD^{tree}`, and read the PR head's check run; the job needs `contents`, `pull-requests` and `checks` read permission. Any failed lookup must fall through to the full build.
2. Run expensive steps only when relevant files changed.
3. Build documents (LaTeX, PDF) by `workflow_dispatch` only, in a separate workflow file.
4. Set `concurrency` with `cancel-in-progress: true`, and a `timeout-minutes`.
5. Run the full gate locally before pushing, and push finished work rather than each small fix.

Do not weaken a correctness check on PRs to save minutes without the owner's decision; removing duplicates comes first.

## Report

State the private usage in dollars and minutes, the remainder, and roughly how many full builds that allows. Give public usage separately, or leave it out.
