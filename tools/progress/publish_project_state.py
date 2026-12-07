"""Central project reporting only; no application or test execution."""
import base64
import datetime as dt
import json
import os
import re
import urllib.parse
import urllib.request
import hashlib
import io
import zipfile
from publish_owner_inbox import API, WEB, REPO, BRANCH, FENCE, api, timestamp, main as publish_inbox

SHA = re.compile(r"^[0-9a-f]{40}$")
LEAF = re.compile(r"^P\d{2}-T\d{2}-L\d{2}$")
REF = re.compile(r"^integration/[A-Za-z0-9][A-Za-z0-9._/-]*$")
NOTE = re.compile(r"^" + re.escape(WEB) + r"issues/(\d+)#issuecomment-(\d+)$")
REPORTING = {".github/workflows/owner-inbox.yml", "tools/progress/publish_owner_inbox.py",
             "tools/progress/publish_project_state.py", "tools/progress/tests/test_owner_inbox_publisher.py",
             "tools/progress/reporting-config.json", "tools/progress/tests/test_project_state_publisher.py",
             "tools/progress/tests/test_mission_team.py", "tools/progress/tests/owner-status.test.mjs",
             "docs/.nojekyll", "docs/progress/core.js", "docs/progress/index.html",
             "docs/progress/owner-inbox.js", "docs/progress/owner-view.js", "docs/progress/package.json",
             "docs/progress/project-state.js", "docs/progress/report-records.js", "docs/progress/telemetry.js",
             "docs/progress/ui.js"}
EXT = {".py", ".dart", ".js", ".mjs", ".ts", ".tsx", ".sql", ".java", ".kt", ".swift", ".go", ".rs", ".cpp", ".c", ".h"}
TEXT = EXT | {".md", ".json", ".yaml", ".yml", ".toml", ".ini", ".txt", ".html", ".css", ".arb", ".lock"}


def ms():
    return int(dt.datetime.now(dt.timezone.utc).timestamp()*1000)


def paged(path, token, allowed_comment_issues=(10,)):
    allowed = {"/issues?state=all&per_page=100"} | {f"/issues/{n}/comments?per_page=100" for n in allowed_comment_issues}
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


def unchanged(old, head, get, checkpoint_path=None):
    if not SHA.fullmatch(str(old)) or not SHA.fullmatch(str(head)):
        return False
    if old == head:
        return True
    c = get("/compare/" + old + "..." + head)
    files = c.get("files")
    return (c.get("status") in ("ahead", "identical") and c.get("behind_by") == 0
            and isinstance(files, list) and len(files) < 300
            and all((f.get("filename") in REPORTING or f.get("filename")==checkpoint_path) and
                    (not f.get("previous_filename") or f["previous_filename"] in REPORTING) for f in files))


def valid_pr_base(base, head_repo, config, current_base_sha=None):
    """Accept main or an explicitly configured stacked base at its current tip."""
    ref = base.get("ref")
    repo = (base.get("repo") or {}).get("full_name")
    if repo != REPO or head_repo != REPO:
        return False
    if ref == "main":
        return True
    return (ref in config.get("stacked_pr_bases", [])
            and SHA.fullmatch(str(current_base_sha)) is not None
            and base.get("sha") == current_base_sha)


def valid_mission_integration_pr(pr, mission, config, current_head_sha, current_base_sha=None):
    """Validate one configured mission's integration PR against its live refs."""
    head = pr.get("head") or {}
    base = pr.get("base") or {}
    return (pr.get("number") == mission.get("integration_pr_number")
            and pr.get("state") == "open"
            and valid_pr_base(base, (head.get("repo") or {}).get("full_name"), config, current_base_sha)
            and base.get("ref") == mission.get("integration_base_ref")
            and head.get("ref") == mission.get("integration_ref")
            and (head.get("repo") or {}).get("full_name") == REPO
            and SHA.fullmatch(str(head.get("sha"))) is not None
            and head.get("sha") == current_head_sha)


def integration_key(mission):
    return "integration_" + re.sub(r"[^a-z0-9]+", "_", mission["id"].lower()).strip("_")


