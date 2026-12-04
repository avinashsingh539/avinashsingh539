"""Collect public repository telemetry and the contribution history visible to the token."""
import base64
from http.client import HTTPException
import json
import os
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

USER = "avinashsingh539"
BASE = "https://api.github.com"
FIELDS = "name nameWithOwner description isPrivate stargazerCount forkCount primaryLanguage{name color}"
IDENTITY = """
query($login:String!){
  user(login:$login){
    createdAt avatarUrl(size:256) followers{totalCount}
    pinnedItems(first:6, types:[REPOSITORY]){
      nodes{... on Repository{FIELDS}}
    }
  }
}""".replace("FIELDS", FIELDS)
HISTORY = """
query($login:String!,$start:DateTime!,$end:DateTime!){
  user(login:$login){
    contributionsCollection(from:$start,to:$end){
      totalCommitContributions
      contributionCalendar{weeks{contributionDays{date contributionCount}}}
    }
  }
}"""


class GitHub:
    def __init__(self):
        token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
        if not token:
            raise RuntimeError("Set GH_TOKEN or GITHUB_TOKEN, or use --demo for a preview.")
        self.headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                        "User-Agent": "solar-atlas-profile", "Content-Type": "application/json"}

    def request(self, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        request = Request(BASE + path, data=data, headers=self.headers)
        for attempt in range(4):
            try:
                with urlopen(request, timeout=35) as response:
                    return json.load(response)
            except HTTPError as exc:
                retry = exc.headers.get("Retry-After", "")
                limited = exc.code == 403 and exc.headers.get("X-RateLimit-Remaining") == "0"
                if attempt == 3 or limited or exc.code not in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"GitHub {path}: HTTP {exc.code}. Check token access and rate limit.") from exc
                delay = int(retry) if retry.isdigit() else 2 ** attempt
                if delay > 60:
                    raise RuntimeError("GitHub requested a longer cooldown. Retry the workflow later.") from exc
            except (URLError, TimeoutError) as exc:
                if attempt == 3:
                    raise RuntimeError(f"Cannot reach GitHub at {path}") from exc
                delay = 2 ** attempt
            time.sleep(delay)

    def graphql(self, query, **variables):
        body = self.request("/graphql", {"query": query, "variables": {"login": USER, **variables}})
        if body.get("errors"):
            raise RuntimeError("GraphQL: " + " / ".join(e["message"] for e in body["errors"]))
        user = body["data"]["user"]
        if user is None:
            raise RuntimeError("GitHub user unavailable")
        return user


def calendar(api, created, now):
    days = {}
    commits = 0
    # Half-years keep every request within GitHub's one-year limit, including leap years.
    for year in range(created.year, now.year + 1):
        for month, end_month, end_day in [(1, 6, 30), (7, 12, 31)]:
            start = max(created, date(year, month, 1))
            end = min(now.date(), date(year, end_month, end_day))
            if start > end:
                continue
            until = now.strftime("%Y-%m-%dT%H:%M:%SZ") if end == now.date() else f"{end}T23:59:59Z"
            part = api.graphql(HISTORY, start=f"{start}T00:00:00Z", end=until)["contributionsCollection"]
            if year == now.year:
                commits += part["totalCommitContributions"]
            for week in part["contributionCalendar"]["weeks"]:
                for day in week["contributionDays"]:
                    when = date.fromisoformat(day["date"])
                    if start <= when <= end:
                        days[when] = day["contributionCount"]
    return days, commits


FEATURED = ("PAGEFAULT.DEV", "EduSense-AI", "Microfinance_Tracker_System", "Sanskrit-ocr")


def select_moons(pins, owned):
    # Match full names, so an unrelated owner's pin cannot take a named slot.
    candidates = {}
    for repo in [*pins, *owned]:
        candidates.setdefault(repo["full"].casefold(), repo)
    first = [f"{USER}/{name}".casefold() for name in FEATURED]
    return [candidates[k] for k in dict.fromkeys(first + list(candidates)) if k in candidates][:4]


