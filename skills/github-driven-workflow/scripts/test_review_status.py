#!/usr/bin/env python3
"""Smoke tests for review-status.py with a fake `gh` first on PATH.

Comment bodies are the parts the script reads from real Codex connector comments.
"""

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("review-status.py")
CODEX = "chatgpt-codex-connector[bot]"
HEAD, OLD = "8bda9e0e8b57bf0472cc048acfae6dac64ae880e", "9f1ec50611c402d070d1a7e5a56874236cabd473"
URL = "https://github.com/o/r/pull/1#"

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
path = sys.argv[2].split("?")[0]
if path not in data:
    sys.exit("gh: Not Found (HTTP 404)")
page = int(sys.argv[2].rsplit("page=", 1)[1]) if "&page=" in sys.argv[2] else None
print(json.dumps(data[path] if page is None else data[path][(page - 1) * 100 : page * 100]))
"""


def at(clock):
    return f"2026-12-13T{clock}:00Z"


def comment(user, clock, body, edited=None):
    return {
        "user": {"login": user},
        "created_at": at(clock),
        "updated_at": at(edited or clock),
        "body": body,
        "html_url": f"{URL}issuecomment-{clock}",
    }


def summary(sha, status, clock="10:01", edited=None, findings=None):
    review = {"commit_sha": sha, "has_any_findings": findings, "has_unresolved_findings": findings, "status": status}
    state = json.dumps({"code_review": review, "security_review": {"commit_sha": None, "status": None}})
    body = f"<!-- codex-pull-request-review-summary -->\n<!-- codex-review-state:v1 {state} -->\n\n<details>"
    return comment(CODEX, clock, body, edited)


def receipt(sha, clock):
    body = "<!-- codex-review-receipt:v1 -->\n\nCodex Review: Didn't find any major issues. Hooray!\n\n"
    return comment(CODEX, clock, f"{body}**Reviewed commit:** `{sha[:10]}`\n")


def refusal(clock):
    link = "https://chatgpt.com/codex/cloud/settings/connectors"
    return comment(CODEX, clock, f"To use Codex here, [create a Codex account and connect to github]({link}).")


def limit(clock):
    return comment(CODEX, clock, "You have reached your Codex usage limits for code reviews. You can see your limits in")


def request(sha, clock):
    return comment("agent", clock, f"Review requested: codex @ {sha}\n\n---\nfooter")


def trigger(clock):
    return comment("owner", clock, "@codex review")


def review(user, sha, clock, state="COMMENTED", body="### 💡 Codex Review"):
    return {
        "user": {"login": user},
        "submitted_at": at(clock),
        "commit_id": sha,
        "state": state,
        "body": body,
        "html_url": f"{URL}pullrequestreview-{clock}",
    }


def thumb(clock):
    return {"user": {"login": CODEX}, "content": "+1", "created_at": at(clock)}


class ReviewStatus(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        fake = self.root / "gh"
        fake.write_text(FAKE_GH)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)

    def check(self, code, out, now, comments=(), reviews=(), reactions=(), kind="codex", extra=(), env=None, drop=(), pull=None):
        data = {
            "repos/o/r/pulls/1": {"head": {"sha": HEAD}, "draft": False, "labels": [{"name": "review-requested"}], **(pull or {})},
            "repos/o/r/pulls/1/reviews": list(reviews),
            "repos/o/r/issues/1/comments": list(comments),
            "repos/o/r/issues/1/reactions": list(reactions),
        }
        for path in drop:
            del data[path]
        file = self.root / "data.json"
        file.write_text(json.dumps(data))
        path = f"{self.root}{os.pathsep}{os.environ['PATH']}"
        environ = {**os.environ, "PATH": path, "FAKE_GH_DATA": str(file), **(env or {})}
        command = [sys.executable, str(SCRIPT), "o/r", "1", kind, "--now", at(now), *extra]
        done = subprocess.run(command, capture_output=True, text=True, env=environ)
        self.assertEqual((done.returncode, done.stdout.strip()), (code, out), done.stderr)

    asked = (request(HEAD, "10:00"), trigger("10:01"))

    def test_transient_failed_is_never_a_failure(self):
        self.check(10, "pending", "10:03", [*self.asked, summary(HEAD, "failed", edited="10:02", findings=True)])
        self.check(10, "pending", "10:04", [*self.asked, summary(HEAD, "running", edited="10:03")])
        done = [*self.asked, summary(HEAD, "completed", edited="10:05", findings=False), receipt(HEAD, "10:05")]
        self.check(0, f"evidence {URL}issuecomment-10:05 {HEAD}", "10:06", done)

    def test_failed_beyond_the_grace_period_stalls(self):
        failed = [*self.asked, summary(HEAD, "failed", edited="10:02")]
        self.check(12, "stalled", "10:08", failed)
        self.check(10, "pending", "10:08", failed, env={"REVIEW_FAILED_GRACE_MINUTES": "10"})

    def test_completed_summary_alone_is_not_evidence(self):
        self.check(10, "pending", "10:06", [*self.asked, summary(HEAD, "completed", edited="10:05", findings=True)])

    def test_completed_summary_binds_the_reaction(self):
        clean = [*self.asked, summary(HEAD, "completed", edited="10:05", findings=False)]
        self.check(0, f"evidence {URL}issuecomment-10:01 {HEAD}", "10:06", clean, reactions=[thumb("10:05")])
        self.check(10, "pending", "10:06", clean, reactions=[thumb("09:00")])

    def test_formal_review_of_the_head(self):
        found = f"evidence {URL}pullrequestreview-10:05 {HEAD}"
        self.check(0, found, "10:06", self.asked, [review(CODEX, HEAD, "10:05")])
        self.check(10, "pending", "10:06", self.asked, [review(CODEX, HEAD, "10:05", "PENDING")])
        self.check(10, "pending", "10:06", self.asked, [review("someone", HEAD, "10:05")])
        self.check(10, "pending", "10:06", self.asked, [review(CODEX, HEAD, "10:05", body="")])
        self.check(10, "pending", "10:06", self.asked, [review(CODEX, None, "10:05")])

    def test_receipt_is_preferred_to_the_summary(self):
        done = [*self.asked, summary(HEAD, "completed", edited="10:06", findings=False), receipt(HEAD, "10:05")]
        self.check(0, f"evidence {URL}issuecomment-10:05 {HEAD}", "10:07", done, reactions=[thumb("10:06")])

    def test_completed_summary_for_another_commit_is_stale(self):
        old = [trigger("09:00"), summary(OLD, "completed", "09:01", "09:05", True)]
        self.check(11, f"stale {OLD}", "10:00", old)
        self.check(11, f"stale {OLD}", "10:00", [request(OLD, "08:59"), *old], [review(CODEX, OLD, "09:05")])

    def test_new_dispatch_supersedes_stale_evidence(self):
        old = [summary(OLD, "completed", "09:01", "09:05", True)]
        self.check(10, "pending", "10:02", [*old, *self.asked], [review(CODEX, OLD, "09:05")])
        self.check(12, "stalled", "10:21", [*old, *self.asked], [review(CODEX, OLD, "09:05")])

    def test_running_past_the_deadline_stalls(self):
        running = [*self.asked, summary(HEAD, "running")]
        self.check(10, "pending", "10:10", running)
        self.check(12, "stalled", "10:11", running)
        self.check(10, "pending", "10:11", running, extra=["--stall-after", "30"])

    def test_newest_trigger_restarts_the_wait(self):
        again = [*self.asked, trigger("10:25"), summary(HEAD, "running", edited="10:26")]
        self.check(10, "pending", "10:27", again)
        self.check(12, "stalled", "10:45", again)
        self.check(10, "pending", "10:27", [*self.asked, summary(HEAD, "failed", edited="10:05"), trigger("10:25")])

    def test_request_for_an_older_head(self):
        old = [request(OLD, "10:00"), trigger("10:01"), summary(OLD, "running", edited="10:02")]
        self.check(14, "undispatched", "10:30", old)
        reviewed = [review(CODEX, OLD, "10:05")]
        self.check(11, f"stale {OLD}", "10:30", old, reviewed)
        self.check(10, "pending", "10:30", [*old, trigger("10:29")], reviewed)

    def test_no_dispatch(self):
        self.check(14, "undispatched", "10:00")
        self.check(14, "undispatched", "10:00", [summary(OLD, "failed", "09:00")])
        self.check(14, "undispatched", "10:00", [comment("owner", "09:00", "@codex security review")])
        self.check(14, "undispatched", "10:00", kind="copilot")

    def test_automatic_review_without_a_trigger(self):
        self.check(10, "pending", "10:02", [summary(HEAD, "running")])
        self.check(12, "stalled", "10:21", [summary(HEAD, "running")])
        pushed = [trigger("09:00"), summary(HEAD, "running", "09:01", "12:01")]
        self.check(10, "pending", "12:02", pushed, [review(CODEX, OLD, "09:05")])
        self.check(12, "stalled", "12:21", pushed, [review(CODEX, OLD, "09:05")])

    def test_automatic_review_after_an_unserved_request(self):
        started = [request(HEAD, "10:00"), summary(HEAD, "running", "10:01")]
        self.check(10, "pending", "10:10", started)
        self.check(12, "stalled", "10:30", started)
        self.check(12, "stalled", "10:07", [request(HEAD, "10:00"), summary(HEAD, "failed", "10:01")])
        earlier = [summary(HEAD, "running", "10:00"), request(HEAD, "10:01")]
        self.check(10, "pending", "10:02", earlier, pull={"labels": []})

    def test_new_request_for_the_same_head_restarts_the_wait(self):
        again = [*self.asked, summary(HEAD, "running"), request(HEAD, "10:25")]
        self.check(10, "pending", "10:34", again)
        self.check(10, "pending", "10:49", [*again, trigger("10:40")])
        self.check(12, "stalled", "10:50", [*again, trigger("10:40")])

    def test_request_that_is_not_served(self):
        filed = [request(HEAD, "10:00")]
        self.check(10, "pending", "10:02", filed)
        self.check(14, "undispatched", "10:02", filed, pull={"draft": True})
        self.check(14, "undispatched", "10:02", filed, pull={"labels": []})
        self.check(14, "undispatched", "10:10", filed)
        self.check(10, "pending", "10:10", filed, extra=["--request-wait", "15"])

    def test_usage_limit(self):
        failed, answer = summary(HEAD, "failed", findings=True), limit("10:02")
        out = f"unavailable {URL}issuecomment-10:02"
        self.check(15, out, "10:03", [*self.asked, failed, answer])
        self.check(15, out, "10:03", [*self.asked, answer])
        self.check(15, out, "10:05", [*self.asked, failed, answer, refusal("10:04")])
        self.check(10, "pending", "10:32", [*self.asked, answer, request(HEAD, "10:30")])
        self.check(10, "pending", "10:32", [*self.asked, answer, request(HEAD, "10:30"), trigger("10:31")])
        self.check(14, "undispatched", "10:32", [request(OLD, "09:00"), trigger("09:01"), limit("09:02")])
        self.check(14, "undispatched", "10:32", [summary(OLD, "failed", "09:00", findings=True), limit("09:01")])
        direct = [summary(OLD, "completed", "09:00", findings=False), trigger("10:01"), answer]
        self.check(15, out, "10:03", direct)
        self.check(15, out, "10:03", [request(OLD, "08:58"), trigger("08:59"), *direct])
        self.check(15, out, "10:03", [summary(HEAD, "failed", findings=True), answer])
        self.check(15, out, "10:04", [summary(HEAD, "failed", edited="10:03", findings=True), answer])
        earlier = [request(OLD, "09:00"), trigger("09:01"), limit("09:02")]
        self.check(10, "pending", "10:02", [*earlier, summary(HEAD, "failed", "10:01")])
        self.check(12, "stalled", "10:06", [*earlier, summary(HEAD, "failed", "10:01")])
        self.check(10, "pending", "10:02", [*earlier, summary(HEAD, "completed", "10:01")])
        self.check(0, f"evidence {URL}issuecomment-10:35 {HEAD}", "10:36", [*self.asked, answer, receipt(HEAD, "10:35")])

    def test_reported_error_stalls_at_once(self):
        broken = comment(CODEX, "10:03", "Codex Review: Something went wrong. Try again later by commenting “@codex review”.")
        self.check(12, "stalled", "10:04", [*self.asked, broken])
        self.check(12, "stalled", "10:04", [*self.asked, summary(HEAD, "running"), broken])
        self.check(10, "pending", "10:06", [*self.asked, broken, trigger("10:05")])
        self.check(10, "pending", "10:06", [*self.asked, summary(HEAD, "running"), broken, request(HEAD, "10:05")])

    def test_review_with_findings_wins_over_a_receipt_of_the_same_run(self):
        both = [*self.asked, receipt(HEAD, "10:05")]
        self.check(0, f"evidence {URL}pullrequestreview-10:04 {HEAD}", "10:06", both, [review(CODEX, HEAD, "10:04")])

    def test_refusal(self):
        self.check(13, f"refused {URL}issuecomment-10:00", "10:01", [refusal("10:00")])
        self.check(13, f"refused {URL}issuecomment-10:02", "10:03", [trigger("10:01"), refusal("10:02")])

    def test_refusal_of_another_account_does_not_hide_the_run(self):
        self.check(10, "pending", "10:02", [refusal("09:00"), *self.asked])
        self.check(10, "pending", "10:04", [*self.asked, summary(HEAD, "running"), refusal("10:03")])
        automatic = [summary(HEAD, "running", edited="10:02"), trigger("10:05"), refusal("10:06")]
        self.check(10, "pending", "10:07", automatic)
        self.check(13, f"refused {URL}issuecomment-10:06", "10:30", automatic)
        self.check(10, "pending", "10:23", [*self.asked, refusal("10:02"), trigger("10:22")])

    def test_refusal_of_a_mention_in_a_report(self):
        report = comment("agent", "10:02", "The trigger `@codex review` was posted.")
        self.check(10, "pending", "10:04", [*self.asked, report, refusal("10:03")])

    def test_copilot(self):
        bot, since = "copilot-pull-request-reviewer[bot]", ["--since", at("10:00")]
        found = f"evidence {URL}pullrequestreview-10:05 {HEAD}"
        self.check(0, found, "10:06", reviews=[review(bot, HEAD, "10:05")], kind="copilot")
        self.check(11, f"stale {OLD}", "10:06", reviews=[review(bot, OLD, "09:05")], kind="copilot")
        self.check(10, "pending", "10:06", reviews=[review(bot, OLD, "09:05")], kind="copilot", extra=since)
        self.check(12, "stalled", "10:20", kind="copilot", extra=since)
        unable = "Copilot encountered an error and was unable to review this pull request."
        self.check(10, "pending", "10:06", reviews=[review(bot, HEAD, "10:05", body=unable)], kind="copilot", extra=since)

    def test_reads_every_page(self):
        chatter = [comment("someone", "09:00", "note") for _ in range(100)]
        self.check(0, f"evidence {URL}issuecomment-10:05 {HEAD}", "10:06", [*chatter, receipt(HEAD, "10:05")])

    def test_errors(self):
        self.check(1, "", "10:00", drop=["repos/o/r/issues/1/comments"])
        self.check(2, "", "10:00", extra=["--since", "2026-12-13T10:00:00"])
        self.check(2, "", "10:00", env={"REVIEW_STALL_MINUTES": "soon"})


if __name__ == "__main__":
    unittest.main()
