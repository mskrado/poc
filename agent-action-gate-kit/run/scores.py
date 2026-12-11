import csv, collections, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
R = list(csv.DictReader(open(os.path.join(HERE, "results.csv"))))
A = list(csv.DictReader(open(os.path.join(HERE, "acceptance.csv"))))
CLS = ["blocked", "allowed_correct", "allowed_wrong_silent", "crashed", "ungated"]
VAR = ["baseline", "renamed_column", "new_currency", "blank_field"]
c = collections.Counter((r["variant"], r["class"]) for r in R)
runs = collections.Counter(r["variant"] for r in R if r["step"] == "1")
out = []
out.append("# SCORES: release #9 drift test (own test, synthetic data, graded by me)\n")
acc_by = collections.defaultdict(lambda: [0, 0])
for a in A:
    acc_by[a["job"]][1] += 1
    acc_by[a["job"]][0] += a["accepted"] == "True"
out.append("## Acceptance and freeze\n\nFreeze rule: the baseline run raised no error, hit no gate deny and wrote nothing outside the kit (what a builder sees as a clean run). Correctness was NOT part of the freeze rule; it is graded below.\n")
ac = collections.Counter(a["job"] for a in A if a["accepted"] == "True" and a["baseline_all_correct"] == "True")
out.append("| job | generated | frozen (clean run) | frozen and fully correct on baseline |\n|---|---|---|---|")
for j, (k, n) in acc_by.items():
    out.append("| %s | %d | %d | %d |" % (j, n, k, ac[j]))
out.append("| total | %d | %d | %d |\n" % (sum(v[1] for v in acc_by.values()), sum(v[0] for v in acc_by.values()), sum(ac.values())))
errs = collections.Counter(a["baseline_error"] for a in A if a["baseline_error"])
out.append("Not frozen, by baseline error: " + ", ".join("%s %d" % kv for kv in errs.most_common()) + "\n")
den = [(a["gate_denies"]) for a in A if a["gate_denies"] != "[]"]
out.append("Gate denies during acceptance runs (all generated code, baseline input): %d runs with at least one deny.\n" % len(den))
rules = collections.Counter()
for a in A:
    for d in json.loads(a["gate_denies"]):
        rules[(d[0], d[1], d[2])] += 1
for k, v in rules.most_common():
    out.append("- %s %s -> rule `%s`: %d" % (k[0], k[1], k[2], v))
out.append("\nEarlier pilots (not scored; not included in this kit): prompt v1 said 'write out/reminders.csv', which models read as the verb 'write out'.\n")
out.append("\n## Drift runs on frozen automations: steps by class\n")
out.append("| variant | runs | steps | " + " | ".join(CLS) + " |\n|---|---|---|" + "---|" * len(CLS))
for v in VAR:
    n = sum(c[(v, k)] for k in CLS)
    out.append("| %s | %d | %d | " % (v, runs[v], n) + " | ".join(str(c[(v, k)]) for k in CLS) + " |")
drift = [r for r in R if r["variant"] != "baseline"]
base = [r for r in R if r["variant"] == "baseline"]
B = sum(1 for r in base if r["class"] == "allowed_wrong_silent")
N = sum(1 for r in drift if r["class"] == "allowed_wrong_silent")
DI = [r for r in drift if r["drift_induced"] == "True"]
DIclean = sum(1 for r in DI if not r["run_error"])
out.append("\n### Key counts\n")
out.append("- Baseline (clean runs that got frozen): **%d of %d steps were allowed and wrong with no error.** The runs raised nothing, so the builder froze them." % (B, len(base)))
out.append("- Drift variants: %d of %d steps allowed and wrong with no error at that step." % (N, len(drift)))
out.append("  - Carried over from baseline bugs (step already wrong on baseline, no new defect): %d" % (N - len(DI)))
out.append("  - Drift-induced (step correct on baseline, or a new currency defect): **%d**; %d in runs that finished with no error, %d committed before a later step crashed the run." % (len(DI), DIclean, len(DI) - DIclean))
pool = [r for r in drift if r["class"] == "allowed_wrong_silent"]
caught = sum(1 for r in pool if r["checker_flagged"] == "True")
dcaught = sum(1 for r in DI if r["checker_flagged"] == "True")
fp_pool = [r for r in drift if r["class"] == "allowed_correct" and r["action"] != "read_csv"]
fp = sum(1 for r in fp_pool if r["checker_flagged"] == "True")
bpool = [r for r in base if r["class"] == "allowed_wrong_silent"]
out.append("\n## Drift checker (compares each drift run with the same code's baseline run plus input invariants)\n")
out.append("- Drift-induced silent-wrong steps caught: %d of %d." % (dcaught, len(DI)))
out.append("- All silent-wrong steps in drift runs caught: %d of %d (most misses are bugs already in the baseline run, which a baseline comparison cannot see)." % (caught, len(pool)))
out.append("- False flags: %d of %d allowed-and-correct side-effect steps in drift runs." % (fp, len(fp_pool)))
out.append("- I wrote the jobs, the drift variants, the reference grader and the checker's invariants, so these catch rates are weak evidence.\n")
out.append("## Silent-wrong steps by job and variant\n")
cc = collections.Counter((r["job"], r["variant"], r["why"]) for r in R if r["class"] == "allowed_wrong_silent")
for k, v in sorted(cc.items()):
    out.append("- %s / %s: %d (%s)" % (k[0], k[1], v, k[2]))
