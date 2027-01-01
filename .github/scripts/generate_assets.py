#!/usr/bin/env python3
"""Generate dark/light SVG assets for the Crown350 GitHub profile README."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#161b22",
        "border": "#30363d",
        "text": "#e6edf3",
        "secondary": "#8b949e",
        "muted": "#6e7681",
        "blue": "#58a6ff",
        "amber": "#e3b341",
        "green": "#3fb950",
        "cat_body": "#e6edf3",
        "cat_inner": "#2b323b",
        "cat_stroke": "#8b949e",
        "cat_nose": "#8b949e",
        "cat_cheek": "#e3b341",
        "eye_spec": "#ffffff",
        "glow_opacity": "0.14",
        "bar_empty": "#21262d",
        "pill_bg": "#161b22",
        "pill_border": "#30363d",
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#f6f8fa",
        "border": "#d0d7de",
        "text": "#1f2328",
        "secondary": "#656d76",
        "muted": "#8c959f",
        "blue": "#0969da",
        "amber": "#bf8700",
        "green": "#1a7f37",
        "cat_body": "#f6f8fa",
        "cat_inner": "#d8dee4",
        "cat_stroke": "#656d76",
        "cat_nose": "#656d76",
        "cat_cheek": "#bf8700",
        "eye_spec": "#ffffff",
        "glow_opacity": "0.10",
        "bar_empty": "#ebedf0",
        "pill_bg": "#f6f8fa",
        "pill_border": "#d0d7de",
    },
}

SANS_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO_FONT = "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

HEADER_COPY: dict[str, dict[str, str]] = {
    "en": {
        "subtitle": "python · c# · typescript · desktop tools, web & webos/openwrt",
        "status": "chilling",
    },
    "ru": {
        "subtitle": "python · c# · typescript · утилиты, веб и webos / openwrt",
        "status": "chilling",
    },
}

STATS_COPY: dict[str, dict[str, str]] = {
    "en": {
        "activity_title": "activity · last 12 months",
        "contributions": "Contributions",
        "public_repos": "Public repos",
        "releases": "Releases",
        "active_days": "Active days",
        "spark_label": "last 16 weeks",
        "lang_title": "languages · own public repos",
        "other": "Other",
        "no_data": "no language data yet",
        "updated": "updated",
    },
    "ru": {
        "activity_title": "активность · за 12 месяцев",
        "contributions": "Контрибы",
        "public_repos": "Публичные репо",
        "releases": "Релизы",
        "active_days": "Активные дни",
        "spark_label": "16 недель",
        "lang_title": "языки · свои публичные репо",
        "other": "Другое",
        "no_data": "пока нет данных по языкам",
        "updated": "обновлено",
    },
}

LIVE_COPY: dict[str, dict[str, object]] = {
    "en": {
        "log_title": "git log · recent public commits",
        "rhythm_title": "coding rhythm · UTC+3",
        "no_commits": "no public commits yet",
        "buckets": ["00-06", "06-12", "12-18", "18-24"],
        "bucket_names": ["night", "morning", "day", "evening"],
        "tag_day_night": "daytime + late nights",
        "tag_night_owl": "night owl",
        "tag_daytime": "daytime coder",
        "tag_mixed": "mixed hours",
    },
    "ru": {
        "log_title": "git log · последние публичные коммиты",
        "rhythm_title": "время коммитов · UTC+3",
        "no_commits": "публичных коммитов пока нет",
        "buckets": ["00-06", "06-12", "12-18", "18-24"],
        "bucket_names": ["ночь", "утро", "день", "вечер"],
        "tag_day_night": "днём и по ночам",
        "tag_night_owl": "сова",
        "tag_daytime": "дневной режим",
        "tag_mixed": "в разное время",
    },
}

CAT_COPY: dict[str, dict[str, object]] = {
    "en": {
        "title": "cat.exe · interactive",
        "pets": "pets",
        "snacks": "snacks",
        "plays": "plays",
        "energy": "energy",
        "idle": "quiet right now · use the buttons below",
        "last": "last",
        "moods": {
            "chilling": "chilling",
            "purring": "purring",
            "fed": "well-fed",
            "playing": "playful",
            "sleeping": "napping",
        },
        "actions": {
            "pet": "pet",
            "feed": "snack",
            "play": "play",
        },
    },
    "ru": {
        "title": "cat.exe · интерактивный кот",
        "pets": "гладили",
        "snacks": "кормили",
        "plays": "играли",
        "energy": "энергия",
        "idle": "пока тихо · жми кнопки ниже",
        "last": "последним был",
        "moods": {
            "chilling": "чиллит",
            "purring": "мурчит",
            "fed": "сытый",
            "playing": "играет",
            "sleeping": "спит",
        },
        "actions": {
            "pet": "погладил",
            "feed": "покормил",
            "play": "поиграл",
        },
    },
}

GUESTBOOK_COPY: dict[str, dict[str, str]] = {
    "en": {
        "title": "guestbook · latest notes",
        "empty": "~ no notes yet. click \"Sign guestbook\" below to leave the first one.",
        "count_one": "1 note",
        "count_many": "{n} notes",
    },
    "ru": {
        "title": "гостевая · последние записи",
        "empty": "~ записей пока нет. нажми \"Оставить запись\" ниже, чтобы оставить первую.",
        "count_one": "1 запись",
        "count_many": "{n} записей",
    },
}

CELL_NAMES = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3"]

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
    ownPublic: repositories(
      first: 100
      privacy: PUBLIC
      isFork: false
      ownerAffiliations: OWNER
    ) {
      totalCount
      nodes {
        name
        releases {
          totalCount
        }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    allPublic: repositories(
      first: 100
      privacy: PUBLIC
      ownerAffiliations: OWNER
    ) {
      totalCount
    }
    recentRepos: repositories(
      first: 15
      privacy: PUBLIC
      isFork: false
      ownerAffiliations: OWNER
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      nodes {
        name
        defaultBranchRef {
          target {
            ... on Commit {
              history(first: 15) {
                nodes {
                  oid
                  messageHeadline
                  committedDate
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def default_state() -> dict:
    return {
        "cat": {
            "pets": 0,
            "snacks": 0,
            "plays": 0,
            "energy": 80,
            "mood": "chilling",
            "last_user": "",
            "last_action": "",
            "last_updated": "",
        },
        "ttt": {
            "board": ["", "", "", "", "", "", "", "", ""],
            "status": "playing",
            "last_move": "",
            "wins": 0,
            "losses": 0,
            "draws": 0,
        },
        "guestbook": [],
    }


def load_state(state_path: Path | None) -> dict:
    state = default_state()
    if state_path and state_path.exists():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                if isinstance(loaded.get("cat"), dict):
                    state["cat"].update(loaded["cat"])
                if isinstance(loaded.get("ttt"), dict):
                    ttt = loaded["ttt"]
                    board = ttt.get("board")
                    if isinstance(board, list) and len(board) == 9:
                        state["ttt"]["board"] = [c if c in ("", "X", "O") else "" for c in board]
                    for key in ("status", "last_move", "wins", "losses", "draws"):
                        if key in ttt:
                            state["ttt"][key] = ttt[key]
                if isinstance(loaded.get("guestbook"), list):
                    state["guestbook"] = [e for e in loaded["guestbook"] if isinstance(e, dict)][:20]
        except (OSError, json.JSONDecodeError):
            pass
    return state


def save_state(state_path: Path, state: dict) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def apply_cat_decay(state: dict, now_utc: dt.datetime | None = None) -> bool:
    cat = state["cat"]
    last_raw = str(cat.get("last_updated") or "").strip()
    if not last_raw:
        return False
    try:
        last_dt = dt.datetime.fromisoformat(last_raw.replace("Z", "+00:00"))
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return False

    now = now_utc or dt.datetime.now(dt.timezone.utc)
    elapsed_hours = (now - last_dt).total_seconds() / 3600.0
    changed = False

    if elapsed_hours > 36:
        if cat.get("mood") != "sleeping":
            cat["mood"] = "sleeping"
            changed = True
        new_energy = max(25, int(cat.get("energy", 80)) - 10)
        if new_energy != cat.get("energy"):
            cat["energy"] = new_energy
            changed = True
    elif elapsed_hours > 12:
        if cat.get("mood") in ("purring", "fed", "playing"):
            cat["mood"] = "chilling"
            changed = True
        new_energy = max(25, int(cat.get("energy", 80)) - 10)
        if new_energy != cat.get("energy"):
            cat["energy"] = new_energy
            changed = True

    return changed


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def trunc(text: str, limit: int) -> str:
    clean = " ".join(str(text).split())
    if len(clean) <= limit:
        return clean
    if limit <= 3:
        return clean[:limit]
    return clean[: limit - 3].rstrip() + "..."


def render_header_svg(lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    copy = HEADER_COPY[lang]
    gid = f"hdr-{lang}-{theme_name}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="176" viewBox="0 0 840 176" role="img" aria-label="Crown350">
  <defs>
    <clipPath id="{gid}-card-clip">
      <rect x="1" y="1" width="838" height="174" rx="12"/>
    </clipPath>
    <radialGradient id="{gid}-glow-blue" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['blue']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['blue']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{gid}-glow-amber" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['amber']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['amber']}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <g clip-path="url(#{gid}-card-clip)">
    <!-- Background -->
    <rect x="1" y="1" width="838" height="174" rx="12" fill="{t['bg']}"/>

    <!-- Top terminal chrome bar -->
    <rect x="1" y="1" width="838" height="30" fill="{t['surface']}"/>
    <line x1="1" y1="31" x2="839" y2="31" stroke="{t['border']}" stroke-width="1"/>
    <circle cx="20" cy="16" r="4" fill="{t['muted']}" opacity="0.55"/>
    <circle cx="34" cy="16" r="4" fill="{t['muted']}" opacity="0.40"/>
    <circle cx="48" cy="16" r="4" fill="{t['muted']}" opacity="0.28"/>
    <text x="820" y="20" text-anchor="end" font-family="{MONO_FONT}" font-size="11.5" fill="{t['muted']}">~/crown350</text>

    <!-- Soft heterochromia ambient glow behind cat -->
    <circle cx="712" cy="106" r="64" fill="url(#{gid}-glow-blue)"/>
    <circle cx="762" cy="106" r="64" fill="url(#{gid}-glow-amber)"/>
  </g>

  <!-- Card border -->
  <rect x="1" y="1" width="838" height="174" rx="12" fill="none" stroke="{t['border']}" stroke-width="1"/>

  <!-- Left terminal text block -->
  <text x="34" y="62" font-family="{MONO_FONT}" font-size="12" fill="{t['muted']}">~ $ whoami</text>
  <text x="34" y="102" font-family="{MONO_FONT}" font-size="32" font-weight="700" fill="{t['text']}">Crown350</text>
  <rect x="196" y="75" width="3" height="30" rx="1.5" fill="{t['blue']}">
    <animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;0.48;0.52;0.96;1" dur="1.15s" repeatCount="indefinite"/>
  </rect>
  <text x="34" y="128" font-family="{MONO_FONT}" font-size="13" fill="{t['secondary']}">{esc(copy['subtitle'])}</text>

  <!-- Status pill -->
  <g transform="translate(34, 141)">
    <rect x="0" y="0" width="88" height="22" rx="11" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
    <circle cx="14" cy="11" r="3.5" fill="{t['green']}">
      <animate attributeName="opacity" values="1;0.42;1" dur="2.6s" repeatCount="indefinite"/>
    </circle>
    <text x="25" y="14.5" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">{esc(copy['status'])}</text>
  </g>

  <!-- Right minimalist heterochromia cat head silhouette -->
  <g transform="translate(736, 108)">
    <!-- Subtle whiskers -->
    <g stroke="{t['cat_stroke']}" stroke-width="1.2" stroke-linecap="round" opacity="0.5">
      <line x1="-38" y1="6" x2="-58" y2="2"/>
      <line x1="-39" y1="12" x2="-59" y2="12"/>
      <line x1="-37" y1="18" x2="-55" y2="22"/>
      <line x1="38" y1="6" x2="58" y2="2"/>
      <line x1="39" y1="12" x2="59" y2="12"/>
      <line x1="37" y1="18" x2="55" y2="22"/>
    </g>

    <!-- Cat head + ears -->
    <path d="M -38 -4
             C -40 -14 -40 -26 -35 -41
             C -34 -44 -30 -44 -28 -42
             L -14 -28
             C -5 -31 5 -31 14 -28
             L 28 -42
             C 30 -44 34 -44 35 -41
             C 40 -26 40 -14 38 -4
             C 43 10 38 26 23 33
             C 12 38 -12 38 -23 33
             C -38 26 -43 10 -38 -4 Z"
          fill="{t['cat_body']}" stroke="{t['cat_stroke']}" stroke-width="1.5" stroke-linejoin="round"/>

    <!-- Inner ear triangles -->
    <path d="M -31 -14 L -30 -35 L -18 -23 Z" fill="{t['cat_inner']}" opacity="0.72"/>
    <path d="M 31 -14 L 30 -35 L 18 -23 Z" fill="{t['cat_inner']}" opacity="0.72"/>

    <!-- Heterochromia eyes: blue (left) and amber (right) -->
    <ellipse cx="-16" cy="2" rx="5.5" ry="6" fill="{t['blue']}">
      <animate attributeName="ry" values="6;6;0.6;6;6" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/>
    </ellipse>
    <circle cx="-18" cy="0" r="1.7" fill="{t['eye_spec']}" opacity="0.92">
      <animate attributeName="opacity" values="0.92;0.92;0;0.92;0.92" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/>
    </circle>

    <ellipse cx="16" cy="2" rx="5.5" ry="6" fill="{t['amber']}">
      <animate attributeName="ry" values="6;6;0.6;6;6" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/>
    </ellipse>
    <circle cx="14" cy="0" r="1.7" fill="{t['eye_spec']}" opacity="0.92">
      <animate attributeName="opacity" values="0.92;0.92;0;0.92;0.92" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/>
    </circle>

    <!-- Small nose + minimal mouth -->
    <path d="M -3.5 11.5 L 3.5 11.5 L 0 15.5 Z" fill="{t['cat_nose']}" opacity="0.85"/>
    <path d="M -7 18.5 Q -3.5 22.5 0 18 Q 3.5 22.5 7 18.5" fill="none" stroke="{t['cat_stroke']}" stroke-width="1.2" stroke-linecap="round" opacity="0.65"/>
  </g>
</svg>
"""


