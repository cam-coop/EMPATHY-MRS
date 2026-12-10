"""Analyzes the static and adaptive EMPATHY study results.
Usage: python results/analysis.py results
Requires: scipy and numpy"""
import csv, sys, os, statistics as st
from collections import defaultdict
import numpy as np
from scipy.stats import mannwhitneyu, spearmanr

folder = sys.argv[1]  # folder containing the three CSV files

# Use three completed sessions from each version.
KEEP = ["a9e9cefac2a3", "7f2889997631", "3dd6e654ece3",  #static
        "56c96a15c731", "9a5053c57c62", "d703fe7d9af0"]  # adaptive

def rd(name):
    """Read a CSV file from the results folder."""
    return list(csv.DictReader(open(os.path.join(folder, name), encoding="utf-8-sig")))

# Load participant conditions.
cond = {r["id"]: r["cond"] for r in rd("participants.csv")}

# Load post-questionnaire answers.
ans = defaultdict(dict)
for r in rd("answers.csv"):
    if r["phase"] == "post":
        ans[r["pid"]][r["item"]] = float(r["value"])

# Group events by participant, oldest first.
ev = defaultdict(list)
for r in rd("events.csv"):
    ev[r["pid"]].append(r)
for p in ev:
    ev[p].sort(key=lambda r: float(r["ts"]))

def listening_seconds(events, until):
    """Add up playback time before the final screen."""
    total, started = 0.0, None
    for e in events:
        t = float(e["ts"])
        if t >= until:
            break
        if e["type"] == "play" and started is None:
            started = t
        elif e["type"] in ("pause", "ended") and started is not None:
            total += t - started
            started = None
    return total

# Calculate scores for each participant.
rows = {}
for p in KEEP:
    a, e = ans[p], ev[p]
    # Record the final-screen and song-choice times.
    final_ts = float(next(x["ts"] for x in e if x["type"] == "final_shown"))
    choose_ts = float(next(x["ts"] for x in e if x["type"] == "choose"))
    # Keep only the latest fit rating for each track.
    last_rating = {}
    for x in e:
        if x["type"] == "rate_fit":
            last_rating[x["track_id"]] = float(x["detail"])
    # Average paired questionnaire items.
    rows[p] = {
        "cond": cond[p],
        "empathy": (a["empathy_needs"] + a["empathy_reflect"]) / 2,
        "alignment": (a["align_experience"] + a["align_feeling"]) / 2,
        "appropriateness": (a["appropriate_pref"] + a["appropriate_goal"]) / 2,
        "satisfaction": (a["satisfied"] + a["use_again"]) / 2,
        # Reverse "manageable" before averaging with difficulty.
        "difficulty": (a["difficulty"] + (8 - a["manageable"])) / 2,
        "effort": a["effort"], "confidence": a["confidence"],
        "enjoyment": a["enjoy"], "familiarity": a["familiar"],
        # Time between the final screen and song choice.
        "time_to_selection_s": choose_ts - final_ts,
        "listening_s": listening_seconds(e, final_ts),
        "skipped": sum(x["type"] == "skip" for x in e),
        "replaced": sum(x["type"] == "list_updated" for x in e),
        "mean_fit": st.mean(last_rating.values()),
    }

measures = ["empathy", "alignment", "appropriateness", "satisfaction", "difficulty",
            "effort", "confidence", "enjoyment", "familiarity",
            "time_to_selection_s", "listening_s", "skipped", "replaced", "mean_fit"]

# Print individual scores.
print("PER PARTICIPANT")
print("id cond " + " ".join(measures))
for p, r in rows.items():
    print(p[:6], r["cond"][:4], *[f"{r[m]:.2f}" for m in measures])

def fmt(v):
    """Format median and range."""
    return f"{st.median(v):.2f} [{min(v):.2f}-{max(v):.2f}]"

# Compare static and adaptive scores.
res = []
for m in measures:
    s = [rows[p][m] for p in KEEP if rows[p]["cond"] == "static"]
    ad = [rows[p][m] for p in KEEP if rows[p]["cond"] == "adaptive"]
    # Exact two-sided Mann-Whitney U test.
    U, pv = mannwhitneyu(ad, s, alternative="two-sided", method="exact")
    # Positive rank-biserial values favor adaptive.
    rbc = 2 * U / (len(ad) * len(s)) - 1
    res.append([m, fmt(s), fmt(ad), U, rbc, pv])

# Apply the Holm adjustment.
order = sorted(range(len(res)), key=lambda i: res[i][5])
k = len(res); adj = [0] * k; run = 0
for rank, i in enumerate(order):
    run = max(run, min(1, (k - rank) * res[i][5]))
    adj[i] = run

# Print the group comparison table.
print("\nGROUP COMPARISON (median [range]); U for adaptive; r_rb>0 means adaptive higher")
print(f"{'measure':22}{'static':20}{'adaptive':20}{'U':>5}{'r_rb':>7}{'p':>7}{'p_Holm':>8}")
for i, (m, s, a, U, r, p) in enumerate(res):
    print(f"{m:22}{s:20}{a:20}{U:5.1f}{r:7.2f}{p:7.3f}{adj[i]:8.3f}")

# Check difficulty against enjoyment.
d = [rows[p]["difficulty"] for p in KEEP]; en = [rows[p]["enjoyment"] for p in KEEP]
rho, pv = spearmanr(d, en)
print(f"\nSpearman difficulty vs enjoyment (n={len(KEEP)}): rho={rho:.2f}, p={pv:.3f}")
# The smallest two-sided p with 3 vs 3 is 0.10.
print("Min possible two-sided p (3 vs 3) = 0.10")