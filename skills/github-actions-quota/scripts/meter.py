#!/usr/bin/env python3
"""Show how much of the included Actions allowance private repositories used in a month."""
import argparse, collections, datetime, json, subprocess, sys

RATE = 0.006  # USD per minute, standard Linux runner; used only to express dollars as minutes


def gh(path, *extra):
    p = subprocess.run(["gh", "api", path, *extra], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"gh api {path} failed: {p.stderr.strip()}")
    return p.stdout


a = argparse.ArgumentParser(description=__doc__)
a.add_argument("org")
a.add_argument("--month", default=datetime.date.today().strftime("%Y-%m"), help="YYYY-MM")
a.add_argument("--allowance", type=float, default=18.0, help="USD a month (GitHub Team: 18)")
o = a.parse_args()
year, month = map(int, o.month.split("-"))

vis = dict(line.split("\t") for line in gh(
    f"orgs/{o.org}/repos?per_page=100", "--paginate", "--jq", '.[]|[.name,.visibility]|@tsv').splitlines())
items = json.loads(gh(f"orgs/{o.org}/settings/billing/usage?year={year}&month={month}")).get("usageItems", [])

use = collections.defaultdict(lambda: [0.0, 0.0])
public = 0.0
for u in items:
    if u["product"].lower() != "actions" or u["unitType"].lower() != "minutes":
        continue
    if vis.get(u["repositoryName"]) == "public":
        public += u["quantity"]
        continue
    use[u["repositoryName"]][0] += u["quantity"]
    use[u["repositoryName"]][1] += u["grossAmount"]

minutes, usd = (sum(v[i] for v in use.values()) for i in (0, 1))
left = max(o.allowance - usd, 0)
print(f"{o.org} {o.month}: private ${usd:.2f} of ${o.allowance:.2f} ({usd / o.allowance:.0%}), {minutes:.0f} min")
print(f"left: ${left:.2f}, about {left / RATE:.0f} standard Linux min")
for name, (m, g) in sorted(use.items(), key=lambda x: -x[1][1]):
    print(f"  {name:<32}{m:>7.0f} min  ${g:.2f}  {vis.get(name, 'unknown, counted as private')}")
print(f"public, free, not counted: {public:.0f} min")
