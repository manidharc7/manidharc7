#!/usr/bin/env python3
"""Collect the numbers the profile cards show, from the public GitHub API, into data/github.json.

Counts only your own (non-fork, non-empty) repositories. Set GITHUB_TOKEN to avoid rate limits.
"""
import datetime
import json
import os

import requests

USER = os.environ.get("GH_PROFILE_USER", "manidharc7")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "github.json")

# Markup and build files say little about what someone writes, so they stay out of the language bar.
SKIP_LANGS = {"HTML", "CSS", "Dockerfile", "Makefile", "Batchfile", "Procfile"}

session = requests.Session()
session.headers["Accept"] = "application/vnd.github+json"
if os.environ.get("GITHUB_TOKEN"):
    session.headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"


def get(url):
    r = session.get(url, timeout=30)
    r.raise_for_status()
    return r.json()


def main():
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
             if not r["fork"] and r["size"] > 0]

    languages, notebooks, seen = {}, 0, set()
    for repo in repos:
        langs = get(repo["languages_url"])
        fingerprint = tuple(sorted(langs.items()))
        if fingerprint in seen:  # an identical copy of another repo (e.g. a re-uploaded assignment)
            continue
        seen.add(fingerprint)
        if "Jupyter Notebook" in langs:
            notebooks += 1
        for lang, size in langs.items():
            if lang in SKIP_LANGS or lang == "Jupyter Notebook":
                continue
            languages[lang] = languages.get(lang, 0) + size

    out = {
        "user": USER,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "public_repos": len(repos),
        "notebook_repos": notebooks,
        "live_apps": sorted(r["homepage"] for r in repos if r.get("homepage")),
        "stars": {r["name"]: r["stargazers_count"] for r in repos},
        "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1])),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"wrote data/github.json: {len(repos)} repos, {len(languages)} languages, {len(out['live_apps'])} live apps")


if __name__ == "__main__":
    main()
