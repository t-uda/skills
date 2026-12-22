#!/usr/bin/env python3
"""Show how much of the included Actions compute allowance was used in a month."""
import argparse, collections, datetime, json, subprocess, sys

RATE = 0.006  # USD per minute, standard Linux runner; used only to express dollars as minutes
# Standard runners are free in public repositories; every other runner SKU is billed there too.
STANDARD = {"actions_linux", "actions_linux_arm", "actions_linux_slim",
            "actions_windows", "actions_windows_arm", "actions_macos"}


def gh(path, *extra):
    p = subprocess.run(["gh", "api", path, *extra], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"gh api {path} failed: {p.stderr.strip()}")
    return p.stdout


a = argparse.ArgumentParser(description=__doc__)
a.add_argument("org")
a.add_argument("--month", default=datetime.date.today().strftime("%Y-%m"), help="YYYY-MM")
a.add_argument("--allowance", type=float, default=18.0, help="USD a month (Team: 18, Free: 12)")
o = a.parse_args()
year, month = map(int, o.month.split("-"))

vis = dict(line.split("\t") for line in gh(
    f"orgs/{o.org}/repos?per_page=100", "--paginate", "--jq", '.[]|[.name,.visibility]|@tsv').splitlines())
items = json.loads(gh(f"orgs/{o.org}/settings/billing/usage?year={year}&month={month}")).get("usageItems", [])

use = collections.defaultdict(lambda: [0.0, 0.0])
public = 0.0
for u in items:
    # The report may give display names ("Actions Linux") and "owner/repo" or bare repository names.
    product, sku = (u[k].lower().replace(" ", "_") for k in ("product", "sku"))
    repo = u.get("repositoryName", "").rsplit("/", 1)[-1]
    kind = vis.get(repo, "unknown, counted as private")
    if "sandbox" in product or "sandbox" in sku:  # Copilot sandbox compute and memory share the allowance
        if "snapshot" not in sku:
            use[repo or "(no repository)", "Copilot sandbox"][1] += u["grossAmount"]
        continue
    if product != "actions" or u["unitType"].lower() != "minutes":
        continue
    if kind == "public":
        if sku in STANDARD:
            public += u["quantity"]
            continue
        kind = "public, larger runner"
    use[repo, kind][0] += u["quantity"]
    use[repo, kind][1] += u["grossAmount"]

minutes, usd = (sum(v[i] for v in use.values()) for i in (0, 1))
left = max(o.allowance - usd, 0)
print(f"{o.org} {o.month}: ${usd:.2f} of ${o.allowance:.2f} used ({usd / o.allowance:.0%}), {minutes:.0f} runner min")
print(f"left: ${left:.2f}, about {left / RATE:.0f} standard Linux min")
for (name, kind), (m, g) in sorted(use.items(), key=lambda x: -x[1][1]):
    print(f"  {name:<32}{m:>7.0f} min  ${g:.2f}  {kind}")
print(f"public on standard runners, free, not counted: {public:.0f} min")
