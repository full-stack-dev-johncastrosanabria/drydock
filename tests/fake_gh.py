#!/usr/bin/env python3
# Fake de `gh` para los tests de T6C. Estado en $FAKE_GH_DIR: pr.json, checks, calls.log.
import json, os, subprocess, sys
from pathlib import Path

state = Path(os.environ["FAKE_GH_DIR"])
args = sys.argv[1:]
with (state / "calls.log").open("a") as log:
    log.write(" ".join(args) + "\n")

if args[:2] == ["pr", "view"]:
    sys.stdout.write((state / "pr.json").read_text())
    sys.exit(0)

if args[:2] == ["pr", "checks"]:
    verify = lambda bucket: {"name": "verify", "bucket": bucket, "workflow": "verify"}
    kind = (state / "checks").read_text().strip()
    if kind == "none":
        sys.stderr.write("no checks reported on the 'block/B01' branch\n")
        sys.exit(1)
    table = {
        "pass": ([verify("pass")], 0),
        "fail": ([verify("fail")], 1),
        "pending": ([verify("pending")], 0),
        "impostor": ([{"name": "verify", "bucket": "pass", "workflow": ""}], 0),   # un check de app que solo se llama verify
        "other": ([{"name": "lint", "bucket": "pass", "workflow": "lint"}], 0),
        "skipped": ([verify("pass"), {"name": "lint", "bucket": "skipping", "workflow": "lint"}], 0),
    }
    checks, code = table[kind]
    print(json.dumps(checks))
    sys.exit(code)

if args[:2] == ["api", "graphql"]:                       # hilos de revisión: $FAKE_GH_DIR/threads, una lista de isResolved
    path = state / "threads"
    resolved = json.loads(path.read_text()) if path.exists() else []
    threads = {"nodes": [{"isResolved": r} for r in resolved], "pageInfo": {"hasNextPage": False}}
    print(json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": threads}}}}))
    sys.exit(0)

if args[:2] == ["pr", "merge"]:
    pr = json.loads((state / "pr.json").read_text())
    sha = args[args.index("--match-head-commit") + 1]
    if sha != pr["headRefOid"]:
        sys.stderr.write("head commit mismatch\n")
        sys.exit(1)
    def git(*a):
        return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout.strip()
    branch = pr["headRefName"]
    git("switch", "-q", "main")
    git("merge", "-q", "--squash", branch)
    git("commit", "-q", "-m", "%s (#%s)" % (branch, pr["number"]))
    git("branch", "-q", "-D", branch)
    pr.update(state="MERGED", mergeCommit={"oid": git("rev-parse", "HEAD")})
    (state / "pr.json").write_text(json.dumps(pr))
    sys.exit(0)

sys.stderr.write("fake gh: unsupported %s\n" % " ".join(args))
sys.exit(2)