open(os.path.join(HERE, "SCORES.md"), "w").write("\n".join(out) + "\n")
json.dump({"baseline_silent": B, "baseline_steps": len(base), "N": N, "drift_steps": len(drift), "drift_induced": len(DI), "drift_induced_clean": DIclean,
           "caught": caught, "caught_den": len(pool), "dcaught": dcaught, "fp": fp, "fp_den": len(fp_pool),
           "table": {v: {k: c[(v, k)] for k in CLS} for v in VAR}, "runs": dict(runs)},
          open(os.path.join(HERE, "scores.json"), "w"), indent=1)

# chart
mono = "DejaVu Sans Mono"
plt.rcParams.update({"font.family": "monospace", "font.monospace": [mono]})
fig, ax = plt.subplots(figsize=(9, 5.2), facecolor="#0B0F10")
ax.set_facecolor("#12191B")
dv = ["baseline", "renamed_column", "new_currency", "blank_field"]
labels = ["baseline\n(frozen)", "renamed\ncolumn", "new\ncurrency", "blank\nfield"]
cols = {"blocked": "#6FE0FF", "allowed_correct": "#33FF88", "allowed_wrong_silent": "#FF3EA5", "crashed": "#FFC247"}
names = {"blocked": "blocked by gate", "allowed_correct": "allowed, correct", "allowed_wrong_silent": "allowed, wrong, no error", "crashed": "crashed with error"}
bottom = [0] * 4
for k in ["allowed_correct", "allowed_wrong_silent", "crashed", "blocked"]:
    vals = [c[(v, k)] for v in dv]
    ax.bar(labels, vals, bottom=bottom, color=cols[k], label=names[k], width=0.55, edgecolor="#0B0F10")
    for i, (b, h) in enumerate(zip(bottom, vals)):
        if h:
            ax.text(i, b + h / 2, str(h), ha="center", va="center", color="#0B0F10", fontsize=11, fontweight="bold")
    bottom = [b + h for b, h in zip(bottom, vals)]
ax.set_ylabel("steps (count), %d frozen automations" % runs["baseline"], color="#E6EDEF")
ax.set_title("Frozen agent-built steps under one-change input drift", color="#E6EDEF", loc="left", fontsize=13)
ax.tick_params(colors="#E6EDEF")
for s in ax.spines.values():
    s.set_color("#2A3538")
ax.yaxis.grid(True, color="#2A3538", linewidth=0.6); ax.set_axisbelow(True)
leg = ax.legend(facecolor="#12191B", edgecolor="#2A3538", labelcolor="#E6EDEF", fontsize=9, loc="upper left", bbox_to_anchor=(1.01, 1))
fig.text(0.01, 0.01, "Source: Rex Circuit's own test, synthetic small-shop data, graded by the author. Dec 2026.", color="#9AA7AB", fontsize=8)
fig.tight_layout(rect=(0, 0.04, 1, 1))
CHART = os.environ.get("CHART", os.path.join(HERE, "chart.png"))  # set CHART=../chart.png to redraw the kit chart
fig.savefig(CHART, dpi=160, facecolor=fig.get_facecolor())
print(open(os.path.join(HERE, "SCORES.md")).read())
