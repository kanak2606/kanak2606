"""Enhance Platane/snk contribution snake SVGs with big readable labels,
a full-width live synced daily HUD, today's contributions, streak/peak metrics,
and an animated 7-day breakdown.

Usage:
  python scripts/enhance_snake.py --light dist/github-snake.svg --dark dist/github-snake-dark.svg
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from build_assets import IST, MONO, SANS, THEMES, esc_attr, trunc

LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "kanak2606")

CALENDAR_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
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

MONTH_ABBR = [
    "", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
DAY_ABBR = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

STAGE_COLORS = {
    "dark": {
        "stage_bg": "#0D1117",
        "contrib_green": "#3FB950",
        "levels": {
            "NONE": "#161B22",
            "FIRST_QUARTILE": "#0E4429",
            "SECOND_QUARTILE": "#006D32",
            "THIRD_QUARTILE": "#26A641",
            "FOURTH_QUARTILE": "#39D353",
        },
        "glow_opacity": "0.11",
    },
    "light": {
        "stage_bg": "#FFFFFF",
        "contrib_green": "#1A7F37",
        "levels": {
            "NONE": "#EBEDF0",
            "FIRST_QUARTILE": "#9BE9A8",
            "SECOND_QUARTILE": "#40C463",
            "THIRD_QUARTILE": "#30A14E",
            "FOURTH_QUARTILE": "#216E39",
        },
        "glow_opacity": "0.08",
    },
}


def get_token() -> str:
    for var in ("PROFILE_STATS_TOKEN", "GITHUB_TOKEN"):
        val = os.environ.get(var, "").strip()
        if val:
            return val
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def fetch_calendar(login: str, token: str) -> dict:
    payload = json.dumps({"query": CALENDAR_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-snake-enhancer",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def fetch_today_commits(login: str, token: str, day_iso: str) -> int | None:
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          restrictedContributionsCount
        }
      }
    }
    """
    payload = json.dumps(
        {
            "query": query,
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
            "User-Agent": f"{login}-snake-enhancer",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            return None
        col = data["data"]["user"]["contributionsCollection"]
        return int(col.get("totalCommitContributions") or 0) + int(col.get("restrictedContributionsCount") or 0)
    except Exception:
        return None


def fmt_date(iso: str, include_year: bool = True) -> str:
    dt = datetime.strptime(iso, "%Y-%m-%d")
    base = f"{MONTH_ABBR[dt.month]} {dt.day:02d}"
    return f"{base}, {dt.year}" if include_year else base


def fmt_range(start_iso: str | None, end_iso: str | None) -> str:
    if not start_iso or not end_iso:
        return "—"
    if start_iso == end_iso:
        return fmt_date(start_iso, include_year=True)
    return f"{fmt_date(start_iso, include_year=False)} – {fmt_date(end_iso, include_year=False)}"


def compute_stats(calendar: dict) -> dict:
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    total = int(calendar["totalContributions"])

    active_days = [d for d in days if d["contributionCount"] > 0]
    active_count = len(active_days)
    active_avg = (total / active_count) if active_count else 0.0

    today = (
        days[-1]
        if days
        else {"date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "contributionCount": 0, "weekday": 0}
    )
    last7 = days[-7:] if len(days) >= 7 else days
    last7_total = sum(d["contributionCount"] for d in last7)

    best_day = max(days, key=lambda d: (d["contributionCount"], d["date"])) if days else today

    # Longest streak
    longest = 0
    longest_start = longest_end = None
    cur = 0
    cur_start = None
    for d in days:
        if d["contributionCount"] > 0:
            if cur == 0:
                cur_start = d["date"]
            cur += 1
            if cur >= longest:
                longest = cur
                longest_start = cur_start
                longest_end = d["date"]
        else:
            cur = 0
            cur_start = None

    # Current streak (if today has 0 so far, keep active streak through yesterday)
    cur_streak = 0
    cur_s_start = cur_s_end = None
    if days:
        idx = len(days) - 1
        if days[idx]["contributionCount"] == 0 and idx > 0 and days[idx - 1]["contributionCount"] > 0:
            idx -= 1
        if days[idx]["contributionCount"] > 0:
            cur_s_end = days[idx]["date"]
            while idx >= 0 and days[idx]["contributionCount"] > 0:
                cur_s_start = days[idx]["date"]
                cur_streak += 1
                idx -= 1

    return {
        "total": total,
        "weeks": weeks,
        "days": days,
        "active_days": active_count,
        "active_avg": active_avg,
        "today": today,
        "last7": last7,
        "last7_total": last7_total,
        "best_day": best_day,
        "current_streak": cur_streak,
        "current_streak_range": fmt_range(cur_s_start, cur_s_end) if cur_streak else "Start a streak today",
        "longest_streak": longest,
        "longest_streak_range": fmt_range(longest_start, longest_end) if longest else "No streak yet",
    }


def parse_snk_svg(raw_svg: str, weeks: list[dict]) -> dict:
    style_match = re.search(r"<style>(.*?)</style>", raw_svg, re.S)
    snk_style = style_match.group(1) if style_match else ""

    dur_match = re.search(r"animation:none\s+(\d+)ms", snk_style)
    if not dur_match:
        dur_match = re.search(r"(\d+)ms\s+linear\s+infinite", snk_style)
    duration_ms = int(dur_match.group(1)) if dur_match else 26900

    inner_match = re.search(r"<svg[^>]*>(.*)</svg>", raw_svg, re.S)
    inner = inner_match.group(1) if inner_match else ""
    body = re.sub(r"<desc>.*?</desc>", "", inner, flags=re.S)
    body = re.sub(r"<style>.*?</style>", "", body, flags=re.S).strip()

    keyframes = {
        m.group(1): float(m.group(2))
        for m in re.finditer(r"@keyframes\s+(c[0-9a-z]+)\{([0-9.]+)%\{fill:var\(--c[1-4]\)\}", snk_style)
    }

    events = []
    for tag in re.finditer(r"<rect\b([^>]+)/?>", body):
        attrs = tag.group(1)
        cls_m = re.search(r'class="([^"]+)"', attrs)
        x_m = re.search(r'\bx="(-?[0-9.]+)"', attrs)
        y_m = re.search(r'\by="(-?[0-9.]+)"', attrs)
        if not (cls_m and x_m and y_m):
            continue
        classes = cls_m.group(1).split()
        if "c" not in classes or len(classes) < 2:
            continue
        cid = next((cl for cl in classes if cl != "c" and cl in keyframes), None)
        if not cid:
            continue
        col = round((float(x_m.group(1)) - 2) / 16)
        row = round((float(y_m.group(1)) - 2) / 16)
        if 0 <= col < len(weeks) and 0 <= row < len(weeks[col]["contributionDays"]):
            day = weeks[col]["contributionDays"][row]
            events.append({
                "pct": keyframes[cid],
                "date": day["date"],
                "count": int(day["contributionCount"]),
            })

    events.sort(key=lambda e: e["pct"])

    for i in range(1, len(events)):
        if events[i]["pct"] <= events[i - 1]["pct"]:
            events[i]["pct"] = round(min(99.95, events[i - 1]["pct"] + 0.02), 2)

    # Tighten progress bar position from y="144" height="12" to y="120" height="9" rx="3"
    # and prepend a recessed background track right before the first .u rect.
    def rewrite_u_rect(m: re.Match) -> str:
        attrs = m.group(1)
        attrs = re.sub(r'height="12"', 'height="9" rx="3" ry="3"', attrs)
        attrs = re.sub(r'y="144"', 'y="120"', attrs)
        return f"<rect{attrs}/>"

    body = re.sub(r'<rect(\s+class="u\b[^"]*"[^>]*?)/?>', rewrite_u_rect, body)
    first_u = re.search(r'<rect\s+class="u\b', body)
    if first_u:
        track = '<rect x="0" y="120" width="848" height="9" rx="4.5" ry="4.5" fill="var(--ce)" opacity="0.95"/>'
        body = body[:first_u.start()] + track + body[first_u.start():]

    return {
        "snk_style": snk_style,
        "duration_ms": duration_ms,
        "body": body,
        "events": events,
    }


def build_month_labels(weeks: list[dict], grid_x: float, scale: float, y_pos: float, color: str) -> str:
    labels = []
    last_col = -99
    for col, w in enumerate(weeks):
        days = w["contributionDays"]
        if not days:
            continue
        first_of_month = next((d for d in days if d["date"].endswith("-01")), None)
        if first_of_month:
            month = int(first_of_month["date"][5:7])
            if col - last_col >= 3:
                x = grid_x + (col * 16 + 2) * scale
                labels.append(
                    f'<text x="{x:.1f}" y="{y_pos:.1f}" font-family="{MONO}" '
                    f'font-size="14" font-weight="600" fill="{color}">{MONTH_ABBR[month]}</text>'
                )
                last_col = col
        elif col == 0:
            month = int(days[0]["date"][5:7])
            upcoming_first = any(
                d["date"].endswith("-01")
                for wk in weeks[1:3]
                for d in wk["contributionDays"]
            )
            if not upcoming_first:
                x = grid_x + (col * 16 + 2) * scale
                labels.append(
                    f'<text x="{x:.1f}" y="{y_pos:.1f}" font-family="{MONO}" '
                    f'font-size="14" font-weight="600" fill="{color}">{MONTH_ABBR[month]}</text>'
                )
                last_col = col
    return "".join(labels)


def build_live_hud(events: list[dict], total: int, duration_ms: int, theme: str) -> tuple[str, str]:
    c = THEMES[theme]
    sc = STAGE_COLORS[theme]
    css_rules = []
    nodes = []

    if not events:
        nodes.append(
            f'<text x="256" y="130" font-family="{MONO}" font-size="19" fill="{c["muted"]}">'
            f'Waiting for first contribution...</text>'
        )
        return "", "".join(nodes)

    first_pct = max(0.05, events[0]["pct"])
    css_rules.append(
        f"@keyframes sk-e-idle{{0%{{opacity:1}}{first_pct:.2f}%,100%{{opacity:0}}}}"
        f".sk-e-idle{{animation:sk-e-idle {duration_ms}ms steps(1,end) infinite}}"
    )
    nodes.append(
        f'<g class="sk-e-idle">'
        f'<text x="256" y="130" font-family="{MONO}" font-size="19" font-weight="600" fill="{c["muted"]}">'
        f'Hunting {total:,} contributions across the year...</text>'
        f'<text x="1144" y="129" text-anchor="end" font-family="{MONO}" font-size="17" font-weight="700" fill="{c["faint"]}">'
        f'0 / {total:,} eaten</text>'
        f'</g>'
    )

    eaten_sum = 0
    eaten_total = sum(e["count"] for e in events) or total
    for idx, ev in enumerate(events):
        eaten_sum += ev["count"]
        start_p = ev["pct"]
        end_p = events[idx + 1]["pct"] if idx + 1 < len(events) else None
        if end_p is not None:
            css_rules.append(
                f"@keyframes sk-e{idx}{{0%{{opacity:0}}{start_p:.2f}%{{opacity:1}}{end_p:.2f}%,100%{{opacity:0}}}}"
                f".sk-e{idx}{{opacity:0;animation:sk-e{idx} {duration_ms}ms steps(1,end) infinite}}"
            )
        else:
            css_rules.append(
                f"@keyframes sk-e{idx}{{0%{{opacity:0}}{start_p:.2f}%,100%{{opacity:1}}}}"
                f".sk-e{idx}{{opacity:0;animation:sk-e{idx} {duration_ms}ms steps(1,end) infinite}}"
            )
        date_str = fmt_date(ev["date"], include_year=True)
        unit = "contribution" if ev["count"] == 1 else "contributions"
        nodes.append(
            f'<g class="sk-e{idx}">'
            f'<text x="256" y="130" font-family="{MONO}" font-size="20" font-weight="700" fill="{c["text"]}">'
            f'{escape(date_str)}'
            f'<tspan fill="{c["faint"]}" font-weight="400">  ·  </tspan>'
            f'<tspan fill="{sc["contrib_green"]}" font-weight="800">+{ev["count"]} {unit}</tspan>'
            f'</text>'
            f'<text x="1144" y="129" text-anchor="end" font-family="{MONO}" font-size="17" font-weight="700" fill="{c["muted"]}">'
            f'{eaten_sum:,} / {eaten_total:,} eaten</text>'
            f'</g>'
        )

    return "".join(css_rules), "".join(nodes)


def monotone_cubic_path(pts: list[tuple[float, float]]) -> str:
    """Build a smooth SVG cubic Bezier path with Fritsch-Carlson monotone tangents (no overshoot)."""
    n = len(pts)
    if n == 0:
        return ""
    if n == 1:
        return f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    if n == 2:
        return f"M{pts[0][0]:.1f} {pts[0][1]:.1f} L{pts[1][0]:.1f} {pts[1][1]:.1f}"

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    dx = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dy = [ys[i + 1] - ys[i] for i in range(n - 1)]
    m = [dy[i] / dx[i] if dx[i] else 0.0 for i in range(n - 1)]

    # Initial tangents
    t = [0.0] * n
    t[0] = m[0]
    t[-1] = m[-1]
    for i in range(1, n - 1):
        if m[i - 1] * m[i] <= 0:
            t[i] = 0.0
        else:
            t[i] = (m[i - 1] + m[i]) / 2.0

    # Fritsch-Carlson monotonicity constraint
    for i in range(n - 1):
        if abs(m[i]) < 1e-9:
            t[i] = 0.0
            t[i + 1] = 0.0
        else:
            a = t[i] / m[i]
            b = t[i + 1] / m[i]
            h = (a * a + b * b) ** 0.5
            if h > 3.0:
                tau = 3.0 / h
                t[i] = tau * a * m[i]
                t[i + 1] = tau * b * m[i]

    segs = [f"M{xs[0]:.1f} {ys[0]:.1f}"]
    for i in range(n - 1):
        c1x = xs[i] + dx[i] / 3.0
        c1y = ys[i] + t[i] * dx[i] / 3.0
        c2x = xs[i + 1] - dx[i] / 3.0
        c2y = ys[i + 1] - t[i + 1] * dx[i] / 3.0
        segs.append(f"C{c1x:.1f} {c1y:.1f} {c2x:.1f} {c2y:.1f} {xs[i + 1]:.1f} {ys[i + 1]:.1f}")
    return " ".join(segs)


def build_last7_line_graph(last7: list[dict], theme: str) -> tuple[str, str]:
    """Return (extra_css, svg_markup) for the animated 7-day line + area chart."""
    c = THEMES[theme]
    sc = STAGE_COLORS[theme]
    if not last7:
        return "", ""

    max_val = max((int(d["contributionCount"]) for d in last7), default=1)
    y_max = max(max_val, 2)
    y_mid = round(y_max / 2)

    y_top = 608.0
    y_base = 694.0
    chart_h = y_base - y_top
    x_left = 368.0
    x_right = 1134.0
    start_x = 396.0
    n = len(last7)
    step = (1108.0 - start_x) / max(n - 1, 1)

    pts: list[tuple[float, float]] = []
    for i, day in enumerate(last7):
        cnt = int(day["contributionCount"])
        x = start_x + i * step
        y = y_base - (cnt / y_max) * chart_h
        pts.append((x, y))

    line_d = monotone_cubic_path(pts)
    area_d = f"{line_d} L{pts[-1][0]:.1f} {y_base:.1f} L{pts[0][0]:.1f} {y_base:.1f} Z"

    parts: list[str] = []

    # Horizontal dashed reference gridlines + Y-axis labels
    for val, gy in ((y_max, y_top), (y_mid, (y_top + y_base) / 2.0), (0, y_base)):
        dash = ' stroke-dasharray="4 5"' if val > 0 else ""
        op = "0.45" if val > 0 else "0.75"
        parts.append(
            f'<line x1="{x_left:.1f}" y1="{gy:.1f}" x2="{x_right:.1f}" y2="{gy:.1f}" '
            f'stroke="{c["border"]}" stroke-opacity="{op}" stroke-width="1"{dash}/>'
        )
        parts.append(
            f'<text x="{x_left - 10:.1f}" y="{gy + 4:.1f}" text-anchor="end" font-family="{MONO}" '
            f'font-size="11.5" fill="{c["faint"]}">{val}</text>'
        )

    # Vertical subtle day guide lines
    for x, _ in pts:
        parts.append(
            f'<line x1="{x:.1f}" y1="{y_top:.1f}" x2="{x:.1f}" y2="{y_base:.1f}" '
            f'stroke="{c["border"]}" stroke-opacity="0.28" stroke-dasharray="3 4"/>'
        )

    # Soft gradient area fill + main animated line + glowing traveling pulse
    parts.append(f'<path class="sk-area-fade" d="{area_d}" fill="url(#sk-area-grad)"/>')
    parts.append(
        f'<path class="sk-line-draw" d="{line_d}" fill="none" stroke="url(#sk-line-grad)" '
        f'stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    parts.append(
        f'<path class="sk-line-flow" d="{line_d}" fill="none" stroke="{c["teal"]}" '
        f'stroke-width="4.5" stroke-linecap="round" opacity="0.85" filter="url(#sk-soft-glow)"/>'
    )

    # Data point nodes, count labels, and day/date axis labels
    today_x, today_y = pts[-1]
    extra_css = (
        f".sk-today-ring{{transform-origin:{today_x:.1f}px {today_y:.1f}px;"
        f"animation:sk-ring 2.4s ease-out infinite}}"
    )

    for i, (day, (x, y)) in enumerate(zip(last7, pts)):
        cnt = int(day["contributionCount"])
        is_today = (i == n - 1)
        delay = 0.25 + i * 0.11

        if is_today:
            parts.append(
                f'<circle class="sk-today-ring" cx="{x:.1f}" cy="{y:.1f}" r="9" '
                f'fill="none" stroke="{c["teal"]}" stroke-width="2.2"/>'
            )
            node_r = 7.2
            node_fill = c["teal"]
            node_stroke = c["panel2"]
        elif cnt > 0:
            node_r = 5.8
            node_fill = sc["contrib_green"]
            node_stroke = c["panel2"]
        else:
            node_r = 4.2
            node_fill = c["panel2"]
            node_stroke = c["faint"]

        parts.append(
            f'<circle class="sk-rise" style="animation-delay:{delay:.2f}s" '
            f'cx="{x:.1f}" cy="{y:.1f}" r="{node_r}" fill="{node_fill}" '
            f'stroke="{node_stroke}" stroke-width="2.5"/>'
        )

        val_fill = c["teal"] if is_today else (c["text"] if cnt > 0 else c["faint"])
        parts.append(
            f'<text class="sk-rise" style="animation-delay:{delay + 0.08:.2f}s" '
            f'x="{x:.1f}" y="{y - 14:.1f}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="16.5" font-weight="{"800" if (cnt > 0 or is_today) else "600"}" '
            f'fill="{val_fill}">{cnt}</text>'
        )

        wd = int(day.get("weekday", 0)) % 7
        lbl = "TODAY" if is_today else DAY_ABBR[wd]
        lbl_fill = c["teal"] if is_today else c["muted"]
        lbl_weight = "800" if is_today else "600"
        short_d = fmt_date(day["date"], include_year=False)
        parts.append(
            f'<text x="{x:.1f}" y="717" text-anchor="middle" font-family="{MONO}" '
            f'font-size="13.5" font-weight="{lbl_weight}" fill="{lbl_fill}">{lbl}</text>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="734" text-anchor="middle" font-family="{MONO}" '
            f'font-size="11" fill="{c["faint"]}">{escape(short_d)}</text>'
        )

    return extra_css, "".join(parts)


def enhance_svg(
    raw_svg: str,
    calendar: dict,
    theme: str,
    updated_utc: datetime,
    trigger_label: str = "",
    today_commits: int | None = None,
) -> str:
    c = THEMES[theme]
    sc = STAGE_COLORS[theme]
    st = compute_stats(calendar)
    parsed = parse_snk_svg(raw_svg, st["weeks"])

    grid_x = 98.0
    grid_y = 218.0
    scale = 1.24

    # Month & weekday labels
    month_svg = build_month_labels(st["weeks"], grid_x, scale, 189.0, c["muted"])
    weekday_svg = "".join(
        f'<text x="86" y="{grid_y + (row * 16 + 8) * scale + 5.0:.1f}" text-anchor="end" '
        f'font-family="{MONO}" font-size="14" font-weight="600" fill="{c["muted"]}">{lbl}</text>'
        for row, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    # Live synchronized HUD
    hud_css, hud_nodes = build_live_hud(parsed["events"], st["total"], parsed["duration_ms"], theme)

    # Today pill
    today_cnt = int(st["today"]["contributionCount"])
    today_commits_val = today_cnt if today_commits is None else int(today_commits)
    today_short = fmt_date(st["today"]["date"], include_year=False).upper()
    today_unit = "contribution" if today_cnt == 1 else "contributions"
    today_commit_unit = "COMMIT" if today_commits_val == 1 else "COMMITS"
    today_accent = c["teal"] if today_cnt > 0 else c["indigo"]

    # Updated timestamp (IST for local clarity + compact trigger source that never collides with Today pill)
    updated_ist = updated_utc.astimezone(IST)
    updated_str = updated_ist.strftime("%b %d · %H:%M IST")
    if trigger_label:
        clean_trig = re.sub(rf"(?i)\b{re.escape(LOGIN)}/", "", trigger_label.strip()).replace("->", "→")
        updated_str = f"{updated_str} · {trunc(clean_trig, 22)}"

    # Full-width 4-metric strip (matching stats-dark.svg typography scale!)
    best_cnt = int(st["best_day"]["contributionCount"])
    best_date = fmt_date(st["best_day"]["date"], include_year=True) if best_cnt > 0 else "—"
    metrics = [
        ("Current streak", f"{st['current_streak']} {'day' if st['current_streak'] == 1 else 'days'}",
         st["current_streak_range"], c["teal"]),
        ("Longest streak", f"{st['longest_streak']} {'day' if st['longest_streak'] == 1 else 'days'}",
         st["longest_streak_range"], c["indigo"]),
        ("Best day", f"{best_cnt:,}", best_date, c["amber"]),
        ("Active day avg", f"{st['active_avg']:.1f}", f"across {st['active_days']} active days", c["pink"]),
    ]
    metric_parts = []
    for i, (label, val, sub, accent) in enumerate(metrics):
        x = 64 + i * 282
        if i:
            metric_parts.append(
                f'<line x1="{x - 28}" y1="446" x2="{x - 28}" y2="532" stroke="{c["border"]}" stroke-opacity=".65"/>'
            )
        metric_parts.append(
            f'<g class="sk-rise" style="animation-delay:{0.06 + i * 0.07:.2f}s">'
            f'<circle cx="{x + 5}" cy="454" r="5" fill="{accent}"/>'
            f'<text x="{x + 18}" y="459" font-family="{SANS}" font-size="15.5" font-weight="600" fill="{c["muted"]}">{escape(label)}</text>'
            f'<text x="{x}" y="502" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="-1" fill="{c["text"]}">{escape(val)}</text>'
            f'<rect x="{x}" y="513" width="216" height="4" rx="2" fill="{c["grid"]}"/>'
            f'<rect class="sk-growx" style="animation-delay:{0.20 + i * 0.10:.2f}s;transform-origin:{x}px 515px" '
            f'x="{x}" y="513" width="216" height="4" rx="2" fill="{accent}"/>'
            f'<text x="{x}" y="537" font-family="{MONO}" font-size="13.5" fill="{c["faint"]}">{escape(sub)}</text>'
            f'</g>'
        )

    # Full-width animated last 7 days line graph
    line_css, last7_graph = build_last7_line_graph(st["last7"], theme)
    last7_avg = st["last7_total"] / max(len(st["last7"]), 1)

    # Stage legend (Snake + Less [0..4] More)
    legend_squares = "".join(
        f'<rect x="{1018 + i * 18}" y="390" width="13" height="13" rx="3" '
        f'fill="var(--c{i})" stroke="var(--cb)" stroke-width="1"/>'
        for i in range(5)
    )
    dur_sec = parsed["duration_ms"] / 1000.0

    aria = (
        f"Contribution activity for {LOGIN}: {st['total']} contributions in the last 12 months, "
        f"{today_cnt} today ({today_commits_val} commits), current streak {st['current_streak']} days, best day {best_cnt} on {best_date}"
    )

    area_top_op = "0.26" if theme == "dark" else "0.20"

    custom_css = f"""
.sk-rise{{animation:sk-rise .55s cubic-bezier(.2,.7,.2,1) both}}
.sk-growx{{animation:sk-growx 1.1s cubic-bezier(.2,.7,.2,1) both}}
.sk-pulse{{animation:sk-pulse 2.2s ease-in-out infinite;transform-origin:46px 40px}}
.sk-pulse-today{{animation:sk-pulse 2.0s ease-in-out infinite;transform-origin:850px 52px}}
.sk-snake-dot{{animation:sk-dot 1.8s ease-in-out infinite}}
.sk-feed-sweep{{transform-origin:36px 148px;animation:sk-sweep {parsed['duration_ms']}ms linear infinite}}
.sk-line-draw{{stroke-dasharray:1200;stroke-dashoffset:1200;animation:sk-draw 1.4s cubic-bezier(.2,.7,.2,1) .15s forwards}}
.sk-line-flow{{stroke-dasharray:64 1136;stroke-dashoffset:1200;animation:sk-flow 3.8s linear infinite}}
.sk-area-fade{{opacity:0;animation:sk-fade .9s ease-out .45s forwards}}
.sk-eq1{{transform-origin:1129px 68px;animation:sk-eq 1.1s ease-in-out infinite alternate}}
.sk-eq2{{transform-origin:1138px 68px;animation:sk-eq 0.85s ease-in-out .25s infinite alternate}}
.sk-eq3{{transform-origin:1147px 68px;animation:sk-eq 1.25s ease-in-out .5s infinite alternate}}
@keyframes sk-rise{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
@keyframes sk-growx{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes sk-sweep{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes sk-draw{{to{{stroke-dashoffset:0}}}}
@keyframes sk-flow{{from{{stroke-dashoffset:1200}}to{{stroke-dashoffset:0}}}}
@keyframes sk-fade{{to{{opacity:1}}}}
@keyframes sk-pulse{{0%,100%{{transform:scale(1);opacity:1}}50%{{transform:scale(1.9);opacity:.25}}}}
@keyframes sk-ring{{0%{{transform:scale(.6);opacity:.95}}75%,100%{{transform:scale(2.2);opacity:0}}}}
@keyframes sk-dot{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@keyframes sk-eq{{0%{{transform:scaleY(.28)}}100%{{transform:scaleY(1)}}}}
{line_css}
{hud_css}
""".strip()

    return f"""<svg width="1200" height="764" viewBox="0 0 1200 764" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc_attr(aria)}">
  <desc>Enhanced GitHub contribution snake generated with Platane/snk + custom daily activity telemetry</desc>
  <style>
{parsed['snk_style']}
{custom_css}
  </style>
  <defs>
    <clipPath id="sk-frame"><rect width="1200" height="764" rx="16"/></clipPath>
    <clipPath id="sk-hdr-clip"><rect x="36" y="12" width="772" height="76"/></clipPath>
    <clipPath id="sk-feed-clip"><rect x="36" y="96" width="1128" height="54" rx="12"/></clipPath>
    <radialGradient id="sk-glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(1120 10) scale(520 260)">
      <stop offset="0" stop-color="{c['indigo']}" stop-opacity="{sc['glow_opacity']}"/>
      <stop offset="1" stop-color="{c['indigo']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="sk-sweep-grad" x1="36" y1="0" x2="1164" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{c['indigo']}"/><stop offset=".6" stop-color="{c['teal']}"/><stop offset="1" stop-color="{sc['contrib_green']}"/>
    </linearGradient>
    <linearGradient id="sk-line-grad" x1="396" y1="0" x2="1108" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{c['indigo']}"/><stop offset=".55" stop-color="{sc['contrib_green']}"/><stop offset="1" stop-color="{c['teal']}"/>
    </linearGradient>
    <linearGradient id="sk-area-grad" x1="0" y1="604" x2="0" y2="696" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{sc['contrib_green']}" stop-opacity="{area_top_op}"/>
      <stop offset="1" stop-color="{c['teal']}" stop-opacity="0"/>
    </linearGradient>
    <filter id="sk-soft-glow" x="-10%" y="-40%" width="120%" height="180%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <!-- Outer card -->
  <g clip-path="url(#sk-frame)">
    <rect width="1200" height="764" fill="{c['panel']}"/>
    <rect width="1200" height="764" fill="url(#sk-glow)"/>
  </g>
  <rect x=".75" y=".75" width="1198.5" height="762.5" rx="15.25" stroke="{c['border']}" stroke-width="1.5"/>

  <!-- Row 1A: Header Title & Today Pill -->
  <g class="sk-rise" clip-path="url(#sk-hdr-clip)">
    <circle class="sk-pulse" cx="46" cy="40" r="6" fill="{c['teal']}"/>
    <circle cx="46" cy="40" r="6" fill="{c['teal']}"/>
    <text x="64" y="49" font-family="{SANS}" font-size="28" font-weight="800" letter-spacing="-.5" fill="{c['text']}">Contribution Activity</text>
    <text x="64" y="74" font-family="{MONO}" font-size="13.5" fill="{c['muted']}">{st['total']:,} contributions · {st['active_days']} active days · updated {escape(updated_str)}</text>
  </g>

  <g class="sk-rise" style="animation-delay:.06s">
    <rect x="824" y="20" width="340" height="64" rx="14" fill="{today_accent}" fill-opacity=".11" stroke="{today_accent}" stroke-opacity=".48" stroke-width="1.5"/>
    <circle class="sk-pulse-today" cx="850" cy="52" r="6" fill="{today_accent}"/>
    <circle cx="850" cy="52" r="6" fill="{today_accent}"/>
    <text x="870" y="41" font-family="{MONO}" font-size="11.5" font-weight="700" letter-spacing="0.6" fill="{today_accent}">TODAY · {escape(today_short)} · {today_commits_val:,} {today_commit_unit}</text>
    <text x="870" y="69" font-family="{SANS}" font-size="23" font-weight="800" fill="{c['text']}">{today_cnt:,} {today_unit}</text>
    <rect class="sk-eq1" x="1126" y="42" width="5" height="26" rx="2.5" fill="{today_accent}" opacity=".85"/>
    <rect class="sk-eq2" x="1135" y="36" width="5" height="32" rx="2.5" fill="{today_accent}"/>
    <rect class="sk-eq3" x="1144" y="46" width="5" height="22" rx="2.5" fill="{today_accent}" opacity=".75"/>
  </g>

  <!-- Row 1B: Full-Width Live Animated Snake Feed Banner -->
  <g>
    <rect x="36" y="96" width="1128" height="54" rx="12" fill="{c['panel2']}" stroke="{c['border']}" stroke-width="1.2"/>
    <g clip-path="url(#sk-feed-clip)">
      <rect class="sk-feed-sweep" x="36" y="147" width="1128" height="3" fill="url(#sk-sweep-grad)"/>
    </g>
    <rect class="sk-snake-dot" x="54" y="115" width="15" height="15" rx="4" fill="{c['indigo']}"/>
    <text x="78" y="128" font-family="{MONO}" font-size="13.5" font-weight="700" letter-spacing=".8" fill="{c['indigo']}">LIVE SNAKE FEED</text>
    <line x1="236" y1="109" x2="236" y2="137" stroke="{c['border']}" stroke-opacity=".8"/>
    {hud_nodes}
  </g>

  <!-- Tier 2: Recessed Snake Graph Stage -->
  <rect x="36" y="164" width="1128" height="250" rx="14" fill="{sc['stage_bg']}" stroke="{c['border']}" stroke-opacity=".85" stroke-width="1.2"/>
  {month_svg}
  {weekday_svg}
  <g transform="translate({grid_x:g}, {grid_y:g}) scale({scale:g})">
    {parsed['body']}
  </g>

  <!-- Stage Legend Footer -->
  <text x="98" y="402" font-family="{MONO}" font-size="13" font-weight="600" fill="{c['faint']}">SNAKE RUN · {dur_sec:.1f}s LOOP</text>
  <rect x="882" y="390" width="13" height="13" rx="3.5" fill="var(--cs)"/>
  <text x="946" y="402" text-anchor="end" font-family="{MONO}" font-size="13.5" font-weight="600" fill="{c['muted']}">Snake</text>
  <text x="960" y="402" text-anchor="middle" font-family="{MONO}" font-size="13.5" fill="{c['faint']}">·</text>
  <text x="1008" y="402" text-anchor="end" font-family="{MONO}" font-size="13.5" font-weight="600" fill="{c['muted']}">Less</text>
  {legend_squares}
  <text x="1148" y="402" text-anchor="end" font-family="{MONO}" font-size="13.5" font-weight="600" fill="{c['muted']}">More</text>

  <!-- Tier 3: Full-Width 4-Metric Telemetry Strip -->
  <rect x="36" y="428" width="1128" height="122" rx="14" fill="{c['panel2']}" stroke="{c['border']}" stroke-width="1.2"/>
  {''.join(metric_parts)}

  <!-- Tier 4: Full-Width Animated Last 7 Days Line Graph -->
  <rect x="36" y="564" width="1128" height="182" rx="14" fill="{c['panel2']}" stroke="{c['border']}" stroke-width="1.2"/>
  <g class="sk-rise" style="animation-delay:.12s">
    <text x="64" y="602" font-family="{MONO}" font-size="14.5" font-weight="700" letter-spacing=".8" fill="{c['muted']}">LAST 7 DAYS</text>
    <text x="64" y="656" font-family="{SANS}" font-size="48" font-weight="800" letter-spacing="-1.2" fill="{c['text']}">{st['last7_total']:,}<tspan font-size="16" font-weight="600" fill="{c['muted']}"> contribs</tspan></text>
    <text x="64" y="688" font-family="{MONO}" font-size="14" font-weight="600" fill="{c['teal']}">avg {last7_avg:.1f} / day</text>
    <text x="64" y="714" font-family="{MONO}" font-size="12.5" fill="{c['faint']}">daily trend · real-time sync</text>
  </g>
  <line x1="322" y1="584" x2="322" y2="726" stroke="{c['border']}" stroke-opacity=".65"/>
  {last7_graph}
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Enhance Platane/snk SVGs with labels and animated daily telemetry.")
    parser.add_argument("--light", type=Path, help="Path to light-mode snake SVG")
    parser.add_argument("--dark", type=Path, help="Path to dark-mode snake SVG")
    parser.add_argument("--out-light", type=Path, help="Optional output path for light SVG (defaults to --light)")
    parser.add_argument("--out-dark", type=Path, help="Optional output path for dark SVG (defaults to --dark)")
    parser.add_argument("--login", default=LOGIN, help="GitHub username")
    parser.add_argument("--trigger", default=os.environ.get("TRIGGER_SOURCE", ""), help="Event/trigger label")
    parser.add_argument("--calendar-json", type=Path, help="Optional cached GraphQL JSON for offline testing")
    args = parser.parse_args()

    if args.calendar_json:
        raw_cal = json.loads(args.calendar_json.read_text(encoding="utf-8"))
        calendar = (
            raw_cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            if "data" in raw_cal
            else raw_cal
        )
        today_commits = None
    else:
        token = get_token()
        calendar = fetch_calendar(args.login, token)
        st_tmp = compute_stats(calendar)
        today_commits = fetch_today_commits(args.login, token, str(st_tmp["today"].get("date") or datetime.now(IST).strftime("%Y-%m-%d")))

    now_utc = datetime.now(timezone.utc)

    for theme, src, dst in (
        ("light", args.light, args.out_light or args.light),
        ("dark", args.dark, args.out_dark or args.dark),
    ):
        if not src:
            continue
        raw_svg = src.read_text(encoding="utf-8")
        enhanced = enhance_svg(raw_svg, calendar, theme, now_utc, args.trigger, today_commits=today_commits)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(enhanced, encoding="utf-8")
        print(f"Enhanced {theme} snake SVG -> {dst} ({len(enhanced):,} bytes)")


if __name__ == "__main__":
    main()
