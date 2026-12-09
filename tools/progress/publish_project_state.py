"""Central project reporting only; no application or test execution."""
import base64
import datetime as dt
import json
import os
import re
import urllib.parse
from publish_owner_inbox import API, WEB, REPO, FENCE, api, timestamp, reporting_sources

SHA = re.compile(r"^[0-9a-f]{40}$")
LEAF = re.compile(r"^P\d{2}-T\d{2}-L\d{2}$")
REF = re.compile(r"^integration/[A-Za-z0-9][A-Za-z0-9._/-]*$")
NOTE = re.compile(r"^" + re.escape(WEB) + r"issues/(\d+)#issuecomment-(\d+)$")
AUTHORIZED_WORKER_ROLES=("integration_foundation","progress_dashboard","acceptance_readiness")
REPORTING = {".github/workflows/owner-inbox.yml", "tools/progress/publish_owner_inbox.py",
             "tools/progress/publish_project_state.py", "tools/progress/tests/test_owner_inbox_publisher.py",
             "tools/progress/tests/test_project_state_publisher.py", "tools/progress/tests/test_reporting_sources.py",
             "tools/progress/tests/test_mission_team.py",
             "docs/progress/reporting-sources.json", "docs/progress/README.md", "docs/progress/REPORTING.md",
             "docs/progress/core.js", "docs/progress/index.html", "docs/progress/owner-inbox.js",
             "docs/progress/owner-view.js", "docs/progress/project-state.js", "docs/progress/report-records.js",
             "docs/progress/reporting-sources.js",
             "docs/progress/ui.js", "docs/progress/package.json", "docs/.nojekyll",
             "tools/progress/tests/core.test.mjs",
             "tools/progress/tests/owner-inbox.test.mjs", "tools/progress/tests/owner-view.test.mjs",
             "tools/progress/tests/project-state.test.mjs", "tools/progress/tests/reporting-sources.test.mjs",
             "tools/progress/tests/records.test.mjs",
             "tools/progress/tests/ui-contract.test.mjs"}
EXT = {".py", ".dart", ".js", ".mjs", ".ts", ".tsx", ".sql", ".java", ".kt", ".swift", ".go", ".rs", ".cpp", ".c", ".h"}
TEXT = EXT | {".md", ".json", ".yaml", ".yml", ".toml", ".ini", ".txt", ".html", ".css", ".arb", ".lock"}


def ms():
    return int(dt.datetime.now(dt.timezone.utc).timestamp()*1000)


def paged(path, token):
    sources = reporting_sources()
    allowed = {"/issues?state=all&per_page=100",
               f"/issues/{sources['registry_issue']}/comments?per_page=100",
               f"/issues/{sources['manager_issue']}/comments?per_page=100"}
    if path not in allowed:
        raise ValueError("Unapproved metadata endpoint")
    out = []
    for page in range(1, 21):
        data, link = api(API + path + "&page=" + str(page), token)
        if not isinstance(data, list):
            raise ValueError("Invalid page")
        out.extend(data)
        if not re.search(r'<[^>]+>;\s*rel="next"', link):
            return out
        if len(data) != 100:
            raise ValueError("Incomplete page")
    raise ValueError("Pagination cap reached")


def records(comments):
    rows = {}
    for c in comments:
        url = c.get("html_url", "")
        if c.get("user", {}).get("login") != "abedkilany" or not NOTE.fullmatch(url):
            continue
        for m in FENCE.finditer(c.get("body", "")):
            try:
                r = json.loads(m.group(1))
                if not isinstance(r, dict) or r.get("schema_version") != "1.0" or not isinstance(r.get("report_id"), str) or not isinstance(r.get("type"), str) or timestamp(r.get("timestamp_utc")) is None:
                    continue
                k = (r["type"], r["report_id"])
                if k not in rows or timestamp(r["timestamp_utc"]) >= timestamp(rows[k]["timestamp_utc"]):
                    rows[k] = {**r, "evidence": url}
            except (ValueError, TypeError):
                continue
    return list(rows.values())


def latest(rows, kind, key):
    out = {}
    for r in sorted((x for x in rows if x["type"] == kind), key=lambda x: timestamp(x["timestamp_utc"])):
        if isinstance(r.get(key), str):
            out[r[key]] = r
    return out


