"""Enhance Platane/snk contribution snake SVGs with labels, live synced daily HUD,
today's contributions, streak/peak metrics, and an animated 7-day breakdown.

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
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from build_assets import MONO, SANS, THEMES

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
        "glow_opacity": "0.10",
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
        "glow_opacity": "0.07",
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

    today = days[-1] if days else {"date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "contributionCount": 0, "weekday": 0}
    last7 = days[-7:] if len(days) >= 7 else days
    last7_total = sum(d["contributionCount"] for d in last7)

    # Best day (most recent tie-breaker)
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

    # Extract body elements inside <svg ...>...</svg>, excluding <desc> and <style>
    inner_match = re.search(r"<svg[^>]*>(.*)</svg>", raw_svg, re.S)
    inner = inner_match.group(1) if inner_match else ""
    body = re.sub(r"<desc>.*?</desc>", "", inner, flags=re.S)
    body = re.sub(r"<style>.*?</style>", "", body, flags=re.S).strip()

    # Map animated cell class -> eat percentage
    keyframes = {
        m.group(1): float(m.group(2))
        for m in re.finditer(r"@keyframes\s+(c[0-9a-z]+)\{([0-9.]+)%\{fill:var\(--c[1-4]\)\}", snk_style)
    }

    # Find all animated rects and map (x, y) -> calendar day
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

    # Deduplicate/nudge any identical percentages so CSS steps(1,end) stays strictly ordered
    for i in range(1, len(events)):
        if events[i]["pct"] <= events[i - 1]["pct"]:
            events[i]["pct"] = round(min(99.95, events[i - 1]["pct"] + 0.02), 2)

    # Tighten progress bar position from y="144" height="12" to y="120" height="7" rx="2"
    # and prepend a recessed background track right before the first .u rect.
    def rewrite_u_rect(m: re.Match) -> str:
        attrs = m.group(1)
        attrs = re.sub(r'height="12"', 'height="7" rx="2" ry="2"', attrs)
        attrs = re.sub(r'y="144"', 'y="120"', attrs)
        return f"<rect{attrs}/>"

    body = re.sub(r'<rect(\s+class="u\b[^"]*"[^>]*?)/?>', rewrite_u_rect, body)
    first_u = re.search(r'<rect\s+class="u\b', body)
    if first_u:
        track = '<rect x="0" y="120" width="848" height="7" rx="3.5" ry="3.5" fill="var(--ce)" opacity="0.9"/>'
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
    prev_month = None
    for col, w in enumerate(weeks):
        days = w["contributionDays"]
        if not days:
            continue
        # Detect month start inside this week (day == 1), or col == 0
        first_of_month = next((d for d in days if d["date"].endswith("-01")), None)
        if first_of_month:
            month = int(first_of_month["date"][5:7])
            if col - last_col >= 3:
                x = grid_x + (col * 16 + 2) * scale
                labels.append(
                    f'<text x="{x:.1f}" y="{y_pos:.1f}" font-family="{MONO}" '
                    f'font-size="11" fill="{color}">{MONTH_ABBR[month]}</text>'
                )
                last_col = col
                prev_month = month
        elif col == 0:
            month = int(days[0]["date"][5:7])
            # Only label col 0 if next month doesn't start within 2 weeks
            upcoming_first = any(
                d["date"].endswith("-01")
                for wk in weeks[1:3]
                for d in wk["contributionDays"]
            )
            if not upcoming_first:
                x = grid_x + (col * 16 + 2) * scale
                labels.append(
                    f'<text x="{x:.1f}" y="{y_pos:.1f}" font-family="{MONO}" '
                    f'font-size="11" fill="{color}">{MONTH_ABBR[month]}</text>'
                )
                last_col = col
                prev_month = month
    return "".join(labels)


def build_live_hud(events: list[dict], total: int, duration_ms: int, theme: str) -> tuple[str, str]:
    c = THEMES[theme]
    sc = STAGE_COLORS[theme]
    css_rules = []
    nodes = []

    if not events:
        nodes.append(
            f'<text x="548" y="51" font-family="{MONO}" font-size="12.5" fill="{c["muted"]}">'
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
        f'<text x="548" y="51" font-family="{MONO}" font-size="12.5" fill="{c["muted"]}">'
        f'Hunting {total:,} contributions...</text>'
        f'<text x="918" y="51" text-anchor="end" font-family="{MONO}" font-size="11.5" fill="{c["faint"]}">'
        f'0 / {total:,}</text>'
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
        unit = "contrib" if ev["count"] == 1 else "contribs"
        nodes.append(
            f'<g class="sk-e{idx}">'
            f'<text x="548" y="51" font-family="{MONO}" font-size="12.5" font-weight="600" fill="{c["text"]}">'
            f'{escape(date_str)}'
            f'<tspan fill="{c["faint"]}" font-weight="400"> · </tspan>'
            f'<tspan fill="{sc["contrib_green"]}" font-weight="700">+{ev["count"]} {unit}</tspan>'
            f'</text>'
            f'<text x="918" y="51" text-anchor="end" font-family="{MONO}" font-size="11.5" fill="{c["muted"]}">'
            f'{eaten_sum:,} / {eaten_total:,}</text>'
            f'</g>'
        )

    return "".join(css_rules), "".join(nodes)


def build_last7_bars(last7: list[dict], theme: str) -> str:
    c = THEMES[theme]
    sc = STAGE_COLORS[theme]
    max_val = max((d["contributionCount"] for d in last7), default=1)
    max_val = max(max_val, 1)

    y_base = 376
    max_h = 34
    bar_w = 22
    parts = []
    n = len(last7)
    start_cx = 874
    step = 44

    for i, day in enumerate(last7):
        cnt = int(day["contributionCount"])
        is_today = (i == n - 1)
        cx = start_cx + i * step
        bx = cx - bar_w / 2
        h = max(5, round((cnt / max_val) * max_h)) if cnt > 0 else 4
        by = y_base - h

        if cnt == 0:
            fill = c["grid"]
        else:
            fill = sc["levels"].get(day.get("contributionLevel", "FIRST_QUARTILE"), sc["contrib_green"])

        delay = 0.05 + i * 0.05
        stroke_attr = f' stroke="{c["teal"]}" stroke-width="1.5"' if is_today else ""
        glow_cls = " sk-today-bar" if is_today else ""
        parts.append(
            f'<rect class="sk-bar{glow_cls}" style="animation-delay:{delay:.2f}s;transform-origin:{cx}px {y_base}px" '
            f'x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{h}" rx="4" fill="{fill}"{stroke_attr}/>'
        )
        val_fill = c["teal"] if (is_today and cnt > 0) else (c["text"] if cnt > 0 else c["faint"])
        parts.append(
            f'<text class="sk-rise" style="animation-delay:{delay + 0.08:.2f}s" '
            f'x="{cx}" y="{by - 5:.1f}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="10.5" font-weight="{"700" if cnt > 0 else "500"}" fill="{val_fill}">{cnt}</text>'
        )
        wd = int(day.get("weekday", 0)) % 7
        lbl = "Today" if is_today else DAY_ABBR[wd]
        lbl_fill = c["teal"] if is_today else c["muted"]
        lbl_weight = "700" if is_today else "500"
        parts.append(
            f'<text x="{cx}" y="392" text-anchor="middle" font-family="{MONO}" '
            f'font-size="10" font-weight="{lbl_weight}" fill="{lbl_fill}">{lbl}</text>'
        )

    return "".join(parts)


def enhance_svg(raw_svg: str, calendar: dict, theme: str, updated_utc: datetime) -> str:
    c = THEMES[theme]
    sc = STAGE_COLORS[theme]
    st = compute_stats(calendar)
    parsed = parse_snk_svg(raw_svg, st["weeks"])

    grid_x = 96.0
    grid_y = 124.0
    scale = 1.22

    # Month & weekday labels
    month_svg = build_month_labels(st["weeks"], grid_x, scale, 93.0, c["muted"])
    weekday_svg = "".join(
        f'<text x="84" y="{grid_y + (row * 16 + 8) * scale + 3.8:.1f}" text-anchor="end" '
        f'font-family="{MONO}" font-size="11" fill="{c["muted"]}">{lbl}</text>'
        for row, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    # Live synchronized HUD
    hud_css, hud_nodes = build_live_hud(parsed["events"], st["total"], parsed["duration_ms"], theme)

    # Today pill
    today_cnt = int(st["today"]["contributionCount"])
    today_short = fmt_date(st["today"]["date"], include_year=False).upper()
    today_unit = "contribution" if today_cnt == 1 else "contributions"
    today_accent = c["teal"] if today_cnt > 0 else c["indigo"]

    # Updated timestamp
    updated_str = updated_utc.strftime("%b %d, %Y · %H:%M UTC")

    # Bottom 4 metrics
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
        x = 52 + i * 162
        if i:
            metric_parts.append(
                f'<line x1="{x - 16}" y1="330" x2="{x - 16}" y2="388" stroke="{c["border"]}" stroke-opacity=".65"/>'
            )
        metric_parts.append(
            f'<g class="sk-rise" style="animation-delay:{0.04 + i * 0.04:.2f}s">'
            f'<circle cx="{x + 4}" cy="335" r="3.5" fill="{accent}"/>'
            f'<text x="{x + 14}" y="339" font-family="{SANS}" font-size="11.5" font-weight="500" fill="{c["muted"]}">{escape(label)}</text>'
            f'<text x="{x}" y="369" font-family="{SANS}" font-size="24" font-weight="800" letter-spacing="-.5" fill="{c["text"]}">{escape(val)}</text>'
            f'<text x="{x}" y="388" font-family="{MONO}" font-size="10.5" fill="{c["faint"]}">{escape(sub)}</text>'
            f'</g>'
        )

    # Last 7 days bar chart
    last7_bars = build_last7_bars(st["last7"], theme)

    # Stage legend (Snake + Less [0..4] More)
    legend_squares = "".join(
        f'<rect x="{1028 + i * 14}" y="285" width="10" height="10" rx="2.5" '
        f'fill="var(--c{i})" stroke="var(--cb)" stroke-width="1"/>'
        for i in range(5)
    )
    dur_sec = parsed["duration_ms"] / 1000.0

    aria = (
        f"Contribution activity for {LOGIN}: {st['total']} contributions in the last 12 months, "
        f"{today_cnt} today, current streak {st['current_streak']} days, best day {best_cnt} on {best_date}"
    )

    custom_css = f"""
