"""Fetch live GitHub metrics and update stats SVGs and README.md counts.

Uses PROFILE_STATS_TOKEN, then GITHUB_TOKEN, then local `gh auth token`.
"""
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

from build_assets import THEMES, save, stats

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "kanak2606")
EXCLUDED_REPOS = {LOGIN.lower(), "kanak-poddar"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    publicRepos: repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      nodes { name }
    }
    privateRepos: repositories(privacy: PRIVATE, ownerAffiliations: OWNER) {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""


def get_token():
    for var in ("PROFILE_STATS_TOKEN", "GITHUB_TOKEN"):
        val = os.environ.get(var, "").strip()
        if val:
            return val
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def fetch_metrics(token):
    payload = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{LOGIN}-profile-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")

    user = data["data"]["user"]
    contrib = user["contributionsCollection"]
    pub_nodes = user["publicRepos"]["nodes"]
    pub_projects = sum(1 for r in pub_nodes if r["name"].lower() not in EXCLUDED_REPOS)

    return {
        "total_contributions": contrib["contributionCalendar"]["totalContributions"],
        "public_commits": contrib["totalCommitContributions"],
        "private_contributions": contrib["restrictedContributionsCount"],
        "new_repos": contrib["totalRepositoryContributions"],
        "public_projects": pub_projects,
        "private_repos": user["privateRepos"]["totalCount"],
        "since_year": user["createdAt"][:4],
    }


def update_readme(m):
    text = README.read_text(encoding="utf-8")
    text = re.sub(
        r"(img\.shields\.io/badge/public%20projects-)\d+(-2DD4BF)",
        rf"\g<1>{m['public_projects']}\g<2>",
        text,
    )
    text = re.sub(
        r'(<img src="./assets/stats-light\.svg" alt=")[^"]*(")',
        rf"\g<1>{m['total_contributions']} contributions in the last 12 months, "
        rf"{m['public_projects']} public projects, on GitHub since {m['since_year']}\g<2>",
        text,
    )
    text = re.sub(
        r"<b>\d+ private contributions</b> across \d+ private repositories in the last 12 months",
        f"<b>{m['private_contributions']} private contributions</b> across "
        f"{m['private_repos']} private repositories in the last 12 months",
        text,
    )
    README.write_text(text, encoding="utf-8")


def main():
    token = get_token()
    m = fetch_metrics(token)
    for theme in THEMES:
        save("stats", theme, stats(theme, m))
    update_readme(m)
    print(
        f"Updated metrics: {m['total_contributions']} contributions "
        f"({m['public_commits']} public, {m['private_contributions']} private, {m['new_repos']} new), "
        f"{m['public_projects']} public projects, {m['private_repos']} private repos."
    )


if __name__ == "__main__":
    main()