def render_ttt_tiles(out_dir: Path) -> None:
    def tile_svg(label: str, inner: str) -> str:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" '
            f'role="img" aria-label="{esc(label)}">\n'
            f'  <rect x="1" y="1" width="42" height="42" rx="8" fill="#161b22" stroke="#30363d" stroke-width="1.5"/>\n'
            f"  {inner}\n"
            f"</svg>\n"
        )

    write_text(
        out_dir / "ttt-x.svg",
        tile_svg(
            "X",
            '<g stroke="#58a6ff" stroke-width="4" stroke-linecap="round">'
            '<line x1="13" y1="13" x2="31" y2="31"/>'
            '<line x1="31" y1="13" x2="13" y2="31"/></g>',
        ),
    )
    write_text(
        out_dir / "ttt-o.svg",
        tile_svg(
            "O",
            '<circle cx="22" cy="22" r="9.5" fill="none" stroke="#e3b341" stroke-width="4"/>',
        ),
    )
    for cell in CELL_NAMES:
        write_text(
            out_dir / f"ttt-{cell.lower()}.svg",
            tile_svg(
                cell,
                f'<text x="22" y="26" text-anchor="middle" font-family="{MONO_FONT}" '
                f'font-size="11.5" fill="#6e7681">{cell}</text>',
            ),
        )


