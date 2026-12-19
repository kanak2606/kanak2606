"""Fetch live GitHub metrics, regenerate all animated SVG assets, and update README.md.

Supports:
  --check-only   Check if GitHub activity fingerprint changed since .github/activity-state.json
                 (writes `changed=true|false` to GITHUB_OUTPUT when running in GitHub Actions).
  --trigger STR  Optional human-readable trigger label (e.g. "push -> kanak2606/nexusflow").
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from build_assets import IST, LANG_PALETTE, fmt_iso_short, fmt_ist, generate_all
from enhance_snake import compute_stats

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
STATE_FILE = ROOT / ".github" / "activity-state.json"
LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "kanak2606")
EXCLUDED_REPOS = {LOGIN.lower(), "kanak-poddar"}
MONTH_NAMES = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        isPrivate
        pushedAt
        updatedAt
        createdAt
        stargazerCount
        forkCount
        primaryLanguage { name color }
        defaultBranchRef {
          target {
            ... on Commit {
              history { totalCount }
              committedDate
              messageHeadline
            }
          }
        }
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            weekday
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""


def get_token() -> str:
    for var in ("PROFILE_STATS_TOKEN", "GITHUB_TOKEN"):
        val = os.environ.get(var, "").strip()
        if val:
            return val
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def github_graphql(token: str, login: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-profile-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


TODAY_COMMITS_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      restrictedContributionsCount
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
    }
  }
}
"""