def valid_reporting_config(config):
    if not isinstance(config,dict):
        return False
    missions=config.get("mission_history")
    ids=[m.get("id") for m in missions if isinstance(m,dict)] if isinstance(missions,list) else []
    return (config.get("schema_version")=="1.0" and config.get("repository")==REPO
            and config.get("report_registry_issue")==10 and config.get("scope_path")=="docs/roadmap/scope-v1.json"
            and isinstance(missions,list) and len(ids)==len(missions) and len(ids)==len(set(ids))
            and config.get("active_mission_id") in ids
            and all(isinstance(m.get("id"),str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",m["id"])
                    and type(m.get("parent_issue")) is int and m["parent_issue"]>0
                    and isinstance(m.get("active_phase_ids"),list)
                    and all(re.fullmatch(r"P\d{2}",str(p)) for p in m["active_phase_ids"])
                    and isinstance(m.get("report_scope_id"),str)
                    and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",m["report_scope_id"])
                    and isinstance(m.get("authorized_worker_roles"),list)
                    and len(m["authorized_worker_roles"])==3
                    and all(isinstance(role,str) for role in m["authorized_worker_roles"])
                    and len(set(m["authorized_worker_roles"]))==3
                    and all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",str(role)) for role in m["authorized_worker_roles"]) for m in missions)
            and isinstance(config.get("stacked_pr_bases"),list)
            and all(isinstance(b,str) and re.fullmatch(r"integration/[A-Za-z0-9][A-Za-z0-9._/-]*",b)
                    and ".." not in b and "//" not in b for b in config["stacked_pr_bases"])
            and all((m.get("integration_pr_number") is None or (type(m.get("integration_pr_number")) is int and m["integration_pr_number"] > 0))
                    and isinstance(m.get("integration_ref"), str) and REF.fullmatch(m["integration_ref"])
                    and isinstance(m.get("integration_base_ref"), str)
                    and (m["integration_base_ref"] == "main" or m["integration_base_ref"] in config.get("stacked_pr_bases", []))
                    for m in missions)
            and len({m["integration_pr_number"] for m in missions if m.get("integration_pr_number") is not None}) == sum(m.get("integration_pr_number") is not None for m in missions))


def resolve_mission_routes(config, rows, issues, scope, get, now):
    """Register new missions from trusted structured registry events, not code changes.

    A route can be active before its integration PR exists; it cannot earn
    delivery credit without a verified PR. Historical routes cannot take
    over the roster again. Only the existing repository-owner record parser
    may supply these events.
    """
    result = {**config, "mission_history": [dict(m) for m in config["mission_history"]],
              "stacked_pr_bases": list(config["stacked_pr_bases"])}
    known = {m["id"]: m for m in result["mission_history"]}
    valid_leaves = {l["id"] for p in scope["phases"] for l in p["leaves"]}
    issue_map = {i.get("number"): i for i in issues if not i.get("pull_request")}
    warnings = []
    def ordinal(value):
        match = re.fullmatch(r"W(\d{2})(?:-FINAL)?", str(value))
        return int(match[1]) if match else -1
    for event in sorted((r for r in rows if r["type"] == "mission_route"),
                        key=lambda r: timestamp(r["timestamp_utc"])):
        route = event.get("route")
        if timestamp(event["timestamp_utc"]) * 1000 > now:
            continue
        if not isinstance(route, dict):
            warnings.append("Invalid mission route record")
            continue
        ident = route.get("id")
        if not isinstance(ident, str) or not re.fullmatch(r"W\d{2}", ident):
            warnings.append("Invalid mission route identifier")
            continue
        if ident in known:
            continue
        previous = result["mission_history"][-1]
        issue_number = route.get("parent_issue")
        issue = issue_map.get(issue_number) if type(issue_number) is int else None
        head, base = route.get("integration_ref"), route.get("integration_base_ref")
        leaves = route.get("active_leaf_ids")
        phases = route.get("active_phase_ids")
        roles = route.get("authorized_worker_roles")
        if (ordinal(ident) != ordinal(previous["id"]) + 1
                or not issue or issue.get("user", {}).get("login") != "abedkilany"
                or not re.match(r"^" + ident + r"(?:\s|$)", issue.get("title", ""))
                or not isinstance(head, str) or not REF.fullmatch(head)
                or ".." in head or "//" in head or not head.startswith("integration/" + ident.lower() + "-")
                or base != previous["integration_ref"]
                or route.get("report_scope_id") != ident
                or roles != previous["authorized_worker_roles"]
                or not isinstance(leaves, list) or not leaves
                or any(not isinstance(x, str) or x not in valid_leaves for x in leaves)
                or len(set(leaves)) != len(leaves)
                or not isinstance(phases, list) or not phases
                or sorted(set(x[:3] for x in leaves)) != sorted(phases)
                or (phases[0] != "P" + ident[1:]
                    and not (ident == "W08" and phases == ["P09"]
                             and set(leaves) == {x for x in valid_leaves if x.startswith("P09-")}))):
            warnings.append("Rejected mission route: " + ident)
            continue
        candidate = {k: route[k] for k in ("id", "parent_issue", "active_phase_ids",
                     "active_leaf_ids", "report_scope_id", "authorized_worker_roles",
                     "integration_ref", "integration_base_ref")}
        candidate["integration_pr_number"] = None
        try:
            head_sha = get("/branches/" + urllib.parse.quote(head, safe=""))["commit"]["sha"]
            base_sha = get("/branches/" + urllib.parse.quote(base, safe=""))["commit"]["sha"]
            comparison = get("/compare/" + base_sha + "..." + head_sha)
            if comparison.get("status") not in ("ahead", "identical") or comparison.get("behind_by") != 0:
                raise ValueError("Unrelated integration")
        except Exception:
            warnings.append("Unverified mission route: " + ident)
            continue
        result["stacked_pr_bases"] = list(dict.fromkeys(result["stacked_pr_bases"] + [base]))
        result["mission_history"].append(candidate)
        known[ident] = candidate
        result["active_mission_id"] = ident
    # Discover the exact same-repository stacked PR once it exists.
    for mission in result["mission_history"]:
        if mission.get("integration_pr_number") is not None:
            continue
        head, base = mission["integration_ref"], mission["integration_base_ref"]
        try:
            prs = get("/pulls?state=open&per_page=100&head=" +
                      urllib.parse.quote(REPO.split("/")[0] + ":" + head, safe=""))
            if not isinstance(prs, list):
                raise ValueError("Invalid PR collection")
            matches = [pr for pr in prs if (pr.get("head") or {}).get("ref") == head
                       and ((pr.get("head") or {}).get("repo") or {}).get("full_name") == REPO
                       and (pr.get("base") or {}).get("ref") == base
                       and ((pr.get("base") or {}).get("repo") or {}).get("full_name") == REPO
                       and type(pr.get("number")) is int and pr["number"] > 0]
            if len(matches) == 1:
                mission["integration_pr_number"] = matches[0]["number"]
            elif len(matches) > 1:
                warnings.append("Ambiguous integration PR: " + mission["id"])
        except Exception:
            warnings.append("Integration PR lookup unavailable: " + mission["id"])
    if not valid_reporting_config(result):
        raise ValueError("Invalid effective mission configuration")
    return result, warnings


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


def reviewed_checkpoint(mission, scope, get):
    """Read the manager's integrated checkpoint, independently of issue-comment formatting.

    Credit only explicit reviewed leaves in the authorized mission, with scope
    weights and a pinned reviewed head. Never infer acceptance or test execution.
    A later product commit makes the checkpoint stale, not silently current.
    """
    ident=mission["id"]
    if not re.fullmatch(r"W\d{2}",ident) or not mission.get("active_leaf_ids") or not mission.get("integration_pr_number"):
        return {}, [], None
    path="docs/management/"+ident+"-CHECKPOINT.md"
    pr=get("/pulls/"+str(mission["integration_pr_number"]))
    ref=mission["integration_ref"]
    base_ref=mission["integration_base_ref"]
    head=get("/branches/"+urllib.parse.quote(ref,safe=""))["commit"]["sha"]
    base=get("/branches/"+urllib.parse.quote(base_ref,safe=""))["commit"]["sha"]
    cfg={"stacked_pr_bases":[base_ref]}
    if not valid_mission_integration_pr(pr,mission,cfg,head,base) or (pr.get("user") or {}).get("login")!="abedkilany":
        return {}, ["Progress checkpoint PR identity mismatch: "+ident], None
    try:
        blob=get("/contents/"+path+"?ref="+head)
    except Exception:
        return {}, ["Progress checkpoint missing: "+ident], None
    body=base64.b64decode(blob["content"]).decode("utf-8")
    pin=re.search(r"(?m)^- Current integration head: `([0-9a-f]{40})`",body)
    stamp=re.search(r"(?m)^Checkpoint timestamp: `([^\x60]+)`",body)
    if not pin or not stamp or timestamp(stamp[1]) is None:
        return {}, ["Progress checkpoint format invalid: "+ident], None
    reviewed=pin[1]
    if reviewed!=head:
        diff=get("/compare/"+reviewed+"..."+head)
        files=diff.get("files")
        if (diff.get("status")!="ahead" or diff.get("behind_by")!=0 or not isinstance(files,list)
                or len(files)>=300 or any(f.get("filename")!=path or f.get("previous_filename") for f in files)):
            return {}, ["Progress checkpoint behind integration: "+ident], None
    weights={l["id"]:l["points"] for p in scope["phases"] for l in p["leaves"]}
    allowed=set(mission["active_leaf_ids"])
    ledger={}
    for line in body.splitlines():
        cells=[v.strip() for v in line.strip().strip("|").split("|")]
        if len(cells)<3 or not LEAF.fullmatch(cells[0]):
            continue
        leaf,points,status=cells[:3]
        if leaf not in allowed or points!=str(weights.get(leaf)) or leaf in ledger:
            return {}, ["Progress checkpoint scope or weight mismatch: "+ident], None
        ledger[leaf]=status
    if set(ledger)!=allowed:
        return {}, ["Progress checkpoint ledger incomplete: "+ident], None
    ev={}
    for leaf,status in ledger.items():
        if not re.match(r"manager(?:-reviewed implemented| source-reviewed PASS and merged)",status):
            continue
        # Explicit negative/blocked states cannot be credited.
        if re.search(r"\b(?:blocked|pending|failed|unreviewed)\b",status,re.I):
            continue
        ev[leaf]={"leaf_id":leaf,"points":weights[leaf],"accepted":False,
                  "verified":True,"manager_review_verified":True,"integration_sha":reviewed,
                  "current_head":head,"evidence":WEB+"blob/"+head+"/"+path,
                  "status":"implemented","test_authoring":"unknown","execution_status":"NOT_RUN",
                  "source":"manager_checkpoint"}
    totals=re.search(r"Current reviewed "+ident+r" progress: (\d+)/(\d+) mission points",body)
    if not totals or int(totals[1])!=sum(v["points"] for v in ev.values()) or int(totals[2])!=sum(weights[x] for x in allowed):
        return {}, ["Progress checkpoint total mismatch: "+ident], None
    evidence=WEB+"blob/"+head+"/"+path
    # Derive team state only from explicit manager checkpoint statements.
    # Availability or delivery never implies a worker is currently running.
    activity=[]
    status_line=re.search(r"(?m)^Manager status: ([^\n]+)",body)
    if status_line:
        statement=status_line[1].lower()
        state=("completed" if "development closed" in statement else
               "awaiting_lead_review" if "awaiting lead review" in statement or "ready for lead review" in statement else
               "in_progress" if statement.startswith("in progress.") else
               "blocked" if statement.startswith("blocked") else None)
        if state:
            activity.append({"type":"manager_checkpoint","report_id":ident+"-checkpoint-manager",
                "mission":ident,"scope_id":ident,"status":state,
                "timestamp_utc":stamp[1],"integration_ref":ref,"integration_sha":reviewed,"evidence":evidence})
    for line in body.splitlines():
        cells=[v.strip() for v in line.strip().strip("|").split("|")]
        if len(cells)<2:
            continue
        role=cells[0].strip("`")
        if role not in mission.get("authorized_worker_roles",[]):
            continue
        assignment=re.match(r"(P\d{2}-T\d{2}-L\d{2})\s+(.+)",cells[1])
        if not assignment or assignment[1] not in allowed:
            continue
        leaf,description=assignment.groups()
        description=description.split(";")[0].lower()
        state=("reviewed" if leaf in ev and ("reviewed pass" in description or "reviewed implemented" in description) else
               "in_progress" if re.search(r"\bin progress\b",description) else
               "blocked" if "blocked" in description else
               "delivered" if "delivered" in description else None)
        if state:
            activity.append({"type":"worker","report_id":ident+"-checkpoint-"+role,
                "scope_id":ident,"worker_id":role,"task_id":leaf,"status":state,
                "timestamp_utc":stamp[1],"evidence":evidence})
    return ev, [], {"timestamp_utc":stamp[1],"integration_sha":reviewed,"evidence":evidence,"activity":activity}


def reconcile(scope, rows, get, config=None):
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
            warnings.append("Missing or malformed delivery evidence: " + leaf)
            continue
        matches = [m for m in rows if m.get("type") == "manager_review" and m.get("status") == "reviewed"
                   and m.get("leaf_id") == leaf and m.get("scope_id") == scope["scope_id"]
                   and m.get("integration_sha") == old and m.get("integration_ref") == ref
                   and m.get("manager_review_evidence") == r.get("manager_review_evidence")]
        if not matches or r.get("manager_review_status") != "reviewed" or not (valid_note(r.get("manager_review_evidence"), "MANAGER REVIEW: REVIEWED", leaf, old, get) or valid_note(r.get("manager_review_evidence"), "LEAD DEVELOPMENT REVIEW: REVIEWED", leaf, old, get)):
            warnings.append("Review evidence not verified: " + leaf)
            continue
        pr = get("/pulls/" + str(number))
        h = pr.get("head", {})
        base = pr.get("base", {})
        review_config=config
        if review_config is None:
            cfg = get("/contents/tools/progress/reporting-config.json?ref=main")
            review_config = json.loads(base64.b64decode(cfg["content"]))
        base_ref = base.get("ref")
        base_head = None
        if base_ref != "main":
            base_head = get("/branches/" + urllib.parse.quote(str(base_ref), safe="")).get("commit", {}).get("sha")
        if not valid_pr_base(base, (h.get("repo") or {}).get("full_name"), review_config, base_head):
            warnings.append("Pull request identity mismatch: " + leaf)
            continue
        head = h.get("sha")
        if pr.get("state") == "open" and h.get("ref") == ref and r["head_sha"] == old:
            actual = get("/branches/" + urllib.parse.quote(ref, safe="")).get("commit", {}).get("sha")
            mission_for_ref=next((m for m in review_config.get("mission_history",[]) if m.get("integration_ref")==ref),None)
            checkpoint_path=("docs/management/"+mission_for_ref["id"]+"-CHECKPOINT.md") if mission_for_ref and re.fullmatch(r"W\d{2}",mission_for_ref["id"]) else None
            valid = head == actual and unchanged(old, head, get, checkpoint_path)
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
    # Manager's integrated ledger is a second evidence path; never add the same leaf twice.
    for mission in (config or {}).get("mission_history",[]):
        if not mission.get("active_leaf_ids") or all(x in ev for x in mission["active_leaf_ids"]):
            continue
        try:
            checkpoint, notices, _ = reviewed_checkpoint(mission,scope,get)
            warnings.extend(notices)
            for leaf, item in checkpoint.items():
                if leaf not in ev and (leaf not in latest(rows,"delivery","leaf_id") or latest(rows,"delivery","leaf_id")[leaf].get("status")=="implemented"):
                    ev[leaf]=item
        except Exception:
            warnings.append("Progress checkpoint unavailable: "+mission["id"])
    total = lambda items, cond: sum(l["points"] for l in items if cond(ev.get(l["id"])))
    ls = list(leaves.values())
    return {"scopeId": scope["scope_id"], "total": scope["denominator_points"], "leafCount": len(ls),
            "implemented": total(ls, bool), "accepted": total(ls, lambda r: bool(r and r.get("accepted"))),
            "testReviewed": total(ls, lambda r: bool(r and r.get("test_authoring") == "reviewed")),
            "testApplicable": sum(l["points"] for l in ls if l.get("tests_required") is True or ev.get(l["id"], {}).get("test_authoring") == "reviewed"),
            "testApplicabilityUnknown": sum(1 for l in ls if l.get("tests_required") is None and ev.get(l["id"],{}).get("test_authoring","unknown")=="unknown"),
            "evidence": list(ev.values()),
            "phases": [{"id":p["id"],"name":p["name"],"total":p["points"],"leaves":len(p["leaves"]),
                        "implemented":total(p["leaves"],bool),"accepted":total(p["leaves"],lambda r:bool(r and r.get("accepted")))} for p in scope["phases"]]}, warnings


def archive_blob_reader():
    """Read immutable public archives, not hundreds of REST blob requests.

    Verify each archived file against its tree blob SHA; never extract or execute
    repository content. Missing or transformed members make inventory incomplete.
    """
    archives={}
    blobs={}
    limit=32*1024*1024
    def read(commit, entry):
        digest=entry["sha"]
        if digest in blobs:
            return blobs[digest]
        if not SHA.fullmatch(commit):
            raise ValueError("Invalid archive ref")
        if commit not in archives:
            url="https://codeload.github.com/"+REPO+"/zip/"+commit
            with urllib.request.urlopen(url,timeout=30) as response:
                payload=response.read(limit+1)
            if len(payload)>limit:
                raise ValueError("Archive exceeds reporting byte cap")
            archive=zipfile.ZipFile(io.BytesIO(payload))
            names={n.split("/",1)[1]:n for n in archive.namelist() if "/" in n and not n.endswith("/")}
            archives[commit]=(archive,names)
        archive,names=archives[commit]
        name=names.get(entry["path"])
        if name is None or archive.getinfo(name).file_size>200000:
            return None
        data=archive.read(name)
        if len(data)!=entry.get("size") or hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=digest:
            return None
        blobs[digest]=data
        return data
    return read


def inventory(sha, get, prior=None, read_blob=None):
    if prior and prior.get("sha") == sha and (prior.get("complete") or prior.get("inventoryVersion")==2):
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
        if read_blob is None:
            blob=get("/git/blobs/"+b["sha"])
            data=base64.b64decode(blob["content"])
        else:
            data=read_blob(sha,b)
            if data is None:
                out["complete"]=False
                continue
        text=data.decode("utf-8",errors="replace")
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
    if read_blob is not None:
        out['inventoryVersion']=2
    return out


def canonical_worker_role(worker_id, authorized_roles):
    """Strip one exact runtime prefix, then enforce the configured role roster."""
    if not isinstance(worker_id,str):
        return None
    role=worker_id[len("/root/"):] if worker_id.startswith("/root/") else worker_id
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",role):
        return None
    return role if role in authorized_roles else None


def normalized_worker_reports(rows, routes):
    normalized=[]
    known_roles=set().union(*routes.values()) if routes else set()
    for row in rows:
        if row.get("type")!="worker":
            normalized.append(row)
            continue
        authorized=routes.get(row.get("scope_id"),known_roles)
        role=canonical_worker_role(row.get("worker_id"),authorized)
        if role is not None:
            normalized.append({**row,"worker_id":role})
    return normalized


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


def mission_state(rows, now, config=None):
    """A registered mission's structured checkpoint governs its roster and phase route."""
    registered = {m["id"]: m for m in (config or {}).get("mission_history", [])}
    active_id=(config or {}).get("active_mission_id")
    checkpoints=sorted((r for r in rows if r.get("type")=="manager_checkpoint" and timestamp(r["timestamp_utc"])*1000<=now),
                       key=lambda r:timestamp(r["timestamp_utc"]))
    current=None
    for r in checkpoints:
        name=r.get("mission") or r.get("scope_id")
        if isinstance(name,str) and name in registered and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",name):
            if name==active_id and (not current or current["id"]!=name):
                current={"id":name,"activated_at":r["timestamp_utc"],"checkpoint":r,"expected_workers":3}
            elif name==active_id:
                current["checkpoint"]=r
        elif current and not name and timestamp(r["timestamp_utc"])>=timestamp(current["activated_at"]):
            current["checkpoint"]=r
    if not current:
        return None
    route=registered.get(current["id"],{})
    report_scope=route.get("report_scope_id",current["id"])
    routes={m.get("report_scope_id"):set(m.get("authorized_worker_roles",[])) for m in registered.values()}
    worker_rows=normalized_worker_reports(rows,routes)
    scoped=[r for r in worker_rows if r.get("scope_id")==report_scope
            and timestamp(r["timestamp_utc"])>=timestamp(current["activated_at"]) and timestamp(r["timestamp_utc"])*1000<=now]
    # Task totals describe recorded assignments, not a fixed completion denominator.
    assignments=latest(scoped,"worker","task_id")
    terminal={"delivered","reviewed","completed"}
    cp=current.pop("checkpoint")
    raw_delivered=sum(r.get("status") in terminal for r in assignments.values())
    for task_id,resolution in cp_resolutions(cp).items():
        if task_id in assignments and timestamp(assignments[task_id]["timestamp_utc"])<=timestamp(cp["timestamp_utc"]):
            assignments[task_id]={**assignments[task_id],"status":resolution["status"],"evidence":resolution["evidence"]}
    current.update({"checkpoint_status":cp.get("status","unknown"),"at":cp["timestamp_utc"],
                    "evidence":cp.get("evidence"),"registered":len(assignments),"reported_delivered":raw_delivered,
                    "delivered":sum(r.get("status") in terminal for r in assignments.values()),
                    "tasks":[{"id":r["task_id"],"status":r.get("status"),"stage":(
                                  "registered" if r.get("status") in ("assigned","registered") else
                                  "active" if r.get("status")=="in_progress" else
                                  "blocked" if r.get("status")=="blocked" else
                                  "owner_decision" if r.get("status") in ("owner_decision","owner_decision_required","decision_required") else
                                  "completed" if r.get("status")=="completed" else
                                  "pending_lead_review" if r.get("status") in ("delivered","reviewed","pending_lead_review","awaiting_lead_review") else "unclassified"),
                              "worker_id":r.get("worker_id"),
                              "at":r["timestamp_utc"],"timestamp_utc":r["timestamp_utc"],"evidence":r.get("evidence")}
                             for r in assignments.values()],
                    "blockers":cp.get("blockers",[]) if isinstance(cp.get("blockers"),list) else [],
                    "integration_ref":cp.get("integration_ref"),"integration_sha":cp.get("integration_sha"),
                    "fresh":0<=now-int(timestamp(cp["timestamp_utc"])*1000)<=7200000})
    current["parent_issue"]=route.get("parent_issue")
    current["active_phase_ids"]=route.get("active_phase_ids",[])
    current["active_leaf_ids"]=route.get("active_leaf_ids",[])
    status=current["checkpoint_status"]
    current["status"]=("completed" if status in ("completed","cleared","final_delivered","final_delivery") else
                        "blocked" if status in ("blocked","paused") else
                        "pending_lead_review" if status in ("awaiting_lead_review","ready_for_lead_review","integrated_pending_final_review") else
                        "owner_decision" if status in ("owner_decision_required","decision_required") else
                        "active" if current["fresh"] else "registered")
    current["owner_decisions"]=[{k:r[k] for k in ("request_id","status","summary","summary_ar","issue_number","timestamp_utc","evidence") if k in r}
                                 for r in latest(rows,"owner_request","request_id").values() if r.get("status")=="open"]
    current["history"]=[{"mission":r.get("mission") or r.get("scope_id"),"status":r.get("status"),
                          "timestamp_utc":r.get("timestamp_utc"),"evidence":r.get("evidence")}
                         for r in checkpoints if (r.get("mission") or r.get("scope_id")) in registered]
    return current


def team(rows, now, config=None):
    allowed={"scope_id","worker_id","task_id","status","timestamp_utc","assigned_at_utc","delivered_at_utc","evidence"}
    registered={m["id"]:m for m in (config or {}).get("mission_history",[])}
    routes={m.get("report_scope_id"):set(m.get("authorized_worker_roles",[])) for m in (config or {}).get("mission_history",[])}
    worker_rows=normalized_worker_reports(rows,routes)
    current=mission_state(worker_rows,now,config)
    route=registered.get(current["id"],{}) if current else {}
    report_scope=route.get("report_scope_id",current["id"]) if current else None
    authorized=route.get("authorized_worker_roles",[]) if current else []
    scoped=[r for r in worker_rows if r.get("scope_id")==report_scope and r.get("worker_id") in authorized
            and timestamp(r["timestamp_utc"])>=timestamp(current["activated_at"]) and timestamp(r["timestamp_utc"])*1000<=now] if current else []
    workers=[{k:v for k,v in r.items() if k in allowed} for r in latest(scoped,"worker","worker_id").values()]
    # Keep unregistered-scope events as history only; registered missions are role-filtered.
    event_rows=sorted((r for r in worker_rows if r.get("type")=="worker" and timestamp(r["timestamp_utc"])*1000<=now),key=lambda r:timestamp(r["timestamp_utc"]))
    deduplicated={}
    for row in event_rows:
        key=(row.get("scope_id"),row.get("worker_id"),row.get("task_id"),row.get("status"),row.get("timestamp_utc"))
        deduplicated[key]=row
    events=[{k:v for k,v in r.items() if k in allowed} for r in deduplicated.values()]
    cp=None
    if current:
        terminal={"completed","cleared","delivered","final_delivery","final_delivered"}
        status=current["checkpoint_status"]
        cp={"task_id":current["id"] if status not in terminal else None,
            "status":"cleared" if status in terminal else "active" if current["fresh"] else "expired",
            "at":int(timestamp(current["at"])*1000),"url":current["evidence"]}
        if status in ("blocked","paused"):
            cp["status"]=status
        elif status in ("awaiting_lead_review","ready_for_lead_review","integrated_pending_final_review"):
            cp["status"]="pending_lead_review"
        elif status in ("owner_decision_required","decision_required"):
            cp["status"]="owner_decision"
    if cp and cp["status"]=="active" and now-cp["at"]>7200000:
        cp={**cp,"task_id":None,"status":"expired"}
    return workers,events,{"managerCheckpoint":cp,"currentTaskId":cp["task_id"] if cp and cp["status"]=="active" else None,"mission":current}


def queue(scope, progress, workers, activity, now):
    ev={r["leaf_id"]:r for r in progress["evidence"]}
    mission=activity.get("mission") or {}
    task_reports=mission.get("tasks") or workers
    active_leaves=set(mission.get("active_leaf_ids",[]))
    active_phases=set(mission.get("active_phase_ids",[]))
    tasks,counts=[],dict.fromkeys(("completed","pending_lead_review","blocked","owner_decision","registered","active","ready","planned","stale"),0)
    for p in scope["phases"]:
        for l in p["leaves"]:
            ident=l["id"]
            reports=[w for w in task_reports if w.get("task_id",w.get("id"))==ident]
            observed=[w for w in reports if timestamp(w.get("timestamp_utc",w.get("at")))*1000<=now]
            # A future report must not hide a genuine earlier assignment.
            w=max(observed or reports,
                  key=lambda x:timestamp(x.get("timestamp_utc",x.get("at"))),default=None)
            report_at=w.get("timestamp_utc",w.get("at")) if w else None
            fresh=bool(w and 0<=now-int(timestamp(report_at)*1000)<=7200000)
            unmet=[d for d in l.get("depends_on",[]) if d not in ev]
            if ident in ev:
                status="completed" if ev[ident].get("accepted") else "pending_lead_review"
            elif fresh and w.get("status") in ("owner_decision","owner_decision_required","decision_required"):
                status="owner_decision"
            elif fresh and w.get("status")=="blocked":
                status="blocked"
            elif fresh and w.get("status") in ("assigned","registered"):
                status="registered"
            elif (fresh and w.get("status")=="in_progress") or activity.get("currentTaskId")==ident:
                status="blocked" if unmet else "active"
            elif fresh and w.get("status") in ("implemented","reviewed","delivered","pending_lead_review","awaiting_lead_review"):
                status="pending_lead_review"
            elif unmet or (ident not in active_leaves if active_leaves else p["id"] not in active_phases):
                status="planned"
            elif w and not fresh:
                status="stale"
            else:
                status="ready"
            counts[status]+=1
            tasks.append({"id":ident,"phase_id":p["id"],"phase_name":p["name"],"points":l["points"],"status":status,
                          "worker_ids":[w["worker_id"]] if w else [],"worker_stale":bool(w and not fresh and w.get("status") in ("assigned","in_progress")),
                          "report_time":report_at,"report_url":w.get("evidence") if w else ev.get(ident,{}).get("evidence"),"unmet_dependencies":unmet})
    return {"scope_id":scope["scope_id"],"tasks":tasks,"counts":counts,"manager_task_id":activity.get("currentTaskId")}


def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":
        raise RuntimeError("Trusted main only")
    token=os.environ["GITHUB_TOKEN"]
    cache={}
    def get(path):
        if path not in cache:
            cache[path]=api(API+path,token)[0]
        return cache[path]
    endpoint="/contents/project-state.json"
    target=get(endpoint+"?ref="+urllib.parse.quote(BRANCH,safe=""))
    previous=json.loads(base64.b64decode(target["content"]))
    main_sha=get("/branches/main")["commit"]["sha"]
    config_blob=get("/contents/tools/progress/reporting-config.json?ref="+main_sha)
    config=json.loads(base64.b64decode(config_blob["content"]))
    if not valid_reporting_config(config):
        raise ValueError("Invalid reporting configuration")
    scope=json.loads(base64.b64decode(get("/contents/"+config["scope_path"]+"?ref="+main_sha)["content"]))
    issues=paged("/issues?state=all&per_page=100",token)
    comments=paged("/issues/10/comments?per_page=100",token,(10,))
    rows=records(comments)
    now=ms()
    config,route_warnings=resolve_mission_routes(config,rows,issues,scope,get,now)
    # Canonical events can live on the mission issue itself, not just the central registry.
    issue_numbers=tuple(m["parent_issue"] for m in config["mission_history"] if m["parent_issue"]!=10)
    for number in dict.fromkeys(issue_numbers):
        comments.extend(paged(f"/issues/{number}/comments?per_page=100",token,issue_numbers+(10,)))
    rows=records(comments)
    progress,warnings=reconcile(scope,rows,get,config)
    reconciliation_pending=bool(warnings or route_warnings)
    warnings.extend(route_warnings)
    old=(previous.get("state") or {}).get("telemetry",{})
    progress_at=now
    # A genuine product change requires renewed review; preserve a clearly dated prior total.
    if warnings and old.get("progress",{}).get("scopeId")==progress["scopeId"] and old.get("progress",{}).get("implemented",0)>progress["implemented"]:
        progress=old["progress"]
        progress_at=old.get("timestamps",{}).get("progress",0)
        warnings.append("Prior progress retained; current integration requires renewed review")
    active_route=next(m for m in config["mission_history"] if m["id"]==config["active_mission_id"])
    try:
        _, checkpoint_notices, checkpoint=reviewed_checkpoint(active_route,scope,get)
        if checkpoint and timestamp(checkpoint["timestamp_utc"])*1000<=now:
            # The same canonical records win when newer; the manager's pinned ledger
            # supplies missing team updates without requiring separate issue comments.
            rows=rows+checkpoint.get("activity",[])
        elif checkpoint_notices:
            warnings.extend(x for x in checkpoint_notices if x not in warnings)
    except Exception:
        warnings.append("Activity checkpoint unavailable: "+active_route["id"])
    workers,events,activity=team(rows,now,config)
    def clean(kind,key,fields):
        return [{k:v for k,v in r.items() if k in fields} for r in latest(rows,kind,key).values()]
    registry={"workers":workers,"workerEvents":events,
              "sdk":clean("sdk","tool",{"tool","installed","availability","latest_reported","timestamp_utc","evidence"}),
              "debts":clean("debt","debt_id",{"debt_id","summary","status","evidence","timestamp_utc"}),
              "incidents":clean("incident","incident_id",{"incident_id","summary","status","evidence","timestamp_utc"}),
              "runReports":sum(r["type"]=="test_run" for r in rows),"verifiedExecuted":None,"verifiedPassed":None,"verifiedFailed":None}
    inv={}
    read_blob=archive_blob_reader()
    for key,ref in (("main",main_sha),("preview",get("/pulls/9")["head"]["sha"])):
        try:
            inv[key]=inventory(ref,get,old.get(key),read_blob)
        except Exception:
            inv[key]=old.get(key)
            warnings.append(key+": inventory unavailable")
    integration_refs={}
    for mission in config["mission_history"]:
        key=integration_key(mission)
        if mission.get("integration_pr_number") is None:
            integration_refs[mission["id"]]={"number":None,"headRef":mission["integration_ref"],
                "baseRef":mission["integration_base_ref"],"verified":False,"status":"pending_pr"}
            continue
        try:
            pr=get("/pulls/"+str(mission["integration_pr_number"]))
            head_ref=mission["integration_ref"]
            base_ref=mission["integration_base_ref"]
            current_head=get("/branches/"+urllib.parse.quote(head_ref,safe=""))["commit"]["sha"]
            current_base=(get("/branches/"+urllib.parse.quote(base_ref,safe=""))["commit"]["sha"] if base_ref != "main" else None)
            if not valid_mission_integration_pr(pr,mission,config,current_head,current_base):
                raise ValueError("mission integration PR refs do not match configuration")
            inv[key]=inventory(current_head,get,old.get(key) or (old.get("integration") if mission["id"] == "W01-FINAL" else None),read_blob)
            integration_refs[mission["id"]]={"number":pr["number"],"url":pr["html_url"],"headRef":head_ref,
                "baseRef":base_ref,"sha":current_head,"verified":True}
        except Exception:
            inv[key]=old.get(key) or (old.get("integration") if mission["id"] == "W01-FINAL" else None)
            integration_refs[mission["id"]]={"number":mission["integration_pr_number"],"headRef":mission["integration_ref"],
                "baseRef":mission["integration_base_ref"],"verified":False}
            warnings.append(key+": inventory unavailable or PR refs invalid")
    active_mission=next(m for m in config["mission_history"] if m["id"] == config["active_mission_id"])
    active_integration_key=integration_key(active_mission)
    if inv.get(active_integration_key):
        inv["integration"]=inv[active_integration_key]
    task_queue=queue(scope,progress,workers,activity,now)
    queue_by_id={x["id"]:x for x in task_queue["tasks"]}
    active_leaves=set(active_mission.get("active_leaf_ids",[]))
    rs=[]
    for l in [leaf for phase in scope["phases"] if phase["id"] in active_mission["active_phase_ids"] for leaf in phase["leaves"] if not active_leaves or leaf["id"] in active_leaves]:
        q=queue_by_id[l["id"]]
        rs.append({"id":l["id"],"name":l["result"],"status":"Closed completed" if q["status"]=="completed" else q["status"],"url":q["report_url"]})
    summary={"rows":rs,"total":len(rs),"completed":sum(x["status"]=="Closed completed" for x in rs),"active":None,"decisions":[],
             "openIssues":sum(i["state"]=="open" and not i.get("pull_request") for i in issues),"openPRs":sum(i["state"]=="open" and bool(i.get("pull_request")) for i in issues)}
    mi=inv.get("main") or {}
    telemetry={"progress":progress,"queue":task_queue,"registry":registry,"activity":activity,"integrationRefs":integration_refs,**inv,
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
    payload={"message":"Refresh project progress metadata [reporting only]","branch":BRANCH,"sha":target["sha"],
             "content":base64.b64encode((json.dumps(snapshot,ensure_ascii=False,separators=(",",":"))+"\n").encode()).decode()}
    api(API+endpoint,token,"PUT",payload)
    print(f"Published reviewed progress: {progress['implemented']}/{progress['total']}; {len(workers)} worker reports; {len(warnings)} notices.")


if __name__=="__main__":
    publish_inbox()
    main()
