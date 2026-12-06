"""Publish public-safe owner-decision metadata only. Never execute application or test code."""
import base64
import datetime as dt
import json
import os
import re
import urllib.parse
import urllib.request
import urllib.error
import time

REPO = "abedkilany/Dashboard"
API = f"https://api.github.com/repos/{REPO}"
WEB = f"https://github.com/{REPO}/"
BRANCH = "reports/owner-inbox"
LABELS = {"owner-decision", "required-owner-action", "owner-action-required", "decision-request"}
TITLE = re.compile(r"\b(?:DEC|DR)-\d+|decision request|owner (?:decision|action|approval) required", re.I)
FENCE = re.compile(r"~~~dashboard-report\s*\n([\s\S]*?)\n~~~")


_GET_CACHE = {}


def api(url, token, method="GET", body=None):
    if not url.startswith(API + "/"):
        raise ValueError("Unexpected API destination")
    headers = {"Accept": "application/vnd.github+json", "Authorization": "Bearer " + token,
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "Dashboard-owner-inbox"}
    req = urllib.request.Request(url, headers=headers, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    if method == "GET" and url in _GET_CACHE:
        return _GET_CACHE[url]
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                result = (json.load(response), response.headers.get("Link", ""))
                if method == "GET":
                    _GET_CACHE[url] = result
                return result
        except urllib.error.HTTPError as exc:
            remaining = exc.headers.get("X-RateLimit-Remaining", "unknown")
            reset = exc.headers.get("X-RateLimit-Reset", "")
            retry_after = exc.headers.get("Retry-After", "")
            print(f"GitHub API {exc.code}: remaining={remaining}, reset={reset}, retry-after={retry_after}", flush=True)
            delay = 0
            if retry_after.isdigit():
                delay = int(retry_after) + 1
            elif remaining == "0" and reset.isdigit():
                delay = max(1, int(reset) - int(time.time()) + 2)
            elif exc.code == 429:
                delay = 30
            if method != "GET" or attempt == 2 or exc.code not in (403, 429) or not 0 < delay <= 120:
                raise
            time.sleep(delay)
    raise RuntimeError("GitHub API retry budget exhausted")


def pages(path, token):
    # GitHub may advertise pagination via /repositories/<numeric-id>/...
    # Keep the token on our known repository endpoint. Use Link only to
    # detect more pages, never as an outbound URL.
    if path not in ("/issues?state=all&per_page=100", "/issues?state=open&per_page=100", "/issues/10/comments?per_page=100"):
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
    issues = pages("/issues?state=all&per_page=100", token)
    comments = pages("/issues/10/comments?per_page=100", token)
    snapshot = {"schema_version": 1, "complete": True, "source": "github-reporting-workflow",
                "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "requests": collect(issues, comments)}
    # Both sources succeeded before publishing. Failure retains the previous timestamp/file.
    endpoint = API + "/contents/owner-inbox.json"
    current, _ = api(endpoint + "?ref=" + urllib.parse.quote(BRANCH, safe=""), token)
    payload = {"message": "Refresh owner decision inbox [reporting only]", "branch": BRANCH,
               "sha": current["sha"], "content": base64.b64encode(
                   (json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n").encode()).decode()}
    api(endpoint, token, "PUT", payload)
    print(f"Published decision metadata: {len(snapshot['requests'])} open request(s).")


if __name__ == "__main__":
    main()