def fetch_today_commits(token: str, login: str, day_iso: str) -> dict | None:
    payload = json.dumps(
        {
            "query": TODAY_COMMITS_QUERY,
            "variables": {
                "login": login,
                "from": f"{day_iso}T00:00:00Z",
                "to": f"{day_iso}T23:59:59Z",
            },
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-profile-updater",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            return None
        return data["data"]["user"]["contributionsCollection"]
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, TypeError):
        return None


def fetch_latest_public_event(token: str, login: str) -> dict | None:
    req = urllib.request.Request(
        f"https://api.github.com/users/{login}/events?per_page=5",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{login}-profile-updater",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            events = json.loads(resp.read().decode("utf-8"))
        for ev in events:
            repo_name = (ev.get("repo") or {}).get("name", "")
            # Ignore automated sync commits on the profile repo itself
            if repo_name.lower() == f"{login.lower()}/{login.lower()}" and ev.get("type") == "PushEvent":
                commits = (ev.get("payload") or {}).get("commits") or []
                if commits and all("[skip ci]" in (c.get("message") or "") for c in commits):
                    continue
            return {
                "id": str(ev.get("id", "")),
                "type": ev.get("type", ""),
                "repo": repo_name,
                "created_at": ev.get("created_at", ""),
            }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None
    return None


def compute_monthly_series(calendar: dict) -> list[tuple[str, int]]:
    buckets: dict[str, int] = defaultdict(int)
    for w in calendar.get("weeks", []):
        for d in w.get("contributionDays", []):
            ym = d["date"][:7]
            buckets[ym] += int(d["contributionCount"])
    keys = sorted(buckets.keys())[-12:]
    return [(MONTH_NAMES[int(k[5:7])], buckets[k]) for k in keys]


def build_metrics(
    user: dict,
    latest_event: dict | None,
    trigger_label: str,
    today_breakdown: dict | None = None,
) -> tuple[dict, str]:
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    cal_stats = compute_stats(cal)

    repo_nodes = user["repositories"]["nodes"]
    repos_by_name: dict[str, dict] = {}
    recent_public_repos: list[dict] = []
    public_projects = 0
    private_repos = 0
    total_all_commits = 0
    total_public_commits = 0
    lang_totals: dict[str, dict] = {}

    fingerprint_repos = []

    for node in repo_nodes:
        name = node["name"]
        is_private = bool(node["isPrivate"])
        target = (node.get("defaultBranchRef") or {}).get("target") or {}
        commits = int((target.get("history") or {}).get("totalCount") or 0)
        stars = int(node.get("stargazerCount") or 0)
        forks = int(node.get("forkCount") or 0)
        pushed_at = node.get("pushedAt") or ""
        total_all_commits += commits

        if name.lower() != LOGIN.lower():
            fingerprint_repos.append((name if not is_private else f"priv:{len(fingerprint_repos)}", pushed_at, commits, stars))

        if is_private:
            private_repos += 1
            continue

        total_public_commits += commits
        langs = [
            {
                "name": edge["node"]["name"],
                "size": int(edge["size"]),
                "color": edge["node"].get("color") or LANG_PALETTE.get(edge["node"]["name"], "#818CF8"),
            }
            for edge in (node.get("languages") or {}).get("edges", [])
        ]

        info = {
            "name": name,
            "description": node.get("description") or "",
            "pushed_at": pushed_at,
            "stars": stars,
            "forks": forks,
            "commits": commits,
            "lang": (node.get("primaryLanguage") or {}).get("name"),
            "langs": langs,
            "last_commit_msg": target.get("messageHeadline") or "",
        }
        repos_by_name[name] = info

        if name.lower() not in EXCLUDED_REPOS:
            public_projects += 1
            recent_public_repos.append(info)
            for l in langs:
                entry = lang_totals.setdefault(l["name"], {"name": l["name"], "size": 0, "color": l["color"]})
                entry["size"] += l["size"]

    total_lang_bytes = sum(v["size"] for v in lang_totals.values()) or 1
    top_languages = sorted(
        lang_totals.values(),
        key=lambda x: (x["name"] == "Python", x["size"]),
        reverse=True,
    )
    for l in top_languages:
        l["pct"] = (l["size"] / total_lang_bytes) * 100.0

    latest_project = recent_public_repos[0] if recent_public_repos else {
        "name": "nexusflow",
        "commits": 0,
        "stars": 0,
        "lang": "JavaScript",
        "pushed_at": "",
        "last_commit_msg": "live sync active",
    }

    now_utc = datetime.now(timezone.utc)
    if not trigger_label:
        if latest_event and latest_event.get("repo"):
            ev_type = latest_event["type"].replace("Event", "").lower()
            trigger_label = f"{ev_type} -> {latest_event['repo']}"
        else:
            trigger_label = f"sync -> {latest_project['name']}"

    today_date = str(cal_stats["today"].get("date") or now_utc.astimezone(IST).strftime("%Y-%m-%d"))
    today_count = int(cal_stats["today"]["contributionCount"])
    if today_breakdown:
        today_public_commits = int(today_breakdown.get("totalCommitContributions") or 0)
        today_private_contribs = int(today_breakdown.get("restrictedContributionsCount") or 0)
        today_commits = today_public_commits + today_private_contribs
    else:
        today_public_commits = today_count
        today_private_contribs = 0
        today_commits = today_count

    metrics = {
        "total_contributions": int(cal["totalContributions"]),
        "public_commits": int(contrib["totalCommitContributions"]),
        "private_contributions": int(contrib["restrictedContributionsCount"]),
        "new_repos": int(contrib["totalRepositoryContributions"]),
        "issue_contributions": int(contrib.get("totalIssueContributions") or 0),
        "pr_contributions": int(contrib.get("totalPullRequestContributions") or 0),
        "public_projects": public_projects,
        "private_repos": private_repos,
        "total_repos": int(user["repositories"]["totalCount"]),
        "total_all_commits": total_all_commits,
        "total_public_commits": total_public_commits,
        "followers": int((user.get("followers") or {}).get("totalCount") or 0),
        "since_year": user["createdAt"][:4],
        "today_date": today_date,
        "today_count": today_count,
        "today_commits": today_commits,
        "today_public_commits": today_public_commits,
        "today_private_contribs": today_private_contribs,
        "last7_total": int(cal_stats["last7_total"]),
        "current_streak": int(cal_stats["current_streak"]),
        "longest_streak": int(cal_stats["longest_streak"]),
        "best_day_count": int(cal_stats["best_day"]["contributionCount"]),
        "latest_project": latest_project,
        "top_languages": top_languages,
        "monthly_series": compute_monthly_series(cal),
        "recent_public_repos": recent_public_repos,
        "repos_by_name": repos_by_name,
        "updated_utc": now_utc,
        "trigger_label": trigger_label,
    }

    fp_payload = {
        "total_contributions": metrics["total_contributions"],
        "public_commits": metrics["public_commits"],
        "private_contributions": metrics["private_contributions"],
        "today_date": metrics["today_date"],
        "today_commits": metrics["today_commits"],
        "today_public_commits": metrics["today_public_commits"],
        "new_repos": metrics["new_repos"],
        "public_projects": metrics["public_projects"],
        "private_repos": metrics["private_repos"],
        "total_repos": metrics["total_repos"],
        "followers": metrics["followers"],
        "repos": fingerprint_repos,
        "latest_event_id": (latest_event or {}).get("id", ""),
    }
    fingerprint = hashlib.sha256(json.dumps(fp_payload, sort_keys=True).encode("utf-8")).hexdigest()
    return metrics, fingerprint


def shield_encode(text: str) -> str:
    return urllib.parse.quote(text.replace("-", "--").replace("_", "__"), safe="")


def update_readme(m: dict) -> None:
    text = README.read_text(encoding="utf-8")
    now_utc: datetime = m["updated_utc"]
    cache_v = int(now_utc.timestamp())
    ist_full, ist_short, _ = fmt_ist(now_utc)
    utc_full = now_utc.strftime("%b %d, %Y · %H:%M UTC")
    latest = m["latest_project"]
    latest_name = latest["name"]
    latest_date = fmt_iso_short(latest.get("pushed_at"))
    trig = m["trigger_label"]

    # 1. Badges
    updated_badge_val = shield_encode(ist_short)
    text = re.sub(
        r"https://img\.shields\.io/badge/last%20updated-[^\"')]+",
        f"https://img.shields.io/badge/last%20updated-{updated_badge_val}-2DD4BF?style=flat-square&logo=githubactions&logoColor=white",
        text,
    )
    latest_badge_val = shield_encode(f"{latest_name} · {latest['commits']} commits")
    text = re.sub(
        r'(<a href="https://github\.com/' + re.escape(LOGIN) + r'/[^"]*"><img src=")https://img\.shields\.io/badge/latest%20push-[^"]*(")',
        rf'\g<1>https://img.shields.io/badge/latest%20push-{latest_badge_val}-818CF8?style=flat-square&logo=git&logoColor=white\g<2>',
        text,
    )
    text = re.sub(
        r'(<a href="https://github\.com/' + re.escape(LOGIN) + r'/[^"]*">)(<img src="https://img\.shields\.io/badge/latest%20push-)',
        rf'<a href="https://github.com/{LOGIN}/{latest_name}">\2',
        text,
    )
    text = re.sub(
        r"(img\.shields\.io/badge/public%20projects-)\d+(-2DD4BF)",
        rf"\g<1>{m['public_projects']}\g<2>",
        text,
    )
    today_commits = int(m.get("today_commits", m.get("today_count", 0)))
    commit_word = "commit" if today_commits == 1 else "commits"
    today_badge_color = "3FB950" if today_commits > 0 else "818CF8"
    today_badge_url = (
        f"https://img.shields.io/badge/commits%20today-{today_commits}-{today_badge_color}"
        "?style=flat-square&logo=git&logoColor=white"
    )
    if "img.shields.io/badge/commits%20today-" in text:
        text = re.sub(
            r"https://img\.shields\.io/badge/commits%20today-[^\"')]+",
            today_badge_url,
            text,
        )
    else:
        badge_anchor = f'  <a href="https://github.com/{LOGIN}?tab=overview"><img src="{today_badge_url}" alt="Commits today" /></a>\n'
        text = re.sub(
            r'(<a href="https://github\.com/' + re.escape(LOGIN) + r'/[^"]*"><img src="https://img\.shields\.io/badge/latest%20push-[^"]*" alt="Latest push" /></a>\r?\n)',
            r"\1" + badge_anchor,
            text,
        )

    # 2. Live sync status line
    sync_line = (
        f"<!-- LIVE-SYNC-BAR:START -->\n"
        f'<p align="center"><sub>⚡ <b>Real-time sync</b> · Last updated: <b>{ist_full}</b> '
        f'(<code>{utc_full}</code>) · Today: <b>{today_commits} {commit_word}</b> · Latest push: <a href="https://github.com/{LOGIN}/{latest_name}"><b>{latest_name}</b></a> '
        f'({latest_date}) · Trigger: <code>{trig}</code></sub></p>\n'
        f"<!-- LIVE-SYNC-BAR:END -->"
    )
    if "<!-- LIVE-SYNC-BAR:START -->" in text:
        text = re.sub(
            r"<!-- LIVE-SYNC-BAR:START -->.*?<!-- LIVE-SYNC-BAR:END -->",
            sync_line,
            text,
            flags=re.S,
        )

    # 3. Alt texts & private summary
    text = re.sub(
        r'(stats-light\.svg[^"]*" alt=")[^"]*(")',
        rf"\g<1>{m['total_contributions']} contributions in the last 12 months, "
        rf"{today_commits} commits today, "
        rf"{m['public_projects']} public projects, updated {ist_full}\g<2>",
        text,
    )
    text = re.sub(
        r"<b>\d+ private contributions</b> across \d+ private repositories in the last 12 months",
        f"<b>{m['private_contributions']} private contributions</b> across "
        f"{m['private_repos']} private repositories in the last 12 months",
        text,
    )

    # 4. Update live commit counts & updated dates on public project summaries
    repos = m["repos_by_name"]
    project_titles = [
        ("NexusFlow", "nexusflow", "2026", "JavaScript"),
        ("Manifest", "manifest", "2026", "Python · JavaScript"),
        ("Voice Assistant", "Voice-Assistant", "2023", "Python"),
        ("WhatsApp AI Bot", "Whatsapp-Chatbot-Openai-Twilio", "2023", "Python"),
        ("Movie Ratings Analysis", "Movie-Ratings-Dataset-Analysis-", "2023", "Jupyter"),
        ("Steel Price Regression", "Predicting-Steel-Item-Prices-A-Regression-Analysis-using-Daily-Offers-Dataset", "2023", "Jupyter"),
        ("Superstore &amp; Food Demand Analysis", "Superstore-Food-Data-Analysis", "2023", "Tableau"),
        ("Superstore & Food Demand Analysis", "Superstore-Food-Data-Analysis", "2023", "Tableau"),
    ]
    for title, rname, yr, lang_lbl in project_titles:
        info = repos.get(rname)
        if not info:
            continue
        pdate = fmt_iso_short(info.get("pushed_at"))
        pattern = re.compile(rf"(<summary><b>{re.escape(title)}</b>\s*—\s*[^<]+)&nbsp;.*?(</summary>)")
        replacement = (
            rf"\g<1>&nbsp;<code>{yr}</code> <code>{lang_lbl}</code> "
            rf"<code>{info['commits']} commits</code> <code>updated {pdate}</code>\g<2>"
        )
        text = pattern.sub(replacement, text)

    # 5. Cache-bust ALL raw.githubusercontent.com asset & snake SVG URLs
    text = re.sub(
        rf"(https://raw\.githubusercontent\.com/{re.escape(LOGIN)}/{re.escape(LOGIN)}/(?:main/assets|output)/[a-zA-Z0-9._-]+\.svg)(?:\?v=\d+)?",
        rf"\g<1>?v={cache_v}",
        text,
    )

    README.write_text(text, encoding="utf-8")


def write_github_output(changed: bool, fingerprint: str) -> None:
    out_path = os.environ.get("GITHUB_OUTPUT")
    if out_path:
        with open(out_path, "a", encoding="utf-8") as fh:
            fh.write(f"changed={'true' if changed else 'false'}\n")
            fh.write(f"fingerprint={fingerprint}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Update live GitHub profile metrics, SVGs, and README.")
    parser.add_argument("--check-only", action="store_true", help="Exit without regenerating if fingerprint unchanged")
    parser.add_argument("--trigger", default=os.environ.get("TRIGGER_SOURCE", ""), help="Trigger label")
    args = parser.parse_args()

    token = get_token()
    user = github_graphql(token, LOGIN)
    cal_stats = compute_stats(user["contributionsCollection"]["contributionCalendar"])
    today_date = str(cal_stats["today"].get("date") or datetime.now(IST).strftime("%Y-%m-%d"))
    today_breakdown = fetch_today_commits(token, LOGIN, today_date)
    latest_event = fetch_latest_public_event(token, LOGIN)
    metrics, fingerprint = build_metrics(user, latest_event, args.trigger, today_breakdown)

    prev_fp = ""
    if STATE_FILE.exists():
        try:
            prev_fp = json.loads(STATE_FILE.read_text(encoding="utf-8")).get("fingerprint", "")
        except (json.JSONDecodeError, OSError):
            prev_fp = ""

    changed = fingerprint != prev_fp
    write_github_output(changed, fingerprint)

    if args.check_only:
        print(f"Activity check: changed={changed} (fingerprint={fingerprint[:12]})")
        return

    generate_all(metrics)
    update_readme(metrics)

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(
            {
                "fingerprint": fingerprint,
                "updated_utc": metrics["updated_utc"].isoformat(),
                "trigger": metrics["trigger_label"],
                "total_contributions": metrics["total_contributions"],
                "today_date": metrics["today_date"],
                "today_commits": metrics["today_commits"],
                "latest_project": metrics["latest_project"]["name"],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        f"Updated live portfolio: {metrics['total_contributions']} contributions "
        f"({metrics['public_commits']} public, {metrics['private_contributions']} private, {metrics['new_repos']} new), "
        f"{metrics['today_commits']} commits today ({metrics['today_public_commits']} public, {metrics['today_private_contribs']} private), "
        f"{metrics['public_projects']} public projects, {metrics['private_repos']} private repos, "
        f"latest={metrics['latest_project']['name']} ({metrics['latest_project']['commits']} commits)."
    )


if __name__ == "__main__":
    main()
