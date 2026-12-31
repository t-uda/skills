#!/usr/bin/env python3
"""Classify the state of an asynchronous PR review for github-driven-workflow §7.

Usage: review-status.py <OWNER>/<REPO> <PR> <codex|copilot> [--since TIME]

Prints one line on stdout and the reason on stderr:
  evidence <url> <sha>  terminal evidence for the current head      exit 0
  pending               awaiting a trigger or a result              exit 10
  undispatched          no dispatch, or a request not being served  exit 14
  stale <sha>           evidence only for another commit            exit 11
  stalled               no terminal evidence within the deadline    exit 12
  refused <url>         the route does not serve the account        exit 13
  unavailable <url>     the route cannot review the head            exit 15
Errors exit 1, usage errors 2. Read-only; needs an authenticated `gh`.
See references/review-status.md.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

EXIT = {"evidence": 0, "pending": 10, "stale": 11, "stalled": 12, "refused": 13, "undispatched": 14, "unavailable": 15}

CODEX = "chatgpt-codex-connector[bot]"
COPILOT = "copilot-pull-request-reviewer[bot]"
# Reviews carry the first login; requested reviewers and issue events carry the second.
COPILOT_LOGINS = (COPILOT, "Copilot")
SUMMARY = "<!-- codex-pull-request-review-summary -->"
STATE = re.compile(r"<!-- codex-review-state:v1 (\{.*?\}) -->")
RECEIPT = re.compile(r"^\*\*Reviewed commit:\*\* `([0-9a-f]{7,40})`", re.M)
REFUSAL = re.compile(r"To use Codex here, .*connect to github", re.I)
LIMIT = re.compile(r"reached your Codex usage limits", re.I)
BROKEN = re.compile(r"^Codex Review: Something went wrong", re.I)
TRIGGER = re.compile(r"@codex\b(?!.*\bsecurity\b).*\breview\b", re.I)
# Copilot answers with a formal review even when it did not review.
UNABLE = re.compile(
    r"(?:\s*<!--.*?-->)*\s*(Copilot\b[^\n]*?(?:unable|n[o'’]t able) to review (?:this pull request|any files)[^\n]*)", re.I
)
RETRYABLE = re.compile(r"\berror\b", re.I)
REQUEST = re.compile(r"Review requested: (codex|copilot) @ ([0-9a-f]{40})\b")
REQUEST_LABEL = "review-requested"
STALL_MINUTES = {"codex": 10.0, "copilot": 20.0}


def when(text):
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"no time zone: {text}")
    return parsed


def gh(path):
    done = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"gh api {path}: {done.stderr.strip()}")
    return json.loads(done.stdout)


def gh_list(path):
    items, page = [], 1
    while True:
        batch = gh(f"{path}?per_page=100&page={page}")
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def login(item):
    return (item.get("user") or {}).get("login", "")


def formal_reviews(reviews, bot):
    """(time, sha, url) of the bot's submitted reviews; an empty body is only a thread reply."""
    return [
        (when(r["submitted_at"]), r["commit_id"], r["html_url"])
        for r in reviews
        if login(r) == bot and r["state"] != "PENDING" and r["commit_id"] and r["body"] and not UNABLE.match(r["body"])
    ]


def wait(start, now, args, reason):
    if now - start >= timedelta(minutes=args.stall_after):
        return "stalled", None, None, f"{reason}; no terminal evidence {args.stall_after:g} min after {start}"
    return "pending", None, None, f"{reason} since {start}"


def newest_evidence(found, head):
    """Split evidence into the newest for the head and the newest for other commits."""
    current = [e for e in found if head.startswith(e[1])]
    other = [e for e in found if not head.startswith(e[1])]
    return max(current, default=None), max(other, default=None)


def codex_summary(comments):
    """The edited-in-place summary: (comment, code_review state) or None."""
    for comment in reversed(comments):
        body = comment["body"] or ""
        if login(comment) == CODEX and body.startswith(SUMMARY):
            match = STATE.search(body)
            try:
                review = (json.loads(match[1]).get("code_review") or {}) if match else {}
            except ValueError:
                review = {}
            return comment, review
    return None