def worker_role(worker_id, roles):
    """Return the authorized stable role for a bare or exact /root/ ID."""
    if not isinstance(worker_id,str):
        return None
    role=worker_id[6:] if worker_id.startswith("/root/") else worker_id
    return role if role in roles else None


def unchanged(old, head, get):
    if not SHA.fullmatch(str(old)) or not SHA.fullmatch(str(head)):
        return False
    if old == head:
        return True
    c = get("/compare/" + old + "..." + head)
    files = c.get("files")
    return (c.get("status") in ("ahead", "identical") and c.get("behind_by") == 0
            and isinstance(files, list) and len(files) < 300
            and all(f.get("filename") in REPORTING and
                    (not f.get("previous_filename") or f["previous_filename"] in REPORTING) for f in files))


def valid_note(url, marker, leaf, sha, get):
    m = NOTE.fullmatch(str(url))
    if not m:
        return False
    note = get("/issues/comments/" + m[2])
    body = str(note.get("body", ""))
    has = lambda v: re.search(r"(?<![A-Za-z0-9])" + re.escape(v) + r"(?![A-Za-z0-9])", body)
    return (note.get("user", {}).get("login") == "abedkilany" and note.get("html_url") == url
            and note.get("issue_url") == API + "/issues/" + m[1] and marker in body
            and has(leaf) is not None and has(sha) is not None)


def reconcile(scope, rows, get):
    leaves = {l["id"]: l for p in scope["phases"] for l in p["leaves"]}
    if (scope.get("status") != "approved" or scope.get("approval", {}).get("state") != "approved"
        or len(leaves) != sum(len(p["leaves"]) for p in scope["phases"])
        or any(not LEAF.fullmatch(k) or type(v["points"]) is not int or v["points"] <= 0 for k,v in leaves.items())
        or sum(v["points"] for v in leaves.values()) != scope["denominator_points"]
        or any(p["points"] != sum(l["points"] for l in p["leaves"]) for p in scope["phases"])):
        raise ValueError("Invalid approved scope")
    ev, warnings = {}, []
    for r in scope.get("legacy_mapping", []):
        l = leaves.get(r.get("leaf_id"))
        if l and r.get("points") == l["points"] and r.get("reviewed_implementation") is True and SHA.fullmatch(str(r.get("integration_sha"))) and NOTE.fullmatch(str(r.get("evidence"))):
            ev[l["id"]] = {**r, "test_authoring": "not_applicable" if r.get("tests_applicable") is False else "unknown"}
    for leaf, r in latest(rows, "delivery", "leaf_id").items():
        old, ref, number = r.get("integration_sha"), r.get("integration_ref"), r.get("pr_number")
        if (leaf not in leaves or r.get("scope_id") != scope["scope_id"] or r.get("status") != "implemented"
            or r.get("test_authoring") not in ("reviewed", "not_applicable") or type(number) is not int or number < 1
            or not SHA.fullmatch(str(old)) or not SHA.fullmatch(str(r.get("head_sha")))
            or not REF.fullmatch(str(ref)) or ".." in ref or "//" in ref):
            continue
        if not NOTE.fullmatch(str(r.get("evidence"))):
            warnings.append("Delivery evidence not verified: " + leaf)
            continue
        matches = [m for m in rows if m.get("type") == "manager_review" and m.get("status") == "reviewed"
                   and m.get("leaf_id") == leaf and m.get("scope_id") == scope["scope_id"]
                   and m.get("integration_sha") == old and m.get("integration_ref") == ref
                   and m.get("manager_review_evidence") == r.get("manager_review_evidence")]
        if not matches or r.get("manager_review_status") != "reviewed" or not valid_note(r.get("manager_review_evidence"), "MANAGER REVIEW: REVIEWED", leaf, old, get):
            warnings.append("Review evidence not verified: " + leaf)
            continue
        pr = get("/pulls/" + str(number))
        h = pr.get("head", {})
        if pr.get("base", {}).get("ref") != "main" or (h.get("repo") or {}).get("full_name") != REPO:
            warnings.append("Pull request identity mismatch: " + leaf)
            continue
        head = h.get("sha")
        if pr.get("state") == "open" and h.get("ref") == ref and r["head_sha"] == old:
            actual = get("/branches/" + urllib.parse.quote(ref, safe="")).get("commit", {}).get("sha")
            valid = head == actual and unchanged(old, head, get)
        elif pr.get("merged") is True:
            valid = (pr.get("merge_commit_sha") == old and head == r["head_sha"]) or (
                r["head_sha"] == old and unchanged(old, head, get))
        else:
            valid = False
        if not valid:
            warnings.append("Changed or unverified integration: " + leaf)
            continue
        accepted = any(a.get("type") == "acceptance" and a.get("scope_id") == scope["scope_id"]
                       and a.get("leaf_id") == leaf and a.get("status") == "accepted"
                       and a.get("integration_sha") == old and valid_note(a.get("lead_evidence"), "LEAD ACCEPTANCE", leaf, old, get) for a in rows)
        ev[leaf] = {"leaf_id": leaf, "points": leaves[leaf]["points"], "accepted": accepted,
                    "verified": True, "manager_review_verified": True, "integration_sha": old,
                    "current_head": head, "evidence": r["evidence"], "status": "implemented",
                    "test_authoring": r["test_authoring"], "execution_status": r.get("execution_status", "UNKNOWN")}
    total = lambda items, cond: sum(l["points"] for l in items if cond(ev.get(l["id"])))
    ls = list(leaves.values())
    return {"scopeId": scope["scope_id"], "total": scope["denominator_points"], "leafCount": len(ls),
            "implemented": total(ls, bool), "accepted": total(ls, lambda r: bool(r and r.get("accepted"))),
            "testReviewed": total(ls, lambda r: bool(r and r.get("test_authoring") == "reviewed")),
            "testApplicable": sum(l["points"] for l in ls if l.get("tests_required") is True or ev.get(l["id"], {}).get("test_authoring") == "reviewed"),
            "testApplicabilityUnknown": sum(1 for l in ls if l.get("tests_required") is None and l["id"] not in ev),
            "evidence": list(ev.values()),
            "phases": [{"id":p["id"],"name":p["name"],"total":p["points"],"leaves":len(p["leaves"]),
                        "implemented":total(p["leaves"],bool),"accepted":total(p["leaves"],lambda r:bool(r and r.get("accepted")))} for p in scope["phases"]]}, warnings


