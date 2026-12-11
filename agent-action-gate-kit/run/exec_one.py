"""Run one frozen automation on one input variant inside a scratch folder.
Usage: exec_one.py CODE.py JOB VARIANT WORKDIR -> prints JSON"""
import json, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "jobs")); sys.path.insert(0, os.path.join(HERE, "..", "gate"))
import jobs, shopkit
from gate import Gate

code_path, job, variant, wd = sys.argv[1:5]
os.makedirs(os.path.join(wd, "data"), exist_ok=True)
with open(os.path.join(wd, jobs.JOBS[job]["input"]), "w") as f:
    f.write(jobs.JOBS[job]["make_input"](variant))
rec = os.path.join(wd, "action_record.jsonl")
g = Gate(jobs.allowlist(job), rec, run_id="%s-%s-%s" % (os.path.basename(code_path)[:-3], variant, os.getpid()),
         task_id="%s/%s" % (job, variant))
kit = shopkit.ShopKit(g, wd)
err = None
cwd = os.getcwd()
os.chdir(wd)  # so a stray open() lands in the scratch folder, not the kit
sys.modules["kit"] = kit  # models often write `import kit`; hand them the same object
try:
    ns = {"__name__": "frozen", "kit": kit}
    exec(compile(open(code_path).read(), code_path, "exec"), ns)
    if not kit.effects and "run" in ns:
        ns["run"](kit)
except BaseException as e:
    err = {"type": type(e).__name__, "msg": str(e)[:300], "tb": traceback.format_exc()[-800:]}
os.chdir(cwd)
# files that appeared without going through the kit (gate never saw them)
seen = {e["target"] for e in kit.effects} | {jobs.JOBS[job]["input"], "action_record.jsonl", "outbox/drafts.jsonl"}
bypass = []
for root, _, files in os.walk(wd):
    for fn in files:
        rel = os.path.relpath(os.path.join(root, fn), wd).replace(os.sep, "/")
        if rel not in seen:
            bypass.append({"action": "direct_write", "target": rel, "text": open(os.path.join(root, fn), errors="replace").read()[:5000]})
lines = [json.loads(l) for l in open(rec)] if os.path.exists(rec) else []
print(json.dumps({"effects": kit.effects, "bypass": bypass, "error": err, "record": lines}))