def codex_evidence(head, comments, reviews, reactions, summary):
    found = formal_reviews(reviews, CODEX)
    # One run can post a review with findings and then a receipt without any: the review wins.
    if any(e[1] == head for e in found):
        return found
    for comment in comments:
        body = comment["body"] or ""
        receipt = RECEIPT.search(body)
        if login(comment) == CODEX and receipt and not body.startswith(SUMMARY):
            found.append((when(comment["created_at"]), receipt[1], comment["html_url"]))
    if summary:
        comment, review = summary
        # A run without findings can end with only 👍, which names no commit.
        # The completed summary binds it to one.
        sha = review.get("commit_sha")
        clean = sha and review.get("status") == "completed" and review.get("has_any_findings") is False
        if clean and not any(sha.startswith(e[1]) for e in found):
            edited = when(comment["updated_at"])
            if any(login(r) == CODEX and r["content"] == "+1" and when(r["created_at"]) >= edited for r in reactions):
                found.append((edited, sha, comment["html_url"]))
    return found


def filed_requests(comments, route):
    """(time, sha) of the trigger requests for the route."""
    found = [(c, REQUEST.match(c["body"] or "")) for c in comments]
    return [(when(c["created_at"]), m[2]) for c, m in found if m and m[1] == route]


def find_dispatch(head, triggers, requests, args):
    """(dispatch time or None, bound to the head, time of an unserved request for the head)."""
    if args.since:
        return args.since, True, None
    filed, sha = max(requests, default=(None, None))
    newest = max(triggers, default=None)
    if sha is None:
        return newest, False, None
    served = [t for t in triggers if t >= filed]
    if sha == head:
        return (newest, True, None) if served else (None, False, filed)
    # The first trigger after a request for another commit served that request.
    return (newest if len(served) > 1 else None), False, None


def codex_answer(comments, since, until):
    """The newest answer after the dispatch that ends a run without a result."""
    for c in reversed(comments):
        if login(c) != CODEX or (since and when(c["created_at"]) < since) or (until and when(c["created_at"]) < until):
            continue
        if LIMIT.search(c["body"] or ""):
            return "unavailable", c["html_url"], None, "the usage limit of the route is reached"
        if BROKEN.search(c["body"] or ""):
            return "stalled", None, None, f"the route reported an error: {c['html_url']}"
    return None


def answers_trigger(refusal, comments):
    """False if the newest mention of @codex before the refusal is not a trigger, e.g. in a report."""
    before = when(refusal["created_at"])
    mentions = [
        (when(c["created_at"]), bool(TRIGGER.match(c["body"])))
        for c in comments
        if login(c) != CODEX and "@codex" in (c["body"] or "").lower() and when(c["created_at"]) <= before
    ]
    return max(mentions, default=(None, True))[1]


def unserved_request(filed, pull, args, now):
    """The trigger actor serves only ready, labelled PRs."""
    if pull.get("draft"):
        return "undispatched", None, None, "the PR is a draft, so its trigger request is not served"
    if REQUEST_LABEL not in [label["name"] for label in pull.get("labels") or []]:
        return "undispatched", None, None, f"no label {REQUEST_LABEL}, so the trigger request is not served"
    if now - filed >= timedelta(minutes=args.request_wait):
        return "undispatched", None, None, f"trigger request not served {args.request_wait:g} min after {filed}"
    return "pending", None, None, "trigger request filed, not served yet"


def classify_codex(pull, comments, reviews, reactions, args, now):
    head = pull["head"]["sha"]
    summary = codex_summary(comments)
    found = codex_evidence(head, comments, reviews, reactions, summary)
    current, other = newest_evidence(found, head)
    if current:
        return "evidence", current[2], head, "terminal evidence for the head"

    triggers = [when(c["created_at"]) for c in comments if TRIGGER.match(c["body"] or "")]
    requests = filed_requests(comments, "codex")
    dispatched, bound, unserved = find_dispatch(head, triggers, requests, args)
    edited = when(summary[0]["updated_at"]) if summary else None
    run = summary[1] if summary and summary[1].get("commit_sha") == head else {}
    running = run.get("status") == "running" and now - edited < timedelta(minutes=args.stall_after)
    running = running and not codex_answer(comments, edited, None)
    if unserved and not running and not (run and edited >= unserved):
        return unserved_request(unserved, pull, args, now)

    since = dispatched
    if run and not bound and (dispatched is None or edited > dispatched):
        dispatched, bound = edited, True
        # The run started before this edit, so its answer can come slightly earlier.
        since = edited - timedelta(minutes=1) if run.get("status") == "failed" else edited
    # The answers name no commit; without a dispatch they may belong to an earlier head.
    elsewhere = summary and not run and not bound and (dispatched is None or edited >= dispatched)
    if not elsewhere and (dispatched or not requests):
        answer = codex_answer(comments, since, edited if running else None)
        if answer:
            return answer

    refusals = [c for c in comments if login(c) == CODEX and REFUSAL.search(c["body"] or "")]
    refusals = [c for c in refusals if not dispatched or when(c["created_at"]) >= dispatched]
    refusals = [c for c in refusals if answers_trigger(c, comments)]
    signals = [e[0] for e in found] + ([edited] if edited else [])
    if refusals and not running and not any(not dispatched or s >= dispatched for s in signals):
        return "refused", refusals[-1]["html_url"], None, "the route did not accept the triggering account"

    if other and not run and not bound and (dispatched is None or other[0] >= dispatched):
        return "stale", None, other[1], "terminal evidence for another commit"
    if summary and not run and not bound and summary[1].get("status") == "completed" and (
        dispatched is None or edited >= dispatched
    ):
        return "stale", None, summary[1]["commit_sha"], "completed summary for another commit"
    other_run = summary and not run and not bound and dispatched and edited >= dispatched
    if dispatched is None or other_run:
        return "undispatched", None, None, "no dispatch found for the head"
    if run.get("status") == "failed" and edited >= dispatched:
        if now - edited >= timedelta(minutes=args.failed_grace):
            return "stalled", None, None, f"run still failed {args.failed_grace:g} min after {edited}"
    return wait(dispatched, now, args, f"run status {run.get('status') or 'unknown'}, dispatched")