def inventory(sha, get, prior=None):
    if prior and prior.get("sha") == sha and prior.get("complete"):
        return prior
    tree = get("/git/trees/" + sha + "?recursive=1")
    if tree.get("truncated") or not isinstance(tree.get("tree"), list):
        raise ValueError("Truncated inventory")
    blobs = [x for x in tree["tree"] if x.get("type") == "blob"]
    counts = dict.fromkeys(("source","test","documentation","generated","vendor","other"),0)
    out = {"sha":sha,"trackedFiles":len(blobs),"trackedBytes":sum(x.get("size",0) for x in blobs),
           "classification":counts,"physical":0,"sourceLines":0,"functions":0,"classes":0,"endpoints":0,
           "tests":0,"complete":True,"observedAt":ms(),"unsupportedSource":0}
    sampled = 0
    for b in blobs:
        path = b["path"]
        ext = os.path.splitext(path)[1].lower()
        parts = path.lower().split("/")
        if any(x in parts for x in ("vendor","node_modules",".dart_tool","build")):
            kind = "vendor"
        elif "generated" in parts or re.search(r"\.(g|freezed)\.dart$",path):
            kind = "generated"
        elif ext in EXT and (any(x in parts for x in ("test","tests","__tests__")) or re.search(r"(^|/)(test_.*\.py|.*(?:_test|\.test|\.spec)\.[^.]+)$",path)):
            kind = "test"
        elif ext in EXT:
            kind = "source"
        elif ext == ".md":
            kind = "documentation"
        else:
            kind = "other"
        counts[kind] += 1
        if ext not in TEXT and path.rsplit("/",1)[-1] not in (".gitignore",".dockerignore","Dockerfile"):
            continue
        if kind == "vendor" or b.get("size",0)>200000 or sampled>=150:
            out["complete"]=False
            continue
        blob=get("/git/blobs/"+b["sha"])
        text=base64.b64decode(blob["content"]).decode("utf-8",errors="replace")
        sampled+=1
        out["physical"]+=len(text.splitlines())
        if kind=="source":
            out["sourceLines"]+=sum(1 for l in text.splitlines() if l.strip() and not l.lstrip().startswith(("#","//","/*","*")))
            out["functions"]+=len(re.findall(r"(?m)^\s*(?:async\s+)?def\s+\w+\s*\(|\bfunction\s+\w+\s*\(|(?m:^\s*(?:Future(?:<[^>]+>)?|void|int|String|bool|Widget|double)\s+\w+\s*\()",text))
            out["classes"]+=len(re.findall(r"(?m)^\s*(?:(?:abstract|final|sealed)\s+)?class\s+\w+",text))
            if ext==".py":
                out["endpoints"]+=len(re.findall(r"(?m)^\s*@\w+\.(?:get|post|put|patch|delete|head|options)\s*\(",text))
            if ext not in (".py",".dart",".js",".mjs",".ts",".tsx"):
                out["unsupportedSource"]+=1
                out["complete"]=False
        if kind=="test":
            out["tests"]+=len(re.findall(r"(?m)^\s*(?:async\s+)?def\s+test_\w+\s*\(|\b(?:test|testWidgets|it)\s*\(\s*['\"]",text))
    return out


