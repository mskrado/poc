import os, sys, tempfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

AL = {"agent": "course-sync", "credential": "svc-course-sync", "version": 4, "default": "deny",
      "actions": [
          {"id": "read", "tool": "sql", "method": "GET", "target": "lms/submissions/*"},
          {"id": "write", "tool": "sql", "method": "POST", "target": "lms/submissions/*"}]}


def al(agent="course-sync"):
    import copy
    d = copy.deepcopy(AL)
    d["agent"], d["credential"] = agent, "svc-" + agent
    return d


def tmpdir():
    return tempfile.mkdtemp()