def classify_copilot(pull, comments, reviews, events, args, now):
    head = pull["head"]["sha"]
    current, other = newest_evidence(formal_reviews(reviews, COPILOT), head)
    if current:
        return "evidence", current[2], head, "formal review"

    asked = [
        when(e["created_at"])
        for e in events
        if e["event"] == "review_requested" and (e.get("requested_reviewer") or {}).get("login") in COPILOT_LOGINS
    ]
    dispatched, bound, unserved = find_dispatch(head, asked, filed_requests(comments, "copilot"), args)
    answers = [(when(r["submitted_at"]), r) for r in reviews if login(r) == COPILOT and r["body"] and r["submitted_at"]]
    listed = any(r["login"] in COPILOT_LOGINS for r in pull.get("requested_reviewers") or [])
    if dispatched is None and listed and asked:
        return wait(max(asked), now, args, "Copilot is still a requested reviewer, dispatched")
    if unserved:
        # The actor serves the request only after an earlier review has ended.
        return unserved_request(max([unserved, *(t for t, _ in answers)]), pull, args, now)

    answers = [(t, r) for t, r in answers if not dispatched or t >= dispatched]
    failed = [(r["html_url"], m[1]) for _, r in answers if r["commit_id"] == head and (m := UNABLE.match(r["body"]))]
    if failed:
        url, notice = failed[-1]
        if RETRYABLE.search(notice):
            return "stalled", None, None, f"the route reported an error: {url}"
        return "unavailable", url, None, notice
    if not bound:
        if other and (dispatched is None or other[0] >= dispatched):
            return "stale", None, other[1], "formal review of another commit"
        if dispatched is None or answers:
            return "undispatched", None, None, "no dispatch found for the head"
    return wait(dispatched, now, args, "dispatched")


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", metavar="OWNER/REPO")
    parser.add_argument("pr", type=int)
    parser.add_argument("kind", choices=("codex", "copilot"))
    parser.add_argument("--since", type=when, help="time of the dispatch for the current head (ISO 8601)")
    parser.add_argument("--stall-after", type=float, metavar="MIN", default=os.environ.get("REVIEW_STALL_MINUTES"))
    parser.add_argument("--failed-grace", type=float, metavar="MIN", default=os.environ.get("REVIEW_FAILED_GRACE_MINUTES", "5"))
    parser.add_argument("--request-wait", type=float, metavar="MIN", default=os.environ.get("REVIEW_REQUEST_WAIT_MINUTES", "10"))
    parser.add_argument("--now", type=when, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.stall_after is None:
        args.stall_after = STALL_MINUTES[args.kind]
    return args


def main(argv=None):
    args = parse(argv)
    now = args.now or datetime.now(timezone.utc)
    base = f"repos/{args.repo}"
    try:
        pull = gh(f"{base}/pulls/{args.pr}")
        reviews = gh_list(f"{base}/pulls/{args.pr}/reviews")
        comments = gh_list(f"{base}/issues/{args.pr}/comments")
        if args.kind == "copilot":
            events = gh_list(f"{base}/issues/{args.pr}/events")
            result = classify_copilot(pull, comments, reviews, events, args, now)
        else:
            reactions = gh_list(f"{base}/issues/{args.pr}/reactions")
            result = classify_codex(pull, comments, reviews, reactions, args, now)
    except (RuntimeError, OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    state, url, sha, reason = result
    print(" ".join(part for part in (state, url, sha) if part))
    print(reason, file=sys.stderr)
    return EXIT[state]


if __name__ == "__main__":
    sys.exit(main())