.sk-rise{{animation:sk-rise .45s cubic-bezier(.2,.7,.2,1) both}}
.sk-bar{{animation:sk-bar-up .55s cubic-bezier(.2,.8,.2,1) both}}
.sk-pulse{{animation:sk-pulse 2.4s ease-in-out infinite;transform-origin:42px 30px}}
.sk-pulse-today{{animation:sk-pulse 2.2s ease-in-out infinite;transform-origin:964px 39px}}
.sk-snake-dot{{animation:sk-dot 2s ease-in-out infinite}}
.sk-today-bar{{filter:drop-shadow(0 0 4px {c['teal']}55)}}
@keyframes sk-rise{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
@keyframes sk-bar-up{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@keyframes sk-pulse{{0%,100%{{transform:scale(1);opacity:1}}50%{{transform:scale(1.7);opacity:.3}}}}
@keyframes sk-dot{{0%,100%{{opacity:1}}50%{{opacity:.45}}}}
{hud_css}
""".strip()

    return f"""<svg width="1200" height="416" viewBox="0 0 1200 416" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(aria)}">
  <desc>Enhanced GitHub contribution snake generated with Platane/snk + custom daily activity telemetry</desc>
  <style>
{parsed['snk_style']}
{custom_css}
  </style>
  <defs>
    <clipPath id="sk-frame"><rect width="1200" height="416" rx="16"/></clipPath>
    <radialGradient id="sk-glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(1120 10) scale(460 220)">
      <stop offset="0" stop-color="{c['indigo']}" stop-opacity="{sc['glow_opacity']}"/>
      <stop offset="1" stop-color="{c['indigo']}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <!-- Outer card -->
  <g clip-path="url(#sk-frame)">
    <rect width="1200" height="416" fill="{c['panel']}"/>
    <rect width="1200" height="416" fill="url(#sk-glow)"/>
  </g>
  <rect x=".75" y=".75" width="1198.5" height="414.5" rx="15.25" stroke="{c['border']}" stroke-width="1.5"/>

  <!-- Header: Title & Subtitle -->
  <g class="sk-rise">
    <circle class="sk-pulse" cx="42" cy="30" r="4.5" fill="{c['teal']}"/>
    <circle cx="42" cy="30" r="4.5" fill="{c['teal']}"/>
    <text x="56" y="36" font-family="{SANS}" font-size="19" font-weight="700" fill="{c['text']}">Contribution Activity</text>
    <text x="36" y="57" font-family="{MONO}" font-size="11.5" fill="{c['muted']}">{st['total']:,} contributions · {st['active_days']} active days · updated {escape(updated_str)}</text>
  </g>

  <!-- Header Pill 1: Live Animated Snake Feed -->
  <g>
    <rect x="516" y="16" width="416" height="46" rx="11" fill="{c['panel2']}" stroke="{c['border']}"/>
    <rect class="sk-snake-dot" x="530" y="33" width="11" height="11" rx="3" fill="{c['indigo']}"/>
    <text x="548" y="31" font-family="{MONO}" font-size="9.5" font-weight="700" letter-spacing=".8" fill="{c['indigo']}">LIVE SNAKE FEED · DAY CONTRIBUTIONS</text>
    {hud_nodes}
  </g>

  <!-- Header Pill 2: Today's Contributions (Updated Daily) -->
  <g class="sk-rise" style="animation-delay:.05s">
    <rect x="946" y="16" width="220" height="46" rx="11" fill="{today_accent}" fill-opacity=".10" stroke="{today_accent}" stroke-opacity=".42"/>
    <circle class="sk-pulse-today" cx="964" cy="39" r="4.5" fill="{today_accent}"/>
    <circle cx="964" cy="39" r="4.5" fill="{today_accent}"/>
    <text x="978" y="31" font-family="{MONO}" font-size="9.5" font-weight="700" letter-spacing=".8" fill="{today_accent}">TODAY · {escape(today_short)}</text>
    <text x="978" y="51" font-family="{SANS}" font-size="15.5" font-weight="700" fill="{c['text']}">{today_cnt:,} {today_unit}</text>
  </g>

  <!-- Recessed Snake Stage -->
  <rect x="34" y="76" width="1132" height="228" rx="12" fill="{sc['stage_bg']}" stroke="{c['border']}" stroke-opacity=".85"/>
  {month_svg}
  {weekday_svg}
  <g transform="translate({grid_x:g}, {grid_y:g}) scale({scale:g})">
    {parsed['body']}
  </g>

  <!-- Stage Legend Footer -->
  <text x="96" y="294" font-family="{MONO}" font-size="10" fill="{c['faint']}">SNAKE RUN · {dur_sec:.1f}s LOOP</text>
  <rect x="914" y="285" width="10" height="10" rx="3" fill="var(--cs)"/>
  <text x="930" y="294" font-family="{MONO}" font-size="10.5" fill="{c['muted']}">Snake</text>
  <text x="975" y="294" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{c['faint']}">·</text>
  <text x="1020" y="294" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{c['muted']}">Less</text>
  {legend_squares}
  <text x="1102" y="294" font-family="{MONO}" font-size="10.5" fill="{c['muted']}">More</text>

  <!-- Bottom Left: Daily Metrics Panel -->
  <rect x="34" y="318" width="648" height="82" rx="12" fill="{c['panel2']}" stroke="{c['border']}"/>
  {''.join(metric_parts)}

  <!-- Bottom Right: Animated Last 7 Days Breakdown -->
  <rect x="696" y="318" width="470" height="82" rx="12" fill="{c['panel2']}" stroke="{c['border']}"/>
  <g class="sk-rise" style="animation-delay:.08s">
    <text x="714" y="339" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing=".6" fill="{c['muted']}">LAST 7 DAYS</text>
    <text x="714" y="370" font-family="{SANS}" font-size="26" font-weight="800" letter-spacing="-.6" fill="{c['text']}">{st['last7_total']:,}</text>
    <text x="714" y="388" font-family="{SANS}" font-size="11" fill="{c['faint']}">daily contributions</text>
  </g>
  <line x1="838" y1="330" x2="838" y2="388" stroke="{c['border']}" stroke-opacity=".65"/>
  {last7_bars}
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Enhance Platane/snk SVGs with labels and animated daily telemetry.")
    parser.add_argument("--light", type=Path, help="Path to light-mode snake SVG")
    parser.add_argument("--dark", type=Path, help="Path to dark-mode snake SVG")
    parser.add_argument("--out-light", type=Path, help="Optional output path for light SVG (defaults to --light)")
    parser.add_argument("--out-dark", type=Path, help="Optional output path for dark SVG (defaults to --dark)")
    parser.add_argument("--login", default=LOGIN, help="GitHub username")
    parser.add_argument("--calendar-json", type=Path, help="Optional cached GraphQL JSON for offline testing")
    args = parser.parse_args()

    if args.calendar_json:
        raw_cal = json.loads(args.calendar_json.read_text(encoding="utf-8"))
        calendar = (
            raw_cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            if "data" in raw_cal
            else raw_cal
        )
    else:
        token = get_token()
        calendar = fetch_calendar(args.login, token)

    now_utc = datetime.now(timezone.utc)

    for theme, src, dst in (
        ("light", args.light, args.out_light or args.light),
        ("dark", args.dark, args.out_dark or args.dark),
    ):
        if not src:
            continue
        raw_svg = src.read_text(encoding="utf-8")
        enhanced = enhance_svg(raw_svg, calendar, theme, now_utc)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(enhanced, encoding="utf-8")
        print(f"Enhanced {theme} snake SVG -> {dst} ({len(enhanced):,} bytes)")


if __name__ == "__main__":
    main()
