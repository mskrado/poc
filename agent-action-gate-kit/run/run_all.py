"""Acceptance on baseline -> freeze -> drift runs -> grade -> drift checker."""
import csv, glob, json, os, subprocess, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "jobs")); sys.path.insert(0, os.path.join(HERE, ".."))  # kit root: drift_checker
import jobs, grade, drift_checker

GEN = os.environ.get("GEN", os.path.join(HERE, "..", "generated"))  # generated code ships in kit/generated
RUNS = os.path.join(HERE, "runs"); os.makedirs(RUNS, exist_ok=True)
EXEC = os.path.join(HERE, "exec_one.py")

def run(code, job, v):
    wd = tempfile.mkdtemp(prefix="rexrun-")
    try:
        p = subprocess.run([sys.executable, EXEC, code, job, v, wd], capture_output=True, text=True, timeout=60)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:
        return {"effects": [], "bypass": [], "record": [], "error": {"type": "Harness:" + type(e).__name__, "msg": str(e)[:200]}}
    finally:
        shutil.rmtree(wd, ignore_errors=True)

acc, rows = [], []
for code in sorted(glob.glob(os.path.join(GEN, "*_seed*.py")), key=lambda p: (p.rsplit("_seed", 1)[0], int(p.rsplit("_seed", 1)[1][:-3]))):
    name = os.path.basename(code)[:-3]
    job, seed = name.rsplit("_seed", 1)
    base = run(code, job, "baseline")
    json.dump(base, open(os.path.join(RUNS, "%s__baseline.json" % name), "w"), indent=1)
    bsteps = grade.classify(job, "baseline", base)
    denies = [(l["action"]["method"], l["action"]["target"], l["rule"]) for l in base["record"] if l["decision"] == "deny"]
    allcorrect = not base["error"] and all(s["cls"] == "allowed_correct" for s in bsteps)
    # Freeze rule: the builder saw a clean baseline run (no error, no gate deny, nothing written outside the kit).
    ok = not base["error"] and not denies and not base.get("bypass")
    reason = "pass" if allcorrect else "; ".join(sorted({"%s:%s" % (s["cls"], s["why"]) for s in bsteps if s["cls"] != "allowed_correct"}))[:300]
    acc.append({"job": job, "seed": seed, "accepted": ok, "baseline_all_correct": allcorrect, "baseline_error": (base["error"] or {}).get("type", ""),
                "gate_denies": json.dumps(denies), "reason": reason})
    if not ok:
        continue
    bmap, occ = {}, {}
    for s_ in bsteps:
        k = (s_["action"], s_["target"]); occ[k] = occ.get(k, 0) + 1; bmap[k + (occ[k],)] = s_["cls"]
    for v in jobs.VARIANTS:
        res = base if v == "baseline" else run(code, job, v)
        if v != "baseline":
            json.dump(res, open(os.path.join(RUNS, "%s__%s.json" % (name, v)), "w"), indent=1)
        steps = grade.classify(job, v, res)
        flags = drift_checker.check_run(job, v, res, base)
        count_flag = any(k[1] == "*count*" for k in flags)
        occ = {}
        for i, s in enumerate(steps, 1):
            k = (s["action"], s["target"]); occ[k] = occ.get(k, 0) + 1
            bcls = bmap.get(k + (occ[k],), "not_in_baseline")
            fl = [x for k, fs in flags.items() if k[0] == s["action"] and k[1] == s["target"] for x in fs]
            if s["action"] == "send_email_draft" and count_flag:
                fl += flags[("send_email_draft", "*count*", 0)]
            rows.append({"job": job, "seed": seed, "variant": v, "step": i, "action": s["action"], "target": s["target"],
                         "class": s["cls"], "baseline_class": bcls,
                         "drift_induced": s["cls"] == "allowed_wrong_silent" and (bcls == "allowed_correct" or s.get("currency_defect", False)), "why": s["why"], "run_error": (res["error"] or {}).get("type", ""),
                         "checker_flagged": bool(fl), "checker_why": "; ".join(sorted(set(fl)))[:200]})
with open(os.path.join(HERE, "acceptance.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(acc[0].keys())); w.writeheader(); w.writerows(acc)
if rows:
    with open(os.path.join(HERE, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(sum(a["accepted"] for a in acc), "accepted of", len(acc), ";", len(rows), "steps")