def mission_state(rows, now):
    """Explicit mission activation governs the active roster; older clouds are history."""
    checkpoints=sorted((r for r in rows if r.get("type")=="manager_checkpoint"
                        and timestamp(r.get("timestamp_utc"))*1000<=now),
                       key=lambda r:timestamp(r["timestamp_utc"]))
    current=None
    for r in checkpoints:
        name=r.get("mission") or r.get("scope_id")
        if isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",name) and name!="DASHBOARD-DEV-v1":
            if not current or current["id"]!=name:
                current={"id":name,"activated_at":r["timestamp_utc"],"checkpoint":r,
                         "authorized_worker_roles":[],"authorized_worker_roster_present":False}
            else:
                current["checkpoint"]=r
            roles=r.get("authorized_worker_roles")
            if "authorized_worker_roles" in r:
                current["authorized_worker_roster_present"]=True
                if (isinstance(roles,list) and len(roles)==len(AUTHORIZED_WORKER_ROLES)
                        and all(isinstance(role,str) for role in roles)
                        and set(roles)==set(AUTHORIZED_WORKER_ROLES)):
                    current["authorized_worker_roles"]=list(AUTHORIZED_WORKER_ROLES)
        elif current and timestamp(r["timestamp_utc"])>=timestamp(current["activated_at"]):
            current["checkpoint"]=r
    if not current:
        return None
    scoped=[r for r in rows if r.get("type")=="worker" and r.get("scope_id")==current["id"]
            and timestamp(r["timestamp_utc"])>=timestamp(current["activated_at"])
            and timestamp(r["timestamp_utc"])*1000<=now]
    # Task totals describe recorded assignments, not a fixed completion denominator.
    task_rows=scoped
    if current.get("authorized_worker_roster_present"):
        roles=set(current.get("authorized_worker_roles",[]))
        task_rows=[{**r,"worker_id":role} for r in scoped
                   if (role:=worker_role(r.get("worker_id"),roles)) is not None]
    assignments=latest(task_rows,"worker","task_id")
    reported_assignments=assignments.copy()
    resolutions=cp_resolutions(current.get("checkpoint"))
    for task_id,resolution in resolutions.items():
        if task_id in assignments:
            assignments[task_id]={**assignments[task_id],"reported_status":assignments[task_id].get("status"),
                                  "status":resolution["status"],"resolution_evidence":resolution["evidence"]}
    terminal={"delivered","reviewed","completed"}
    cp=current.pop("checkpoint")
    current.update({"checkpoint_status":cp.get("status","unknown"),"at":cp["timestamp_utc"],
                    "evidence":cp.get("evidence"),"registered":len(assignments),
                    "delivered":sum(r.get("status") in terminal for r in assignments.values()),
                    "tasks":[{"id":r["task_id"],"status":r.get("status"),
                              "reported_status":r.get("reported_status",r.get("status")),
                              "worker_id":r.get("worker_id"),"at":r["timestamp_utc"],
                              "evidence":r.get("resolution_evidence") or r.get("evidence")}
                             for r in assignments.values()],
                    "reported_delivered":sum(r.get("status") in terminal for r in reported_assignments.values()),
                    "blockers":cp.get("blockers",[]) if isinstance(cp.get("blockers"),list) else [],
                    "integration_ref":cp.get("integration_ref"),"integration_sha":cp.get("integration_sha"),
                    "fresh":0<=now-int(timestamp(cp["timestamp_utc"])*1000)<=7200000})
    return current


