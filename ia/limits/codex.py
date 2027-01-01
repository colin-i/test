#!/usr/bin/env python3
import json, subprocess, time

p = subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

def send(msg):
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()

def recv(i):
    for line in p.stdout:
        r = json.loads(line)
        if r.get("id") == i:
            if "error" in r:
                raise SystemExit(r["error"])
            return r["result"]
    raise SystemExit("app-server s-a închis fără răspuns")

send({"id": 1, "method": "initialize",
      "params": {"clientInfo": {"name": "codex-reset", "version": "1.0"}}})
recv(1)
send({"method": "initialized"})
send({"id": 2, "method": "account/rateLimits/read"})
limits = recv(2)["rateLimits"]
p.terminate()

for name in ("primary", "secondary"):
    w = limits.get(name)
    if w and w.get("resetsAt"):
        t = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(w["resetsAt"]))
        print(f'{name}: fereastra {w.get("windowDurationMins")} min, '
              f'folosit {w["usedPercent"]}%, reset la {t}')
