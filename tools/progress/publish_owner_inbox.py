"""Publish public-safe owner-decision metadata only. Never execute application or test code."""
import base64
import datetime as dt
import json
import os
import re
from pathlib import Path
import urllib.parse
import urllib.request

REPO = "abedkilany/Dashboard"
API = f"https://api.github.com/repos/{REPO}"
WEB = f"https://github.com/{REPO}/"
SOURCE_CONFIG = Path(__file__).resolve().parents[2] / "docs/progress/reporting-sources.json"
LABELS = {"owner-decision", "required-owner-action", "owner-action-required", "decision-request"}
TITLE = re.compile(r"\b(?:DEC|DR)-\d+|decision request|owner (?:decision|action|approval) required", re.I)
FENCE = re.compile(r"~~~dashboard-report\s*\n([\s\S]*?)\n~~~")


def api(url, token, method="GET", body=None):
    if not url.startswith(API + "/"):
        raise ValueError("Unexpected API destination")
    headers = {"Accept": "application/vnd.github+json", "Authorization": "Bearer " + token,
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "Dashboard-owner-inbox"}
    req = urllib.request.Request(url, headers=headers, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response), response.headers.get("Link", "")


def reporting_sources(path=None):
    config_path = Path(path or os.environ.get("DASHBOARD_REPORTING_SOURCES") or SOURCE_CONFIG)
    value = json.loads(config_path.read_text(encoding="utf-8"))
    required = {"schema_version", "mission_id", "mission_leaf_ids", "registry_issue", "manager_issue", "preview_pr", "integration_pr", "report_branch"}
    if not isinstance(value, dict) or set(value) != required or value.get("schema_version") != 1:
        raise ValueError("Invalid reporting-source configuration")
    if not isinstance(value["mission_id"], str) or not re.fullmatch(r"W[0-9]{2}", value["mission_id"]):
        raise ValueError("Invalid mission identifier")
    leaves = value["mission_leaf_ids"]
    if (not isinstance(leaves, list) or not leaves or any(not isinstance(x, str) or not re.fullmatch(r"P\d{2}-T\d{2}-L\d{2}", x) for x in leaves)
            or len(set(leaves)) != len(leaves)):
        raise ValueError("Invalid mission leaf identifiers")
    for key in ("registry_issue", "manager_issue", "preview_pr", "integration_pr"):
        if type(value[key]) is not int or value[key] < 1:
            raise ValueError("Invalid reporting-source number: " + key)
    if value["registry_issue"] == value["manager_issue"] or value["preview_pr"] == value["integration_pr"]:
        raise ValueError("Reporting-source identifiers must be distinct")
    if (not isinstance(value["report_branch"], str) or not re.fullmatch(r"reports/[A-Za-z0-9][A-Za-z0-9._/-]*", value["report_branch"])
            or ".." in value["report_branch"] or "//" in value["report_branch"]):
        raise ValueError("Invalid reporting branch")
    return value


def pages(path, token):
    # GitHub may advertise pagination via /repositories/<numeric-id>/...
    # Keep the token on our known repository endpoint. Use Link only to
    # detect more pages, never as an outbound URL.
    sources = reporting_sources()
    if path not in ("/issues?state=open&per_page=100", f"/issues/{sources['registry_issue']}/comments?per_page=100"):
        raise ValueError("Unexpected collection endpoint")
    items = []
    for page in range(1, 21):
        url = API + path + "&page=" + str(page)
        data, links = api(url, token)
        if not isinstance(data, list):
            raise ValueError("Incomplete collection")
        items.extend(data)
        nxt = re.search(r'<[^>]+>;\s*rel="next"', links)
        if not nxt:
            return items
        if len(data) != 100:
            raise ValueError("Incomplete intermediate page")
    raise ValueError("Pagination limit exceeded")


def timestamp(value):
    try:
        stamp = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return stamp.timestamp() if stamp.tzinfo else None
    except (ValueError, TypeError, AttributeError, OverflowError):
        return None


def public_url(value):
    return isinstance(value, str) and value.startswith(WEB + "issues/")


def collect(issues, comments):
    requests = {}
    for issue in issues:
        if issue.get("pull_request") or issue.get("state") != "open":
            continue
        title = issue.get("title", "")
        labels = {str(x.get("name", "")).lower() for x in issue.get("labels", [])}
        if not TITLE.search(title) and not LABELS.intersection(labels):
            continue
        number, url = issue.get("number"), issue.get("html_url")
        if not isinstance(number, int) or not public_url(url):
            raise ValueError("Invalid decision issue")
        requests[("issue", number)] = {"number": number, "title": title[:500], "url": url,
                                         "at": issue.get("created_at")}
    latest = {}
    for comment in comments:
        url = comment.get("html_url")
        if comment.get("user", {}).get("login") != "abedkilany" or not public_url(url):
            continue
        for match in FENCE.finditer(comment.get("body", "")):
            try:
                record = json.loads(match.group(1))
                if not isinstance(record, dict):
                    continue
                key = record.get("request_id")
                stamp = timestamp(record.get("timestamp_utc"))
                if (record.get("schema_version") != "1.0" or record.get("type") != "owner_request"
                    or not isinstance(key, str) or not key or len(key) > 180 or stamp is None
                    or record.get("status") not in ("open", "resolved")):
                    continue
                if key not in latest or stamp >= latest[key][0]:
                    latest[key] = (stamp, record, url)
            except (ValueError, TypeError):
                continue
    for key, (_, record, url) in latest.items():
        if record["status"] != "open":
            continue
        number = record.get("issue_number")
        issue_key = ("issue", number) if isinstance(number, int) and number > 0 else None
        title = str(record.get("summary_ar") or record.get("summary") or "طلب قرار من المدير")[:500]
        if issue_key in requests:
            if record.get("summary_ar"):
                requests[issue_key]["title"] = title
            continue
        requests[("record", key)] = {"number": number if issue_key else None, "title": title,
                                      "url": url, "at": record["timestamp_utc"]}
    return list(requests.values())


def main():
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise RuntimeError("Publisher is restricted to trusted main")
    token = os.environ["GITHUB_TOKEN"]
    issues = pages("/issues?state=open&per_page=100", token)
    sources = reporting_sources()
    comments = pages(f"/issues/{sources['registry_issue']}/comments?per_page=100", token)
    snapshot = {"schema_version": 1, "complete": True, "source": "github-reporting-workflow",
                "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "requests": collect(issues, comments)}
    # Both sources succeeded before publishing. Failure retains the previous timestamp/file.
    endpoint = API + "/contents/owner-inbox.json"
    branch = sources["report_branch"]
    current, _ = api(endpoint + "?ref=" + urllib.parse.quote(branch, safe=""), token)
    payload = {"message": "Refresh owner decision inbox [reporting only]", "branch": branch,
               "sha": current["sha"], "content": base64.b64encode(
                   (json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n").encode()).decode()}
    api(endpoint, token, "PUT", payload)
    print(f"Published decision metadata: {len(snapshot['requests'])} open request(s).")


if __name__ == "__main__":
    main()
