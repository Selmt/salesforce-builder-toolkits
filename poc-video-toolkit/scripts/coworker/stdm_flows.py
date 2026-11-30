"""Learn how users really use an agent from Agentforce Session Tracing in Data 360 (read-only).

Usage:
  ORG=<sf alias> AGENT=<agent API name> OUT=/tmp/<name>.json python3 stdm_flows.py [pull|analyse]

`pull` exports sessions, participants, turns, messages and action steps through /ssot/query-sql
(via `sf api request rest`, which refreshes the session). `analyse` prints flows per session, the
most common next step after each action, rep-day patterns and sample first messages per topic.
Keep the export outside any repository; it holds user and customer text.
"""
import collections as C
import json
import os
import random
import re
import subprocess
import sys

ORG, AGENT, OUT = os.environ.get("ORG"), os.environ.get("AGENT"), os.environ.get("OUT", "/tmp/stdm_export.json")


def call(path, body=None):
    cmd = ["sf", "api", "request", "rest", path, "-o", ORG]
    if body is not None:
        open("/tmp/_stdm_body.json", "w").write(json.dumps(body))
        cmd += ["--method", "POST", "--body", "@/tmp/_stdm_body.json"]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    return json.loads(out[out.index("{"):])


def sql(q):
    r = call("/services/data/v66.0/ssot/query-sql", {"sql": q})
    cols, rows = [m["name"] for m in r["metadata"]], list(r["data"])
    qid, total = r["status"]["queryId"], r["status"]["rowCount"]
    while len(rows) < total:
        rr = call(f"/services/data/v66.0/ssot/query-sql/{qid}/rows?offset={len(rows)}&rowLimit=10000")
        if not rr.get("data"):
            break
        rows += rr["data"]
    return [dict(zip(cols, x)) for x in rows]


def pull():
    s = f"(SELECT DISTINCT ssot__AiAgentSessionId__c FROM ssot__AiAgentSessionParticipant__dlm WHERE ssot__AiAgentApiName__c='{AGENT}')"
    out = {
        "sessions": sql(f"SELECT ssot__Id__c id, ssot__StartTimestamp__c st, ssot__AiAgentChannelType__c ch FROM ssot__AiAgentSession__dlm WHERE ssot__Id__c IN {s}"),
        "users": sql(f"SELECT ssot__AiAgentSessionId__c sid, ssot__ParticipantId__c pid FROM ssot__AiAgentSessionParticipant__dlm WHERE ssot__AiAgentSessionId__c IN {s} AND ssot__ParticipantId__c LIKE '005%'"),
        "turns": sql(f"SELECT ssot__Id__c id, ssot__AiAgentSessionId__c sid, ssot__TopicApiName__c topic, ssot__StartTimestamp__c st FROM ssot__AiAgentInteraction__dlm WHERE ssot__AiAgentSessionId__c IN {s}"),
        "msgs": sql("SELECT m.ssot__AiAgentInteractionId__c iid, m.ssot__AiAgentInteractionMessageType__c t, m.ssot__ContentText__c txt "
                    "FROM ssot__AiAgentInteractionMessage__dlm m JOIN ssot__AiAgentInteraction__dlm i ON m.ssot__AiAgentInteractionId__c=i.ssot__Id__c "
                    f"WHERE i.ssot__AiAgentSessionId__c IN {s}"),
        "steps": sql("SELECT s.ssot__AiAgentInteractionId__c iid, s.ssot__AiAgentInteractionStepType__c t, s.ssot__Name__c n, s.ssot__ErrorMessageText__c e "
                     "FROM ssot__AiAgentInteractionStep__dlm s JOIN ssot__AiAgentInteraction__dlm i ON s.ssot__AiAgentInteractionId__c=i.ssot__Id__c "
                     f"WHERE i.ssot__AiAgentSessionId__c IN {s} AND s.ssot__AiAgentInteractionStepType__c IN ('ACTION_STEP','TOPIC_STEP')"),
    }
    json.dump(out, open(OUT, "w"))
    print({k: len(v) for k, v in out.items()}, "->", OUT)


def analyse():
    d = json.load(open(OUT))
    tt = {t["id"]: t for t in d["turns"]}
    seq = C.defaultdict(list)
    for x in sorted(d["steps"], key=lambda x: tt.get(x["iid"], {}).get("st") or ""):
        if x["t"] == "ACTION_STEP" and x["iid"] in tt:
            s = tt[x["iid"]]["sid"]
            if not seq[s] or seq[s][-1] != x["n"]:
                seq[s].append(x["n"])
    print("sessions with actions:", len(seq))
    for f, n in C.Counter(" > ".join(v) for v in seq.values()).most_common(25):
        print(f"{n:5d}  {f}")
    nxt = C.defaultdict(C.Counter)
    for v in seq.values():
        for a, b in zip(v, v[1:]):
            nxt[a][b] += 1
    print("\nmost common next step:")
    for a, c in sorted(nxt.items(), key=lambda kv: -sum(kv[1].values()))[:10]:
        print(f"  {a}: {c.most_common(5)}")
    errs = C.Counter(x["n"] for x in d["steps"] if x["t"] == "ACTION_STEP" and x["e"] not in (None, "", "None", "NOT_SET"))
    print("\naction errors:", errs.most_common(10))
    st = {s["id"]: s["st"] for s in d["sessions"]}
    usr = {}
    for r in d["users"]:
        usr.setdefault(r["sid"], r["pid"][:15])
    day = C.defaultdict(list)
    for s, v in seq.items():
        if s in usr and st.get(s):
            day[(usr[s], st[s][:10])].append((st[s], "+".join(sorted(set(v)))))
    print("\nrep-day patterns:")
    for p, n in C.Counter(" | ".join(x[1] for x in sorted(v)) for v in day.values() if len(v) > 1).most_common(10):
        print(f"{n:5d}  {p}")
    by = C.defaultdict(list)
    for m in d["msgs"]:
        if m["t"] == "Input" and m["iid"] in tt and m["txt"]:
            by[re.sub(r"_16j\w+$", "", tt[m["iid"]]["topic"] or "")].append(m["txt"].strip().replace("\n", " "))
    random.seed(7)
    print("\nsample user messages per topic:")
    for k, v in sorted(by.items(), key=lambda x: -len(x[1]))[:8]:
        print(f"### {k} ({len(v)})")
        for x in random.sample(v, min(10, len(v))):
            print("  -", x[:160])


if __name__ == "__main__":
    {"pull": pull, "analyse": analyse}[sys.argv[1] if len(sys.argv) > 1 else "analyse"]()