def fetch_github_stats(login: str, token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-profile-assets",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {body[:400]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL network error: {exc.reason}") from exc

    data = json.loads(raw)
    if data.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {json.dumps(data['errors'])[:400]}")

    user = (data.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user not found: {login}")
    return user


def compute_metrics(user: dict, login: str) -> dict:
    calendar = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = int(calendar.get("totalContributions") or 0)
    weeks = calendar.get("weeks") or []

    active_days = 0
    weekly_totals: list[int] = []
    for week in weeks:
        days = week.get("contributionDays") or []
        w_sum = 0
        for day in days:
            count = int(day.get("contributionCount") or 0)
            w_sum += count
            if count > 0:
                active_days += 1
        weekly_totals.append(w_sum)

    weekly_16 = weekly_totals[-16:]
    if len(weekly_16) < 16:
        weekly_16 = [0] * (16 - len(weekly_16)) + weekly_16

    own_nodes = (user.get("ownPublic") or {}).get("nodes") or []
    public_repos = int((user.get("allPublic") or {}).get("totalCount") or 0)
    total_releases = 0
    lang_bytes: dict[str, dict[str, object]] = {}

    for repo in own_nodes:
        if not repo:
            continue
        rel_count = int((repo.get("releases") or {}).get("totalCount") or 0)
        total_releases += rel_count

        repo_name = str(repo.get("name") or "")
        if repo_name.lower() == login.lower():
            continue

        edges = (repo.get("languages") or {}).get("edges") or []
        for edge in edges:
            size = int((edge or {}).get("size") or 0)
            node = (edge or {}).get("node") or {}
            name = str(node.get("name") or "").strip()
            color = str(node.get("color") or "#8b949e").strip() or "#8b949e"
            if not name or size <= 0:
                continue
            if name not in lang_bytes:
                lang_bytes[name] = {"name": name, "color": color, "bytes": 0}
            lang_bytes[name]["bytes"] = int(lang_bytes[name]["bytes"]) + size

    sorted_langs = sorted(lang_bytes.values(), key=lambda x: (-int(x["bytes"]), str(x["name"])))
    total_bytes = sum(int(item["bytes"]) for item in sorted_langs)

    top_langs = [dict(item) for item in sorted_langs[:6]]
    remainder = sum(int(item["bytes"]) for item in sorted_langs[6:])
    if total_bytes > 0 and remainder > 0 and (remainder / total_bytes) >= 0.005:
        top_langs.append({"name": "__OTHER__", "color": "#8b949e", "bytes": remainder})

    display_total = sum(int(item["bytes"]) for item in top_langs)
    for item in top_langs:
        item["pct"] = (int(item["bytes"]) / total_bytes * 100.0) if total_bytes > 0 else 0.0
        item["bar_frac"] = (int(item["bytes"]) / display_total) if display_total > 0 else 0.0

    # Collect recent commits for live telemetry card
    recent_commits: list[dict[str, str]] = []
    buckets = [0, 0, 0, 0]  # 00-06, 06-12, 12-18, 18-24 UTC+3
    recent_repos = (user.get("recentRepos") or {}).get("nodes") or []
    for repo in recent_repos:
        if not repo:
            continue
        rname = str(repo.get("name") or "")
        if rname.lower() == login.lower():
            continue
        history = (((repo.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}).get("nodes") or []
        for c in history:
            if not c:
                continue
            cdate_raw = str(c.get("committedDate") or "")
            oid = str(c.get("oid") or "")[:7]
            msg = str(c.get("messageHeadline") or "")
            if not cdate_raw or not oid:
                continue
            try:
                cdate = dt.datetime.fromisoformat(cdate_raw.replace("Z", "+00:00"))
                if cdate.tzinfo is None:
                    cdate = cdate.replace(tzinfo=dt.timezone.utc)
            except ValueError:
                continue
            hour_msk = (cdate + dt.timedelta(hours=3)).hour
            buckets[hour_msk // 6] += 1
            recent_commits.append(
                {
                    "date_iso": cdate.isoformat(),
                    "date_short": cdate.strftime("%b %d"),
                    "repo": rname,
                    "sha": oid,
                    "msg": msg,
                }
            )

    recent_commits.sort(key=lambda x: x["date_iso"], reverse=True)
    # Prioritize distinct repos first so the log shows variety
    picked: list[dict[str, str]] = []
    seen_repos: set[str] = set()
    used_keys: set[tuple[str, str]] = set()
    for c in recent_commits:
        if c["repo"] not in seen_repos:
            picked.append(c)
            seen_repos.add(c["repo"])
            used_keys.add((c["repo"], c["sha"]))
            if len(picked) >= 5:
                break
    if len(picked) < 5:
        for c in recent_commits:
            key = (c["repo"], c["sha"])
            if key not in used_keys:
                picked.append(c)
                used_keys.add(key)
                if len(picked) >= 5:
                    break

    return {
        "total_contribs": total_contribs,
        "public_repos": public_repos,
        "total_releases": total_releases,
        "active_days": active_days,
        "weekly_16": weekly_16,
        "languages": top_langs,
        "recent_commits": picked,
        "hour_buckets": buckets,
        "updated_date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
    }


def render_stats_svg(metrics: dict, lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    copy = STATS_COPY[lang]
    gid = f"st-{lang}-{theme_name}"

    metrics_grid = [
        (28, 66, str(metrics["total_contribs"]), copy["contributions"]),
        (214, 66, str(metrics["public_repos"]), copy["public_repos"]),
        (28, 114, str(metrics["total_releases"]), copy["releases"]),
        (214, 114, str(metrics["active_days"]), copy["active_days"]),
    ]

    metrics_svg_parts = []
    for mx, my, val, label in metrics_grid:
        metrics_svg_parts.append(
            f'  <text x="{mx}" y="{my}" font-family="{MONO_FONT}" font-size="24" font-weight="700" fill="{t["text"]}">{esc(val)}</text>\n'
            f'  <text x="{mx}" y="{my + 16}" font-family="{SANS_FONT}" font-size="11.5" fill="{t["secondary"]}">{esc(label)}</text>'
        )

    weekly_16: list[int] = metrics["weekly_16"]
    max_w = max(weekly_16) if weekly_16 else 0
    spark_x0 = 28
    spark_base_y = 192
    spark_max_h = 26
    bar_w = 17
    bar_gap = 5.5
    peak_idx = weekly_16.index(max_w) if max_w > 0 else -1

    spark_parts = [
        f'  <text x="{spark_x0}" y="156" font-family="{MONO_FONT}" font-size="10.5" fill="{t["muted"]}">{esc(copy["spark_label"])}</text>'
    ]
    for i, count in enumerate(weekly_16):
        bx = spark_x0 + i * (bar_w + bar_gap)
        if max_w == 0 or count == 0:
            bh = 3.0
            fill = t["bar_empty"]
        else:
            bh = max(4.0, (count / max_w) * spark_max_h)
            fill = t["amber"] if i == peak_idx else t["blue"]
        by = spark_base_y - bh
        spark_parts.append(
            f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="2.5" fill="{fill}"/>'
        )

    languages = metrics["languages"]
    bar_x = 442
    bar_y = 50
    bar_total_w = 370
    bar_h = 10

    bar_parts = []
    legend_parts = []

    if not languages:
        bar_parts.append(
            f'    <rect x="{bar_x}" y="{bar_y}" width="{bar_total_w}" height="{bar_h}" fill="{t["bar_empty"]}"/>'
        )
        legend_parts.append(
            f'  <text x="{bar_x}" y="94" font-family="{MONO_FONT}" font-size="12" fill="{t["muted"]}">{esc(copy["no_data"])}</text>'
        )
    else:
        cursor_x = float(bar_x)
        for idx, item in enumerate(languages):
            color = esc(str(item["color"]))
            if idx == len(languages) - 1:
                seg_w = max(0.0, (bar_x + bar_total_w) - cursor_x)
            else:
                seg_w = bar_total_w * float(item["bar_frac"])
            if seg_w > 0:
                bar_parts.append(
                    f'    <rect x="{cursor_x:.2f}" y="{bar_y}" width="{seg_w + 0.5:.2f}" height="{bar_h}" fill="{color}"/>'
                )
            cursor_x += seg_w

        col_x = [442, 636]
        col_w = 176
        row_y0 = 86
        row_step = 26
        for idx, item in enumerate(languages):
            col = idx % 2
            row = idx // 2
            lx = col_x[col]
            ly = row_y0 + row * row_step
            raw_name = str(item["name"])
            disp_name = copy["other"] if raw_name == "__OTHER__" else raw_name
            pct_str = f'{float(item["pct"]):.1f}%'
            color = esc(str(item["color"]))
            legend_parts.append(
                f'  <circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>\n'
                f'  <text x="{lx + 16}" y="{ly}" font-family="{SANS_FONT}" font-size="12.5" fill="{t["text"]}">{esc(disp_name)}</text>\n'
                f'  <text x="{lx + col_w}" y="{ly}" text-anchor="end" font-family="{MONO_FONT}" font-size="12" fill="{t["secondary"]}">{esc(pct_str)}</text>'
            )

    updated_text = f"{copy['updated']} {metrics['updated_date']}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="216" viewBox="0 0 840 216" role="img" aria-label="GitHub activity and languages">
  <defs>
    <clipPath id="{gid}-bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_total_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>

  <rect x="1" y="1" width="838" height="214" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <circle cx="33" cy="28" r="4" fill="{t['blue']}"/>
  <text x="45" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(copy['activity_title'])}</text>

{chr(10).join(metrics_svg_parts)}

{chr(10).join(spark_parts)}

  <line x1="418" y1="22" x2="418" y2="194" stroke="{t['border']}" stroke-width="1"/>

  <circle cx="447" cy="28" r="4" fill="{t['amber']}"/>
  <text x="459" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(copy['lang_title'])}</text>

  <g clip-path="url(#{gid}-bar-clip)">
{chr(10).join(bar_parts)}
  </g>

{chr(10).join(legend_parts)}

  <text x="812" y="198" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{t['muted']}">{esc(updated_text)}</text>
</svg>
"""


def render_live_svg(metrics: dict, lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    copy = LIVE_COPY[lang]
    commits: list[dict[str, str]] = metrics.get("recent_commits") or []
    buckets: list[int] = metrics.get("hour_buckets") or [0, 0, 0, 0]

    log_rows = []
    if not commits:
        log_rows.append(
            f'  <text x="28" y="72" font-family="{MONO_FONT}" font-size="11.5" fill="{t["muted"]}">{esc(str(copy["no_commits"]))}</text>'
        )
    else:
        for i, c in enumerate(commits[:5]):
            ry = 64 + i * 26
            sha = esc(c["sha"][:7])
            repo = esc(trunc(c["repo"], 16))
            msg = esc(trunc(c["msg"], 31))
            dshort = esc(c["date_short"])
            log_rows.append(
                f'  <text x="28" y="{ry}" font-family="{MONO_FONT}" font-size="10.8" fill="{t["amber"]}">{sha}</text>\n'
                f'  <text x="84" y="{ry}" font-family="{MONO_FONT}" font-size="10.8" fill="{t["blue"]}">{repo}</text>\n'
                f'  <text x="202" y="{ry}" font-family="{MONO_FONT}" font-size="10.8" fill="{t["text"]}">{msg}</text>\n'
                f'  <text x="496" y="{ry}" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{t["muted"]}">{dshort}</text>'
            )

    total_c = sum(buckets)
    pcts = [(b / total_c * 100.0) if total_c > 0 else 0.0 for b in buckets]
    max_b = max(buckets) if buckets else 0
    peak_idx = buckets.index(max_b) if max_b > 0 else -1

    bucket_labels: list[str] = list(copy["buckets"])  # type: ignore[arg-type]
    bucket_names: list[str] = list(copy["bucket_names"])  # type: ignore[arg-type]

    rhythm_rows = []
    for i in range(4):
        ry = 64 + i * 28
        pct = pcts[i]
        fill_w = 0.0 if max_b == 0 else max(4.0 if buckets[i] > 0 else 0.0, (buckets[i] / max_b) * 130.0)
        bar_color = t["amber"] if i == peak_idx else t["blue"]
        rhythm_rows.append(
            f'  <text x="536" y="{ry}" font-family="{MONO_FONT}" font-size="10.8" fill="{t["secondary"]}">{esc(bucket_labels[i])}</text>\n'
            f'  <text x="580" y="{ry}" font-family="{SANS_FONT}" font-size="10.5" fill="{t["muted"]}">{esc(bucket_names[i])}</text>\n'
            f'  <rect x="634" y="{ry - 8}" width="130" height="8" rx="4" fill="{t["bar_empty"]}"/>'
        )
        if fill_w > 0:
            rhythm_rows.append(
                f'  <rect x="634" y="{ry - 8}" width="{fill_w:.1f}" height="8" rx="4" fill="{bar_color}"/>'
            )
        rhythm_rows.append(
            f'  <text x="812" y="{ry}" text-anchor="end" font-family="{MONO_FONT}" font-size="10.8" fill="{t["secondary"]}">{pct:.0f}%</text>'
        )

    night_pct, morning_pct, day_pct, evening_pct = pcts
    if total_c == 0:
        tag = str(copy["tag_mixed"])
    elif night_pct >= 20 and day_pct >= 40:
        tag = str(copy["tag_day_night"])
    elif night_pct + evening_pct >= 55:
        tag = str(copy["tag_night_owl"])
    elif morning_pct + day_pct >= 65:
        tag = str(copy["tag_daytime"])
    else:
        tag = str(copy["tag_mixed"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="198" viewBox="0 0 840 198" role="img" aria-label="Recent commits and coding rhythm">
  <rect x="1" y="1" width="838" height="196" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <circle cx="33" cy="28" r="4" fill="{t['blue']}"/>
  <text x="45" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(str(copy['log_title']))}</text>

{chr(10).join(log_rows)}

  <line x1="514" y1="22" x2="514" y2="176" stroke="{t['border']}" stroke-width="1"/>

  <circle cx="541" cy="28" r="4" fill="{t['amber']}"/>
  <text x="553" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(str(copy['rhythm_title']))}</text>

{chr(10).join(rhythm_rows)}

  <text x="812" y="180" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{t['muted']}">{esc(tag)}</text>
</svg>
"""


def _cat_mood_extras(mood: str, t: dict[str, str]) -> tuple[str, str]:
    """Return (eyes_svg, extras_svg) for the interactive cat centered at (0,0)."""
    if mood == "purring":
        eyes = (
            f'<path d="M -22 3 Q -16 -5 -10 3" fill="none" stroke="{t["blue"]}" stroke-width="2.6" stroke-linecap="round"/>'
            f'<path d="M 10 3 Q 16 -5 22 3" fill="none" stroke="{t["amber"]}" stroke-width="2.6" stroke-linecap="round"/>'
        )
        extras = (
            f'<g opacity="0.9">'
            f'<path d="M -52 -24 L -49 -31 L -46 -24 L -39 -21 L -46 -18 L -49 -11 L -52 -18 L -59 -21 Z" fill="{t["blue"]}">'
            f'<animate attributeName="opacity" values="0.9;0.3;0.9" dur="1.9s" repeatCount="indefinite"/></path>'
            f'<path d="M 48 -32 L 50 -37 L 52 -32 L 57 -30 L 52 -28 L 50 -23 L 48 -28 L 43 -30 Z" fill="{t["amber"]}">'
            f'<animate attributeName="opacity" values="0.3;0.95;0.3" dur="2.1s" repeatCount="indefinite"/></path>'
            f'</g>'
        )
        return eyes, extras

    if mood == "fed":
        eyes = (
            f'<ellipse cx="-16" cy="2" rx="5.5" ry="6" fill="{t["blue"]}">'
            f'<animate attributeName="ry" values="6;6;0.8;6;6" keyTimes="0;0.9;0.94;0.98;1" dur="5.2s" repeatCount="indefinite"/></ellipse>'
            f'<circle cx="-18" cy="0" r="1.8" fill="{t["eye_spec"]}" opacity="0.92"/>'
            f'<ellipse cx="16" cy="2" rx="5.5" ry="6" fill="{t["amber"]}">'
            f'<animate attributeName="ry" values="6;6;0.8;6;6" keyTimes="0;0.9;0.94;0.98;1" dur="5.2s" repeatCount="indefinite"/></ellipse>'
            f'<circle cx="14" cy="0" r="1.8" fill="{t["eye_spec"]}" opacity="0.92"/>'
            f'<circle cx="-27" cy="11" r="3.2" fill="{t["cat_cheek"]}" opacity="0.32"/>'
            f'<circle cx="27" cy="11" r="3.2" fill="{t["cat_cheek"]}" opacity="0.32"/>'
        )
        # Small minimalist fish treat on the right
        extras = (
            f'<g transform="translate(56, 22)">'
            f'<ellipse cx="0" cy="0" rx="9" ry="5" fill="{t["blue"]}" opacity="0.85"/>'
            f'<polygon points="8,0 15,-5 15,5" fill="{t["amber"]}" opacity="0.85"/>'
            f'<circle cx="-4" cy="-1" r="1.1" fill="{t["bg"]}"/>'
            f'</g>'
        )
        return eyes, extras

    if mood == "playing":
        eyes = (
            f'<ellipse cx="-16" cy="1" rx="6.2" ry="6.8" fill="{t["blue"]}"/>'
            f'<circle cx="-17.5" cy="-1.2" r="2.1" fill="{t["eye_spec"]}"/>'
            f'<ellipse cx="16" cy="1" rx="6.2" ry="6.8" fill="{t["amber"]}"/>'
            f'<circle cx="14.5" cy="-1.2" r="2.1" fill="{t["eye_spec"]}"/>'
        )
        extras = (
            f'<circle cx="-58" cy="18" r="5.5" fill="{t["amber"]}">'
            f'<animate attributeName="cy" values="20;-6;20" dur="1.3s" repeatCount="indefinite"/></circle>'
            f'<circle cx="-58" cy="18" r="2" fill="{t["eye_spec"]}" opacity="0.5">'
            f'<animate attributeName="cy" values="18;-8;18" dur="1.3s" repeatCount="indefinite"/></circle>'
        )
        return eyes, extras

    if mood == "sleeping":
        eyes = (
            f'<path d="M -22 3 Q -16 6 -10 3" fill="none" stroke="{t["blue"]}" stroke-width="2.2" stroke-linecap="round"/>'
            f'<path d="M 10 3 Q 16 6 22 3" fill="none" stroke="{t["amber"]}" stroke-width="2.2" stroke-linecap="round"/>'
        )
        extras = (
            f'<text x="38" y="-18" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{t["muted"]}">z'
            f'<animate attributeName="y" values="-16;-30" dur="2.8s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.9;0" dur="2.8s" repeatCount="indefinite"/></text>'
            f'<text x="49" y="-26" font-family="{MONO_FONT}" font-size="14" font-weight="700" fill="{t["blue"]}">z'
            f'<animate attributeName="y" values="-22;-42" dur="2.8s" begin="0.9s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.85;0" dur="2.8s" begin="0.9s" repeatCount="indefinite"/></text>'
            f'<text x="61" y="-34" font-family="{MONO_FONT}" font-size="10" font-weight="700" fill="{t["amber"]}">z'
            f'<animate attributeName="y" values="-28;-48" dur="2.8s" begin="1.8s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.85;0" dur="2.8s" begin="1.8s" repeatCount="indefinite"/></text>'
        )
        return eyes, extras

    # Default: chilling
    eyes = (
        f'<ellipse cx="-16" cy="2" rx="5.5" ry="6" fill="{t["blue"]}">'
        f'<animate attributeName="ry" values="6;6;0.6;6;6" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/></ellipse>'
        f'<circle cx="-18" cy="0" r="1.7" fill="{t["eye_spec"]}" opacity="0.92">'
        f'<animate attributeName="opacity" values="0.92;0.92;0;0.92;0.92" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/></circle>'
        f'<ellipse cx="16" cy="2" rx="5.5" ry="6" fill="{t["amber"]}">'
        f'<animate attributeName="ry" values="6;6;0.6;6;6" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/></ellipse>'
        f'<circle cx="14" cy="0" r="1.7" fill="{t["eye_spec"]}" opacity="0.92">'
        f'<animate attributeName="opacity" values="0.92;0.92;0;0.92;0.92" keyTimes="0;0.91;0.945;0.98;1" dur="5.6s" repeatCount="indefinite"/></circle>'
    )
    return eyes, ""


def render_cat_svg(state: dict, lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    copy = CAT_COPY[lang]
    cat = state.get("cat") or {}
    pets = int(cat.get("pets") or 0)
    snacks = int(cat.get("snacks") or 0)
    plays = int(cat.get("plays") or 0)
    energy = max(0, min(100, int(cat.get("energy") if cat.get("energy") is not None else 80)))
    mood = str(cat.get("mood") or "chilling")
    if mood not in ("chilling", "purring", "fed", "playing", "sleeping"):
        mood = "chilling"
    last_user = trunc(str(cat.get("last_user") or ""), 22)
    last_action = str(cat.get("last_action") or "")

    moods_map: dict[str, str] = copy["moods"]  # type: ignore[assignment]
    actions_map: dict[str, str] = copy["actions"]  # type: ignore[assignment]
    mood_label = moods_map[mood]
    pill_color = t["amber"] if mood in ("purring", "fed", "playing") else (t["muted"] if mood == "sleeping" else t["blue"])
    pill_w = max(72, len(mood_label) * 8 + 26)

    if last_user and last_action in actions_map:
        status_line = f"{copy['last']}: @{last_user} ({actions_map[last_action]})" if lang == "en" else f"{copy['last']} @{last_user} ({actions_map[last_action]})"
    else:
        status_line = str(copy["idle"])

    bar_w = 320
    energy_w = max(6.0, (energy / 100.0) * bar_w)
    gid = f"cat-{lang}-{theme_name}"
    eyes_svg, extras_svg = _cat_mood_extras(mood, t)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="154" viewBox="0 0 840 154" role="img" aria-label="Interactive cat">
  <defs>
    <linearGradient id="{gid}-energy" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['blue']}"/>
      <stop offset="100%" stop-color="{t['amber']}"/>
    </linearGradient>
    <radialGradient id="{gid}-glow-b" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['blue']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['blue']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{gid}-glow-a" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['amber']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['amber']}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect x="1" y="1" width="838" height="152" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <circle cx="702" cy="84" r="56" fill="url(#{gid}-glow-b)"/>
  <circle cx="752" cy="84" r="56" fill="url(#{gid}-glow-a)"/>

  <!-- Heading + mood pill -->
  <circle cx="33" cy="28" r="4" fill="{t['blue']}"/>
  <text x="45" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(str(copy['title']))}</text>

  <g transform="translate(28, 44)">
    <rect x="0" y="0" width="{pill_w}" height="22" rx="11" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
    <circle cx="12" cy="11" r="3.5" fill="{pill_color}"/>
    <text x="22" y="14.5" font-family="{MONO_FONT}" font-size="11" fill="{t['text']}">{esc(mood_label)}</text>
  </g>

  <!-- Compact counters -->
  <text x="158" y="61" font-family="{MONO_FONT}" font-size="14" font-weight="700" fill="{t['text']}">{pets}</text>
  <text x="180" y="60" font-family="{SANS_FONT}" font-size="11.5" fill="{t['secondary']}">{esc(str(copy['pets']))}</text>

  <text x="268" y="61" font-family="{MONO_FONT}" font-size="14" font-weight="700" fill="{t['text']}">{snacks}</text>
  <text x="290" y="60" font-family="{SANS_FONT}" font-size="11.5" fill="{t['secondary']}">{esc(str(copy['snacks']))}</text>

  <text x="384" y="61" font-family="{MONO_FONT}" font-size="14" font-weight="700" fill="{t['text']}">{plays}</text>
  <text x="406" y="60" font-family="{SANS_FONT}" font-size="11.5" fill="{t['secondary']}">{esc(str(copy['plays']))}</text>

  <!-- Energy bar -->
  <text x="28" y="92" font-family="{MONO_FONT}" font-size="10.5" fill="{t['muted']}">{esc(str(copy['energy']))} {energy}%</text>
  <rect x="28" y="100" width="{bar_w}" height="8" rx="4" fill="{t['bar_empty']}"/>
  <rect x="28" y="100" width="{energy_w:.1f}" height="8" rx="4" fill="url(#{gid}-energy)"/>

  <!-- Last interaction line -->
  <text x="28" y="134" font-family="{MONO_FONT}" font-size="11" fill="{t['muted']}">{esc(status_line)}</text>

  <!-- Interactive heterochromia cat -->
  <g transform="translate(726, 84)">
    <g stroke="{t['cat_stroke']}" stroke-width="1.2" stroke-linecap="round" opacity="0.5">
      <line x1="-38" y1="6" x2="-56" y2="2"/>
      <line x1="-39" y1="12" x2="-57" y2="12"/>
      <line x1="-37" y1="18" x2="-53" y2="22"/>
      <line x1="38" y1="6" x2="56" y2="2"/>
      <line x1="39" y1="12" x2="57" y2="12"/>
      <line x1="37" y1="18" x2="53" y2="22"/>
    </g>

    <path d="M -38 -4
             C -40 -14 -40 -26 -35 -41
             C -34 -44 -30 -44 -28 -42
             L -14 -28
             C -5 -31 5 -31 14 -28
             L 28 -42
             C 30 -44 34 -44 35 -41
             C 40 -26 40 -14 38 -4
             C 43 10 38 26 23 33
             C 12 38 -12 38 -23 33
             C -38 26 -43 10 -38 -4 Z"
          fill="{t['cat_body']}" stroke="{t['cat_stroke']}" stroke-width="1.5" stroke-linejoin="round"/>

    <path d="M -31 -14 L -30 -35 L -18 -23 Z" fill="{t['cat_inner']}" opacity="0.72"/>
    <path d="M 31 -14 L 30 -35 L 18 -23 Z" fill="{t['cat_inner']}" opacity="0.72"/>

    {eyes_svg}

    <path d="M -3.5 11.5 L 3.5 11.5 L 0 15.5 Z" fill="{t['cat_nose']}" opacity="0.85"/>
    <path d="M -7 18.5 Q -3.5 22.5 0 18 Q 3.5 22.5 7 18.5" fill="none" stroke="{t['cat_stroke']}" stroke-width="1.2" stroke-linecap="round" opacity="0.65"/>

    {extras_svg}
  </g>
</svg>
"""


def render_guestbook_svg(state: dict, lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    copy = GUESTBOOK_COPY[lang]
    entries = list(state.get("guestbook") or [])
    total = len(entries)
    count_text = copy["count_one"] if total == 1 else copy["count_many"].format(n=total)
    pill_w = max(68, len(count_text) * 7 + 22)

    rows = []
    if not entries:
        rows.append(
            f'  <text x="28" y="88" font-family="{MONO_FONT}" font-size="11.5" fill="{t["muted"]}">{esc(copy["empty"])}</text>'
        )
    else:
        for i, entry in enumerate(entries[:5]):
            ry = 66 + i * 26
            date_s = esc(str(entry.get("date") or "")[:10])
            author_s = esc("@" + trunc(str(entry.get("author") or "anon"), 16))
            text_s = esc(trunc(str(entry.get("text") or ""), 72))
            rows.append(
                f'  <text x="28" y="{ry}" font-family="{MONO_FONT}" font-size="11" fill="{t["muted"]}">{date_s}</text>\n'
                f'  <text x="110" y="{ry}" font-family="{MONO_FONT}" font-size="11" fill="{t["blue"]}">{author_s}</text>\n'
                f'  <text x="242" y="{ry}" font-family="{MONO_FONT}" font-size="11.2" fill="{t["text"]}">{text_s}</text>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="198" viewBox="0 0 840 198" role="img" aria-label="Guestbook">
  <rect x="1" y="1" width="838" height="196" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <circle cx="33" cy="28" r="4" fill="{t['amber']}"/>
  <text x="45" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(copy['title'])}</text>

  <g transform="translate({812 - pill_w}, 16)">
    <rect x="0" y="0" width="{pill_w}" height="22" rx="11" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
    <text x="{pill_w / 2:.1f}" y="14.5" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" fill="{t['muted']}">{esc(count_text)}</text>
  </g>

  <line x1="28" y1="44" x2="812" y2="44" stroke="{t['border']}" stroke-width="1" opacity="0.6"/>

{chr(10).join(rows)}
</svg>
"""


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def generate_interactive_svgs(state: dict, out_dir: Path) -> None:
    for lang in ("en", "ru"):
        for theme_name in ("dark", "light"):
            write_text(out_dir / f"cat-{lang}-{theme_name}.svg", render_cat_svg(state, lang, theme_name))
            write_text(out_dir / f"guestbook-{lang}-{theme_name}.svg", render_guestbook_svg(state, lang, theme_name))


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Crown350 profile SVG assets.")
    parser.add_argument("--headers-only", action="store_true", help="Generate static header banners and Tic-Tac-Toe tiles.")
    parser.add_argument("--stats", action="store_true", help="Fetch GitHub GraphQL stats and generate stats + live SVGs.")
    parser.add_argument("--interactive", action="store_true", help="Generate cat and guestbook SVGs from state.json.")
    parser.add_argument("--decay", action="store_true", help="Apply gentle time-based cat mood/energy decay before rendering.")
    parser.add_argument("--state", default="", help="Path to state.json.")
    parser.add_argument("--out-dir", required=True, help="Output directory for generated SVG files.")
    parser.add_argument("--user", default="Crown350", help="GitHub username to query.")
    args = parser.parse_args()

    if not args.headers_only and not args.stats and not args.interactive:
        parser.error("Specify --headers-only, --stats, and/or --interactive.")

    out_dir = Path(args.out_dir)

    if args.headers_only:
        for lang in ("en", "ru"):
            for theme_name in ("dark", "light"):
                write_text(out_dir / f"header-{lang}-{theme_name}.svg", render_header_svg(lang, theme_name))
        render_ttt_tiles(out_dir)
        print(f"Generated 4 header SVGs and 11 ttt tiles in {out_dir}")

    if args.stats:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        if not token:
            print("Error: GITHUB_TOKEN environment variable is required for --stats.", file=sys.stderr)
            return 1
        user_data = fetch_github_stats(args.user, token)
        metrics = compute_metrics(user_data, args.user)
        for lang in ("en", "ru"):
            for theme_name in ("dark", "light"):
                write_text(out_dir / f"stats-{lang}-{theme_name}.svg", render_stats_svg(metrics, lang, theme_name))
                write_text(out_dir / f"live-{lang}-{theme_name}.svg", render_live_svg(metrics, lang, theme_name))
        print(f"Generated 4 stats SVGs and 4 live SVGs in {out_dir}")

    if args.interactive:
        state_path = Path(args.state) if args.state else out_dir / "state.json"
        state = load_state(state_path)
        if args.decay:
            apply_cat_decay(state)
        save_state(state_path, state)
        generate_interactive_svgs(state, out_dir)
        print(f"Generated 4 cat SVGs, 4 guestbook SVGs, and updated {state_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
