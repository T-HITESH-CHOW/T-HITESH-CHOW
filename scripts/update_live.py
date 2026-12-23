#!/usr/bin/env python3
"""Fetch public GitHub data, cache it in data/live.json and rebuild the assets.

Run by GitHub Actions on a schedule, or by hand:
    GITHUB_TOKEN=<token> python scripts/update_live.py
If the token is missing, the script tries `gh auth token` locally.

The profile must stay valid when the GitHub API rate-limits or fails:
each failed part reuses the last good data in data/live.json. If there is no
good data, the generated SVG shows an honest "unavailable" message instead of
made-up numbers.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LIVE_PATH = DATA / "live.json"
PROJECTS_PATH = DATA / "projects.json"

OWNER = "T-HITESH-CHOW"
PROFILE_REPO = "T-HITESH-CHOW"
API = "https://api.github.com"
GRAPHQL = "https://api.github.com/graphql"
TIMEOUT = 25


def log(msg: str) -> None:
    print(msg, flush=True)


def get_token() -> str | None:
    for env_key in ("GITHUB_TOKEN", "GH_TOKEN"):
        value = os.environ.get(env_key)
        if value:
            return value.strip()
    exe = shutil.which("gh")
    if exe:
        try:
            proc = subprocess.run([exe, "auth", "token"], capture_output=True, text=True, timeout=10)
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        except Exception:  # noqa: BLE001
            pass
    return None


def api(url: str, token: str | None, method: str = "GET", payload: dict | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-live-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode()), None
    except urllib.error.HTTPError as exc:
        return None, f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return None, str(exc)[:160]


def fetch_contributions(token: str | None):
    if not token:
        return None, "no token"
    query = (
        "query($login:String!){user(login:$login){contributionsCollection{"
        "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    )
    data, err = api(GRAPHQL, token, "POST", {"query": query, "variables": {"login": OWNER}})
    if err:
        return None, err
    if not isinstance(data, dict) or data.get("errors"):
        return None, "graphql error"
    try:
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = [
            [{"date": d["date"], "count": int(d["contributionCount"])} for d in week["contributionDays"]]
            for week in cal["weeks"]
        ]
        return {"total": int(cal["totalContributions"]), "weeks": weeks}, None
    except Exception as exc:  # noqa: BLE001
        return None, f"parse: {exc}"


def parse_iso(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def load_json(path: pathlib.Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        return default


def project_status(repo_info: dict | None, manual: str | None, now: dt.datetime):
    if repo_info is None:
        if manual:
            return str(manual), "manual"
        return "NO PUBLIC REPO", "none"
    if repo_info.get("archived"):
        return "ARCHIVED", "muted"
    pushed = parse_iso(repo_info.get("pushed_at"))
    if pushed is None:
        return "UPDATE DATE UNKNOWN", "muted"
    days = max(0, (now.date() - pushed.date()).days)
    if days == 0:
        return "ACTIVE · PUSHED TODAY", "active"
    if days <= 30:
        return f"ACTIVE · UPDATED {days}D AGO", "active"
    return f"UPDATED {pushed.date().isoformat()}", "muted"


def project_meta(repo_info: dict | None) -> str:
    if not repo_info:
        return ""
    parts = []
    if repo_info.get("language"):
        parts.append(str(repo_info["language"]).upper())
    if isinstance(repo_info.get("stargazers_count"), (int, float)):
        stars = int(repo_info["stargazers_count"])
        parts.append(f"{stars} STAR" + ("S" if stars != 1 else ""))
    pushed = parse_iso(repo_info.get("pushed_at"))
    if pushed:
        parts.append("PUSHED " + pushed.date().isoformat())
    return " · ".join(parts)


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    old = load_json(LIVE_PATH, {})
    if not isinstance(old, dict):
        old = {}
    cfg = load_json(PROJECTS_PATH, {"projects": []})
    cfg_projects = cfg.get("projects") if isinstance(cfg, dict) else []
    if not isinstance(cfg_projects, list):
        cfg_projects = []
    repo_display = {}
    for p in cfg_projects:
        if isinstance(p, dict) and p.get("repo") and p.get("name"):
            repo_display[str(p["repo"]).lower()] = str(p["name"])

    token = get_token()
    log("Token: " + ("GitHub token found" if token else "none (unauthenticated requests)"))

    # profile
    user, err = api(f"{API}/users/{OWNER}", token)
    if err:
        warnings.append(f"user: {err}")
        user = old.get("user")
    if isinstance(user, dict):
        user = {k: user.get(k) for k in ("login", "name", "public_repos", "followers", "following", "html_url")}
    else:
        user = None

    # public repositories
    repos, err = api(f"{API}/users/{OWNER}/repos?per_page=100&sort=pushed", token)
    if err:
        warnings.append(f"repos: {err}")
        repos = old.get("repos")
    repo_fields = ("name", "html_url", "description", "language", "stargazers_count",
                   "forks_count", "archived", "fork", "pushed_at", "updated_at")
    if isinstance(repos, list):
        repos = [{k: r.get(k) for k in repo_fields} for r in repos if isinstance(r, dict)]
    else:
        repos = None

    # languages across public repositories
    old_lang_bytes = old.get("language_bytes") if isinstance(old.get("language_bytes"), dict) else {}
    lang_bytes = None
    if repos is not None:
        lang_bytes = {}
        failed = 0
        for r in repos[:15]:
            name = r.get("name")
            if not name:
                continue
            langs, lang_err = api(f"{API}/repos/{OWNER}/{name}/languages", token)
            if lang_err or not isinstance(langs, dict):
                failed += 1
                continue
            for key, value in langs.items():
                try:
                    lang_bytes[key] = lang_bytes.get(key, 0) + int(value)
                except (TypeError, ValueError):
                    continue
        if failed:
            warnings.append(f"languages: {failed} repo call(s) failed")
        if not lang_bytes:
            lang_bytes = old_lang_bytes or None
    else:
        lang_bytes = old_lang_bytes or None

    if lang_bytes:
        total_bytes = sum(lang_bytes.values())
        languages = [
            {"name": k, "bytes": v, "percent": round(v * 100.0 / total_bytes, 1)}
            for k, v in sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
            if v > 0 and total_bytes > 0
        ]
    else:
        languages = []

    # contributions calendar
    contributions, err = fetch_contributions(token)
    if err:
        warnings.append(f"contributions: {err}")
        contributions = old.get("contributions") if isinstance(old.get("contributions"), dict) else None

    # recent public commits across project repos
    recent_commits = None
    if repos is not None:
        found = []
        failed = 0
        for r in repos:
            name = r.get("name")
            if not name or r.get("fork") or name == PROFILE_REPO:
                continue
            items, commit_err = api(f"{API}/repos/{OWNER}/{name}/commits?per_page=2", token)
            if commit_err or not isinstance(items, list):
                failed += 1
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                commit = item.get("commit") if isinstance(item.get("commit"), dict) else {}
                message = " ".join(str(commit.get("message") or "").split())[:100]
                date = (commit.get("committer") or {}).get("date") or (commit.get("author") or {}).get("date") or ""
                if message and date:
                    found.append({
                        "repo": repo_display.get(name.lower(), name),
                        "message": message,
                        "date": date,
                        "url": item.get("html_url") or r.get("html_url"),
                    })
        if failed:
            warnings.append(f"commits: {failed} repo call(s) failed")
        found.sort(key=lambda c: c["date"], reverse=True)
        if found:
            recent_commits = found[:4]
        else:
            recent_commits = old.get("recent_commits") if isinstance(old.get("recent_commits"), list) else []
    else:
        recent_commits = old.get("recent_commits") if isinstance(old.get("recent_commits"), list) else []

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)

    # project cards: status comes from live repo data, manual config only when there is no repo
    repo_map = {str(r.get("name") or "").lower(): r for r in (repos or [])}
    old_by_name = {p.get("name"): p for p in (old.get("projects") or []) if isinstance(p, dict)}
    projects = []
    for p in cfg_projects:
        if not isinstance(p, dict):
            continue
        name = str(p.get("name") or "PROJECT")
        repo_key = str(p.get("repo") or "").strip()
        manual = p.get("manual_status") or None
        if repos is None and name in old_by_name:
            projects.append(old_by_name[name])
            continue
        info = repo_map.get(repo_key.lower()) if repo_key else None
        if repos is None:
            status, state = (str(manual), "manual") if manual else ("STATUS UNAVAILABLE", "unknown")
        else:
            status, state = project_status(info, manual, now)
        pushed = parse_iso(info.get("pushed_at")) if info else None
        projects.append({
            "name": name,
            "repo": repo_key or None,
            "href": info.get("html_url") if info else None,
            "description": str(p.get("description") or ""),
            "status": status,
            "status_state": state,
            "meta": project_meta(info) if info else ("MANUAL STATUS" if state == "manual" else ""),
            "language": info.get("language") if info else None,
            "stars": int(info.get("stargazers_count") or 0) if info else None,
            "forks": int(info.get("forks_count") or 0) if info else None,
            "pushed_at": pushed.date().isoformat() if pushed else None,
        })

    if repos is not None:
        stars = sum(int(r.get("stargazers_count") or 0) for r in repos)
    elif isinstance(old.get("repos"), list):
        stars = sum(int(r.get("stargazers_count") or 0) for r in old["repos"] if isinstance(r, dict))
    else:
        stars = None

    totals = {
        "contributions": contributions.get("total") if isinstance(contributions, dict) else None,
        "public_repos": user.get("public_repos") if isinstance(user, dict) else (len(repos) if isinstance(repos, list) else None),
        "stars": stars,
        "followers": user.get("followers") if isinstance(user, dict) else None,
        "following": user.get("following") if isinstance(user, dict) else None,
    }

    live = {
        "schema": 1,
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "generated_label": now.strftime("%Y-%m-%d %H:%M UTC"),
        "partial": bool(warnings),
        "warnings": warnings[:10],
        "user": user,
        "repos": repos,
        "contributions": contributions,
        "language_bytes": lang_bytes,
        "languages": languages,
        "recent_commits": recent_commits or [],
        "totals": totals,
        "projects": projects,
    }
    # If nothing in the public data changed, keep the old sync time so the
    # scheduled run does not create a commit just for a new timestamp.
    skip_keys = ("generated_at", "generated_label", "warnings", "partial")
    if old:
        old_data = {k: v for k, v in old.items() if k not in skip_keys}
        new_data = {k: v for k, v in live.items() if k not in skip_keys}
        if new_data == old_data:
            for key in skip_keys:
                if key in old:
                    live[key] = old[key]
            log("No new public GitHub changes; keeping cached data and sync time.")

    LIVE_PATH.write_text(json.dumps(live, indent=1, ensure_ascii=False) + "\n")
    log(f"Wrote data/live.json ({LIVE_PATH.stat().st_size / 1024:.1f} KB) at {live['generated_at']}")

    sys.path.insert(0, str(ROOT / "scripts"))
    import generate_assets  # noqa: E402
    generate_assets.generate_all()

    for warning in warnings:
        log("WARN: " + warning)
    log("Live update complete. partial=" + str(live["partial"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