def commit_days(api, days, now):
    """Resolve commit-only totals for active dates, in bounded GraphQL batches."""
    active = sorted(day for day,count in days.items() if count)
    result = {}
    for offset in range(0,len(active),24):
        batch = active[offset:offset+24]
        fields = []
        for i,day in enumerate(batch):
            end = now.strftime("%H:%M:%S") if day == now.date() else "23:59:59"
            fields.append(f'd{i}:contributionsCollection(from:"{day}T00:00:00Z",to:"{day}T{end}Z")'
                          '{totalCommitContributions}')
        data = api.graphql('query($login:String!){user(login:$login){'+" ".join(fields)+'}}')
        for i,day in enumerate(batch):
            result[day] = data[f"d{i}"]["totalCommitContributions"]
    return result


def avatar(url):
    try:
        request = Request(url,headers={"User-Agent":"solar-atlas-profile"})
        with urlopen(request,timeout=12) as response:
            mime = response.headers.get_content_type()
            blob = response.read(2_000_001)
        if mime not in ("image/png","image/jpeg","image/webp","image/gif") or len(blob)>2_000_000 or not blob:
            raise ValueError("Unexpected avatar response")
        return f"data:{mime};base64,"+base64.b64encode(blob).decode("ascii")
    except (OSError, ValueError, HTTPException):
        print("GitHub avatar unavailable. Using bundled portrait.")
        return None


def latest_signal(api, event, now):
    if event is None:
        return None
    repo = event["repo"]["name"]
    payload = event["payload"]
    sha = payload.get("head")
    commits = payload.get("commits") or []
    message = next((c.get("message") for c in reversed(commits) if not sha or c.get("sha")==sha),None)
    if not message and sha and sha.strip("0"):
        try:
            head = api.request(f"/repos/{quote(repo,safe='/')}/commits/{quote(sha,safe='')}")
            message = head["commit"]["message"]
        except (RuntimeError,KeyError):
            pass
    elapsed = max(0,int((now-datetime.fromisoformat(event["created_at"].replace("Z","+00:00"))).total_seconds()))
    age = "just now" if elapsed<60 else (f"{elapsed//60}m ago" if elapsed<3600 else
          f"{elapsed//3600}h ago" if elapsed<86400 else f"{elapsed//86400}d ago")
    return (message.splitlines()[0] if message else "Commit message unavailable", repo.split("/")[-1], age)


def collect():
    api = GitHub()
    now = datetime.now(timezone.utc)
    identity = api.graphql(IDENTITY)
    repos = []
    page = 1
    while True:
        batch = api.request(f"/users/{USER}/repos?type=owner&sort=updated&direction=desc&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["private"] and r["owner"]["login"].lower() == USER)
        if len(batch) < 100:
            break
        page += 1
    langs = Counter()
    colors = {}
    featured = []
    for repo in identity["pinnedItems"]["nodes"]:
        if not repo or repo["isPrivate"]:
            continue
        primary = repo["primaryLanguage"] or {}
        if primary.get("color"):
            colors[primary["name"]] = primary["color"]
        featured.append(dict(name=repo["name"], full=repo["nameWithOwner"], desc=repo["description"],
                             lang=primary.get("name"), stars=repo["stargazerCount"], forks=repo["forkCount"]))
    owned = []
    for repo in repos:
        full = repo["full_name"]
        if not repo["fork"]:
            langs.update(api.request(f"/repos/{quote(full, safe='/')}/languages"))
        owned.append(dict(name=repo["name"], full=full, desc=repo["description"], lang=repo["language"],
                          stars=repo["stargazers_count"], forks=repo["forks_count"]))
    featured = select_moons(featured,owned)
    events = []
    cutoff = (now - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for page in range(1, 4):
        batch = api.request(f"/users/{USER}/events/public?per_page=100&page={page}")
        events.extend(e for e in batch if e["type"] == "PushEvent")
        if len(batch) < 100 or (events and batch[-1]["created_at"] < cutoff):
            break
    days, commits = calendar(api, date.fromisoformat(identity["createdAt"][:10]), now)
    return dict(today=now.date(), days=days, commits=commits, pushes=sum(e["created_at"]>=cutoff for e in events), repos=len(repos),
                stars=sum(r["stargazers_count"] for r in repos), followers=identity["followers"]["totalCount"],
                avatar=avatar(identity["avatarUrl"]), signal=latest_signal(api,events[0] if events else None,now),
                commit_days=commit_days(api,days,now), langs=langs, colors=colors, featured=featured, demo=False)
