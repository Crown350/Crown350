#!/usr/bin/env python3
"""Generate dark/light SVG header banners and GitHub stats cards for Crown350."""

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
  }
}
"""


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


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
    <!-- Subtle whiskers (behind head contour edge cleanly offset outward) -->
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

    # Re-normalize bar total over displayed items so segments fill 100% cleanly
    display_total = sum(int(item["bytes"]) for item in top_langs)
    for item in top_langs:
        item["pct"] = (int(item["bytes"]) / total_bytes * 100.0) if total_bytes > 0 else 0.0
        item["bar_frac"] = (int(item["bytes"]) / display_total) if display_total > 0 else 0.0

    return {
        "total_contribs": total_contribs,
        "public_repos": public_repos,
        "total_releases": total_releases,
        "active_days": active_days,
        "weekly_16": weekly_16,
        "languages": top_langs,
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

    # 16-week bar sparkline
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

    # Language segmented bar + 2-column legend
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

  <!-- Card background -->
  <rect x="1" y="1" width="838" height="214" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <!-- Left panel heading -->
  <circle cx="33" cy="28" r="4" fill="{t['blue']}"/>
  <text x="45" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(copy['activity_title'])}</text>

  <!-- 2x2 metrics grid -->
{chr(10).join(metrics_svg_parts)}

  <!-- 16-week sparkline -->
{chr(10).join(spark_parts)}

  <!-- Panel divider -->
  <line x1="418" y1="22" x2="418" y2="194" stroke="{t['border']}" stroke-width="1"/>

  <!-- Right panel heading -->
  <circle cx="447" cy="28" r="4" fill="{t['amber']}"/>
  <text x="459" y="32" font-family="{MONO_FONT}" font-size="12" fill="{t['secondary']}">{esc(copy['lang_title'])}</text>

  <!-- Segmented language bar -->
  <g clip-path="url(#{gid}-bar-clip)">
{chr(10).join(bar_parts)}
  </g>

  <!-- Language legend -->
{chr(10).join(legend_parts)}

  <!-- Updated timestamp -->
  <text x="812" y="198" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{t['muted']}">{esc(updated_text)}</text>
</svg>
"""


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Crown350 profile SVG assets.")
    parser.add_argument("--headers-only", action="store_true", help="Generate static header banner SVGs.")
    parser.add_argument("--stats", action="store_true", help="Fetch GitHub GraphQL stats and generate dashboard SVGs.")
    parser.add_argument("--out-dir", required=True, help="Output directory for generated SVG files.")
    parser.add_argument("--user", default="Crown350", help="GitHub username to query.")
    args = parser.parse_args()

    if not args.headers_only and not args.stats:
        parser.error("Specify --headers-only and/or --stats.")

    out_dir = Path(args.out_dir)

    if args.headers_only:
        for lang in ("en", "ru"):
            for theme_name in ("dark", "light"):
                svg = render_header_svg(lang, theme_name)
                write_text(out_dir / f"header-{lang}-{theme_name}.svg", svg)
        print(f"Generated 4 header SVGs in {out_dir}")

    if args.stats:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        if not token:
            print("Error: GITHUB_TOKEN environment variable is required for --stats.", file=sys.stderr)
            return 1
        user_data = fetch_github_stats(args.user, token)
        metrics = compute_metrics(user_data, args.user)
        for lang in ("en", "ru"):
            for theme_name in ("dark", "light"):
                svg = render_stats_svg(metrics, lang, theme_name)
                write_text(out_dir / f"stats-{lang}-{theme_name}.svg", svg)
        print(f"Generated 4 stats SVGs in {out_dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
