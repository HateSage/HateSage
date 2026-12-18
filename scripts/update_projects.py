"""Rewrite the Recently Updated table in README.md from HateSage's public repos.

Sorted by last push, so any push to a public repo surfaces on the profile
at the next scheduled run. Fails loudly if the markers are missing, instead
of silently doing nothing.
"""
import json
import os
import re
import sys
import urllib.request

USER = "HateSage"
# Profile repo itself + old learning projects kept off the profile.
# New public repos appear automatically; add a name here to hide one.
SKIP = {
    USER.lower(),
    "banking_system",
    "to-do-app",
    "trivia-game",
    "weather-cli-app",
    "expense-tracker",
    "go-reloaded",
}
MAX = 6
START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"


def fetch_repos():
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "HateSage-profile-readme-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos"
        "?per_page=100&sort=pushed&direction=desc",
        headers=headers,
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def clean(text, limit=90):
    text = (text or "—").replace("|", "/").replace("\n", " ").strip()
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def main():
    repos = [
        r
        for r in fetch_repos()
        if not r["private"]
        and not r["fork"]
        and not r["archived"]
        and r["name"].lower() not in SKIP
    ][:MAX]

    rows = [
        "| Project | What it does | Language | ⭐ | Last push |",
        "|---|---|---|---|---|",
    ]
    for r in repos:
        name = r["name"].replace("-", " ").replace("_", " ").title()
        pushed = (r.get("pushed_at") or "")[:10] or "—"
        rows.append(
            f"| 🚀 [**{name}**]({r['html_url']}) "
            f"| {clean(r.get('description'))} "
            f"| {r.get('language') or '—'} "
            f"| {r['stargazers_count']} "
            f"| {pushed} |"
        )
    table = "\n".join(rows)

    path = "README.md"
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if START not in text or END not in text:
        sys.exit(
            f"ERROR: {START} / {END} markers missing from README.md — "
            "auto-update section was removed; restore the markers."
        )
    new_text, count = re.subn(
        re.escape(START) + r".*?" + re.escape(END),
        f"{START}\n{table}\n{END}",
        text,
        flags=re.S,
    )
    if count != 1:
        sys.exit(f"ERROR: expected exactly 1 marker block, replaced {count}.")
    if new_text != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_text)
        print("README.md updated:")
    else:
        print("No changes:")
    print(table)


if __name__ == "__main__":
    main()