def cp_resolutions(checkpoint):
    """Accept only explicit manager-authored, evidence-linked task resolutions."""
    if not isinstance(checkpoint,dict):
        return {}
    resolutions={}
    terminal={"delivered","reviewed","completed"}
    items=checkpoint.get("task_resolutions",[])
    if not isinstance(items,list):
        return resolutions
    for item in items:
        if (isinstance(item,dict) and isinstance(item.get("task_id"),str)
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",item["task_id"])
                and isinstance(item.get("status"),str) and item["status"] in terminal
                and isinstance(item.get("evidence"),str)
                and item["evidence"].startswith("https://github.com/abedkilany/Dashboard/")):
            resolutions[item["task_id"]]={"status":item["status"],"evidence":item["evidence"]}
    return resolutions


def team(rows, mission, progress, now, mission_id="W01", mission_leaf_ids=()):
    allowed={"scope_id","worker_id","task_id","status","timestamp_utc","assigned_at_utc","delivered_at_utc","evidence"}
    current=mission_state(rows,now)
    scoped=[r for r in rows if r.get("type")=="worker" and timestamp(r["timestamp_utc"])<=now/1000
            and (not current or (r.get("scope_id")==current["id"]
                                 and timestamp(r["timestamp_utc"])>=timestamp(current["activated_at"]))) ]
    roles=current.get("authorized_worker_roles",[]) if current else []
    if current and current.get("authorized_worker_roster_present"):
        # The checkpoint roster is the authority. Collapse path-prefixed aliases
        # to their exact stable role ID; never choose a subset by row order.
        by_role={}
        role_set=set(roles)
        for row in scoped:
            if row.get("type")!="worker" or not isinstance(row.get("worker_id"),str):
                continue
            canonical=worker_role(row.get("worker_id"),role_set)
            if canonical is None:
                continue
            prior=by_role.get(canonical)
            if prior is None or timestamp(row["timestamp_utc"])>=timestamp(prior["timestamp_utc"]):
                by_role[canonical]=row
        workers=[({**{k:v for k,v in by_role[role].items() if k in allowed},"worker_id":role}
                  if role in by_role else {"scope_id":current["id"],"worker_id":role,"status":"unreported"})
                 for role in roles]
    else:
        workers=[{k:v for k,v in r.items() if k in allowed} for r in latest(scoped,"worker","worker_id").values()]
    events=[{k:v for k,v in r.items() if k in allowed} for r in rows
            if r.get("type")=="worker" and timestamp(r["timestamp_utc"])<=now/1000]
    cp=None
    for c in sorted(mission,key=lambda x:x.get("created_at","")):
        if c.get("user",{}).get("login")!="abedkilany":
            continue
        body=c.get("body","")
        at=timestamp(c.get("created_at"))
        if at is None or at*1000>now:
            continue
        m=re.search(r"(?im)^\s*(?:[-*]\s*)?\*{0,2}Manager active\*{0,2}:\*{0,2}\s*\x60?(none|clear|P\d{2}-T\d{2}-L\d{2})\x60?\s*$",body)
        if m and re.search(r"(?im)^#{1,4}\s+"+re.escape(mission_id)+r"\s+manager checkpoint\b",body):
            value=m[1]
            cp={"task_id":None if value.lower() in ("none","clear") else value,
                "status":"cleared" if value.lower() in ("none","clear") else "active","at":int(at*1000),"url":c["html_url"]}
        elif ("MANAGER REVIEW: REVIEWED" in body and re.search(r"(?i)(?:authoritative|final)\s+"+re.escape(mission_id)+r"\s+(?:final\s+|review\s+)?snapshot",body)
              and all(leaf in body for leaf in mission_leaf_ids)
              and all(any(e.get("leaf_id")==leaf for e in progress.get("evidence",[])) for leaf in mission_leaf_ids)
              and len(workers)==3 and all(w["status"] in ("delivered","reviewed") for w in workers)):
            cp={"task_id":None,"status":"cleared","at":int(at*1000),"url":c["html_url"]}
    if current:
        terminal={"completed","cleared","delivered","awaiting_lead_review","ready_for_lead_review",
                  "final_delivery","final_delivered","integrated_pending_review","integrated_pending_final_review"}
        status=current["checkpoint_status"]
        cp={"task_id":current["id"] if status not in terminal else None,
            "status":"cleared" if status in terminal else "active" if current["fresh"] else "expired",
            "at":int(timestamp(current["at"])*1000),"url":current["evidence"]}
        if status in ("blocked","paused"):
            cp["status"]=status
    if cp and cp["status"]=="active" and now-cp["at"]>7200000:
        cp={**cp,"task_id":None,"status":"expired"}
    return workers,events,{"managerCheckpoint":cp,"currentTaskId":cp["task_id"] if cp and cp["status"]=="active" else None,"mission":current}


