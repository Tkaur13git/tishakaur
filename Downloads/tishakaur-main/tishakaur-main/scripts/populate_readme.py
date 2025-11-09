#!/usr/bin/env python3
"""
Populate README.md from MLH and GitHub usernames using `README_template.md`.

Usage:
  python scripts/populate_readme.py --mlh <mlh_username> --github <github_username> [--output README.md]

This script uses only the Python standard library. It attempts to fetch public profile
data from GitHub and the MLH public profile page and fills placeholders in
`README_template.md`. If a field can't be fetched it will leave a sensible default.
"""

from __future__ import annotations
import argparse
import json
import os
import re
import sys
from urllib import request, parse, error


def fetch_url(url: str, headers: dict | None = None, timeout: int = 10) -> str:
    req = request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode(errors="replace")


def fetch_github_user(username: str) -> dict:
    base = f"https://api.github.com/users/{parse.quote(username)}"
    try:
        body = fetch_url(base)
        user = json.loads(body)
    except Exception:
        return {}

    try:
        repos_body = fetch_url(base + "/repos?per_page=100")
        repos = json.loads(repos_body)
    except Exception:
        repos = []

    return {"user": user, "repos": repos}


def parse_mlh_page(username: str) -> dict:
    url = f"https://my.mlh.io/people/{parse.quote(username)}"
    try:
        html = fetch_url(url)
    except Exception:
        return {}

    # Try to extract name from <h1> or <title>
    name = None
    m = re.search(r"<h1[^>]*>([^<]+)</h1>", html, re.IGNORECASE)
    if m:
        name = m.group(1).strip()
    else:
        m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
        if m:
            name = m.group(1).split("|", 1)[0].strip()

    # Try to find a short bio/description: meta description or p.bio
    bio = None
    m = re.search(r"<meta\s+name=[\'\"]description[\'\"]\s+content=[\'\"]([^\n\"]+)[\'\"]", html, re.IGNORECASE)
    if m:
        bio = m.group(1).strip()
    else:
        m = re.search(r"<p[^>]*class=[\'\"]?bio[\'\"]?[^>]*>(.*?)</p>", html, re.IGNORECASE | re.DOTALL)
        if m:
            bio = re.sub(r"<[^>]+>", "", m.group(1)).strip()

    # collect any public projects or highlights heuristically
    highlights = []
    for m in re.finditer(r"<a[^>]+href=[\'\"](/people/[^\'\"]+)[\'\"][^>]*>([^<]+)</a>", html, re.IGNORECASE):
        # skip self-links; this is heuristic and optional
        pass

    return {"name": name or "", "bio": bio or "", "profile_url": url, "highlights": highlights}


def build_skills_from_repos(repos: list) -> str:
    lang_count: dict = {}
    for r in repos:
        lang = r.get("language") or "Unknown"
        lang_count[lang] = lang_count.get(lang, 0) + 1

    items = sorted(lang_count.items(), key=lambda kv: -kv[1])
    if not items:
        return "- Programming languages: (none detected)"

    out = []
    for lang, cnt in items[:8]:
        out.append(f"- {lang} ({cnt} repo{'s' if cnt!=1 else ''})")
    return "\n".join(out)


def build_projects_md(repos: list) -> str:
    if not repos:
        return "No public projects found."

    sorted_repos = sorted(repos, key=lambda r: r.get("stargazers_count", 0), reverse=True)
    lines = []
    for r in sorted_repos[:6]:
        name = r.get("name")
        desc = r.get("description") or ""
        stars = r.get("stargazers_count", 0)
        html_url = r.get("html_url")
        lines.append(f"- **[{name}]({html_url})** — {desc} ⭐ {stars}")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--mlh", required=True, help="MLH username (e.g. your MLH profile name)")
    p.add_argument("--github", required=True, help="GitHub username to pull projects from")
    p.add_argument("--role", default="Student", help="Role/Title to display (e.g. Student)")
    p.add_argument("--organization", default="University of Georgia Morehead College", help="Organization or school")
    p.add_argument("--education", default="University of Georgia Morehead College", help="Education line (school/degree)")
    p.add_argument("--years", default="2025 - Present", help="Years for education or role")
    p.add_argument("--linkedin", default="", help="LinkedIn profile URL")
    p.add_argument("--template", default="README_template.md", help="Path to the template file")
    p.add_argument("--output", default="README.md", help="Path to write final README")
    args = p.parse_args(argv)

    template_path = args.template
    if not os.path.isabs(template_path):
        # relative to repo root (script location parent)
        base = os.path.dirname(os.path.dirname(__file__))
        template_path = os.path.join(base, template_path)

    try:
        with open(template_path, "r", encoding="utf-8") as f:
            template = f.read()
    except Exception as e:
        print(f"Error: cannot read template {template_path}: {e}")
        return 2

    print("Fetching GitHub data...")
    gh = fetch_github_user(args.github)
    user = gh.get("user", {})
    repos = gh.get("repos", [])

    print("Fetching MLH data...")
    mlh = parse_mlh_page(args.mlh)

    replacements = {
        "{{name}}": mlh.get("name") or user.get("name") or args.github,
        "{{mlh_profile_url}}": mlh.get("profile_url", f"https://my.mlh.io/people/{args.mlh}"),
        # use a simple shield for MLH profile (not official)
        "{{mlh_badge_url}}": f"https://img.shields.io/badge/MLH-Profile-blue",
        "{{github_username}}": args.github,
        "{{tagline}}": user.get("bio") or mlh.get("bio") or "Building cool things. Open to collab.",
        "{{short_bio}}": mlh.get("bio") or user.get("bio") or "",
        "{{role}}": args.role or user.get("company") or "",
        "{{organization}}": args.organization or user.get("company") or "",
        "{{education}}": args.education,
        "{{years}}": args.years,
        "{{skills}}": build_skills_from_repos(repos),
        "{{projects}}": build_projects_md(repos),
        "{{mlh_highlights}}": "\n".join(mlh.get("highlights", [])) or "See my MLH profile for more details.",
        "{{email}}": user.get("email") or "",
        "{{website}}": user.get("blog") or "",
        "{{linkedin}}": args.linkedin or "",
        "{{linkedin_url}}": args.linkedin or "",
        "{{linkedin_badge_url}}": f"https://img.shields.io/badge/LinkedIn-Profile-blue?logo=linkedin",
        "{{projects_table}}": build_projects_table(repos),
    }

    out = template
    for k, v in replacements.items():
        out = out.replace(k, v)

    # write output (relative to repo root)
    out_path = args.output
    if not os.path.isabs(out_path):
        out_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), out_path)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(out)

    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