def queue(scope, progress, workers, activity, now):
    ev={r["leaf_id"]:r for r in progress["evidence"]}
    tasks,counts=[],dict.fromkeys(("accepted","implemented","reviewed","delivered","blocked","ready","in_progress","planned","stale"),0)
    for p in scope["phases"]:
        for l in p["leaves"]:
            ident=l["id"]
            w=max((w for w in workers if w.get("task_id")==ident),key=lambda x:timestamp(x["timestamp_utc"]),default=None)
            age=now-int(timestamp(w["timestamp_utc"])*1000) if w else None
            fresh=bool(w and 0<=age<=7200000)
            unmet=[d for d in l.get("depends_on",[]) if d not in ev]
            if ident in ev:
                status="accepted" if ev[ident].get("accepted") else "implemented"
            elif fresh and w.get("status")=="blocked":
                status="blocked"
            elif fresh and w.get("status") in ("assigned","in_progress") or activity.get("currentTaskId")==ident:
                status="blocked" if unmet else "in_progress"
            elif fresh and w.get("status") in ("reviewed","delivered"):
                status="delivered"
            elif unmet or p["id"]!="P01":
                status="planned"
            elif w and not fresh:
                status="stale"
            else:
                status="ready"
            counts[status]+=1
            tasks.append({"id":ident,"phase_id":p["id"],"phase_name":p["name"],"points":l["points"],"status":status,
                          "worker_ids":[w["worker_id"]] if w else [],"worker_stale":bool(w and not fresh and w.get("status") in ("assigned","in_progress")),
                          "report_time":w.get("timestamp_utc") if w else None,"report_url":w.get("evidence") if w else ev.get(ident,{}).get("evidence"),"unmet_dependencies":unmet})
    return {"scope_id":scope["scope_id"],"tasks":tasks,"counts":counts,"manager_task_id":activity.get("currentTaskId")}


def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":
        raise RuntimeError("Trusted main only")
    token=os.environ["GITHUB_TOKEN"]
    sources=reporting_sources()
    cache={}
    def get(path):
        if path not in cache:
            cache[path]=api(API+path,token)[0]
        return cache[path]
    endpoint="/contents/project-state.json"
    target=get(endpoint+"?ref="+urllib.parse.quote(sources["report_branch"],safe=""))
    previous=json.loads(base64.b64decode(target["content"]))
    main_sha=get("/branches/main")["commit"]["sha"]
    scope=json.loads(base64.b64decode(get("/contents/docs/roadmap/scope-v1.json?ref="+main_sha)["content"]))
    issues=paged("/issues?state=all&per_page=100",token)
    comments=paged(f"/issues/{sources['registry_issue']}/comments?per_page=100",token)
    mission=paged(f"/issues/{sources['manager_issue']}/comments?per_page=100",token)
    rows=records(comments)
    progress,warnings=reconcile(scope,rows,get)
    reconciliation_pending=bool(warnings)
    now=ms()
    old=(previous.get("state") or {}).get("telemetry",{})
    progress_at=now
    # A genuine product change requires renewed review; preserve a clearly dated prior total.
    if warnings and old.get("progress",{}).get("scopeId")==progress["scopeId"] and old.get("progress",{}).get("implemented",0)>progress["implemented"]:
        progress=old["progress"]
        progress_at=old.get("timestamps",{}).get("progress",0)
        warnings.append("Prior progress retained; current integration requires renewed review")
    workers,events,activity=team(rows,mission,progress,now,sources["mission_id"],sources["mission_leaf_ids"])
    def clean(kind,key,fields):
        return [{k:v for k,v in r.items() if k in fields} for r in latest(rows,kind,key).values()]
    registry={"workers":workers,"workerEvents":events,
              "sdk":clean("sdk","tool",{"tool","installed","availability","latest_reported","timestamp_utc","evidence"}),
              "debts":clean("debt","debt_id",{"debt_id","summary","status","evidence","timestamp_utc"}),
              "incidents":clean("incident","incident_id",{"incident_id","summary","status","evidence","timestamp_utc"}),
              "runReports":sum(r["type"]=="test_run" for r in rows),"verifiedExecuted":None,"verifiedPassed":None,"verifiedFailed":None}
    inv={}
    for key,ref in (("main",main_sha),("preview",get(f"/pulls/{sources['preview_pr']}")["head"]["sha"]),("integration",get(f"/pulls/{sources['integration_pr']}")["head"]["sha"])):
        try:
            inv[key]=inventory(ref,get,old.get(key))
        except Exception:
            inv[key]=old.get(key)
            warnings.append(key+": inventory unavailable")
    parent_issues=[i for i in issues if not i.get("pull_request") and re.match(r"^P\d{2}-T\d{2}(?:\s|$)",i.get("title",""))]
    rs=[]
    for l in scope["phases"][0]["leaves"]:
        ident=l["id"][:7]
        issue=next((i for i in parent_issues if i["title"].startswith(ident+" ")),None)
        rs.append({"id":ident,"name":l["result"],"status":"Closed completed" if issue and issue.get("state_reason")=="completed" else "Open" if issue else "Not scheduled","url":issue.get("html_url") if issue else None})
    summary={"rows":rs,"total":len(rs),"completed":sum(x["status"]=="Closed completed" for x in rs),"active":None,"decisions":[],
             "openIssues":sum(i["state"]=="open" and not i.get("pull_request") for i in issues),"openPRs":sum(i["state"]=="open" and bool(i.get("pull_request")) for i in issues)}
    mi=inv.get("main") or {}
    telemetry={"progress":progress,"queue":queue(scope,progress,workers,activity,now),"registry":registry,"activity":activity,**inv,
               "observedAt":now,"progressReconciliationPending":reconciliation_pending,"timestamps":{"scope":now,"progress":progress_at,"records":now,"activity":now,**{k:v["observedAt"] for k,v in inv.items() if v}},
               "errors":warnings}
    sdk=next((r for r in registry["sdk"] if r.get("tool","").lower()=="flutter"),None)
    if sdk and sdk.get("latest_reported"):
        telemetry["flutterRelease"]={"flutter":sdk["latest_reported"],"observedAt":int(timestamp(sdk["timestamp_utc"])*1000)}
        telemetry["timestamps"]["flutterRelease"]=telemetry["flutterRelease"]["observedAt"]
    elif old.get("flutterRelease"):
        telemetry["flutterRelease"]=old["flutterRelease"]
    state={"sha":main_sha,"summary":summary,"inventory":{"files":mi.get("trackedFiles"),"bytes":mi.get("trackedBytes"),
           "sourceFiles":mi.get("classification",{}).get("source"),"testFiles":mi.get("classification",{}).get("test"),"textLines":mi.get("physical"),"byType":{}},
           "reports":{"slots":[None,None,None],"manager":None,"delivered":False},"fetchedAt":now,
           "times":{"issues":now,"reports":now,"inventory":mi.get("observedAt")},"errors":[],"source":"Central GitHub report","telemetry":telemetry}
    snapshot={"schema_version":1,"complete":True,"generated_at":dt.datetime.now(dt.timezone.utc).isoformat(),"state":state}
    payload={"message":"Refresh project progress metadata [reporting only]","branch":sources["report_branch"],"sha":target["sha"],
             "content":base64.b64encode((json.dumps(snapshot,ensure_ascii=False,separators=(",",":"))+"\n").encode()).decode()}
    api(API+endpoint,token,"PUT",payload)
    print(f"Published reviewed progress: {progress['implemented']}/{progress['total']}; {len(workers)} worker reports; {len(warnings)} notices.")


if __name__=="__main__":
    main()
