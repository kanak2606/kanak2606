"""Generate animated, live-data-driven SVG assets for the profile README (dark + light).

Run:  python scripts/build_assets.py
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"
SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'Cascadia Code', Consolas, Menlo, monospace"
IST = timezone(timedelta(hours=5, minutes=30))

THEMES = {
    "dark": dict(
        bg1="#0D1117", bg2="#111827", panel="#161B22", panel2="#1C2330", border="#30363D",
        text="#F0F6FC", muted="#9DA7B3", faint="#6E7681", grid="#1F2937",
        indigo="#818CF8", amber="#FBBF24", teal="#2DD4BF", pink="#F472B6",
        sky="#38BDF8", lime="#A3E635", green="#3FB950", orb=0.30,
    ),
    "light": dict(
        bg1="#FFFFFF", bg2="#F6F8FA", panel="#FFFFFF", panel2="#F6F8FA", border="#D0D7DE",
        text="#1F2328", muted="#57606A", faint="#8C959F", grid="#E5E7EB",
        indigo="#6366F1", amber="#D97706", teal="#0D9488", pink="#DB2777",
        sky="#0284C7", lime="#65A30D", green="#1A7F37", orb=0.18,
    ),
}

LANG_PALETTE = {
    "JavaScript": "#F1E05A",
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "Jupyter Notebook": "#DA5B0B",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "PowerShell": "#012456",
    "Shell": "#89E051",
    "C++": "#F34B7D",
    "Batchfile": "#C1F12E",
}


def save(name: str, theme: str, svg: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}-{theme}.svg").write_text(svg.strip() + "\n", encoding="utf-8")


def esc_attr(text: str) -> str:
    return escape(text, {'"': "&quot;", "'": "&apos;"})


def trunc(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 1)].rstrip() + "…"


def fmt_ist(dt_utc: datetime) -> tuple[str, str, str]:
    dt_ist = dt_utc.astimezone(IST)
    return (
        dt_ist.strftime("%b %d, %Y · %H:%M IST"),
        dt_ist.strftime("%b %d · %H:%M IST"),
        dt_ist.strftime("%H:%M IST"),
    )


def fmt_iso_short(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(IST)
    return dt.strftime("%b %d, %Y")


def fmt_bytes(size: int) -> str:
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f} MB"
    if size >= 1_000:
        return f"{size / 1_000:.0f} KB"
    return f"{size} B"


def keyframes_track(start: float, total: float = 1.0, type_len: float = 0.09, hold: float = 0.11, erase: float = 0.04):
    """(keyTime, fraction-visible) pairs for one phrase in a looping typewriter."""
    pts = [
        (0.0, 0.0), (start, 0.0), (start + type_len, 1.0),
        (start + type_len + hold, 1.0), (start + type_len + hold + erase, 0.0), (total, 0.0),
    ]
    clean = {}
    for t, v in pts:
        clean[round(t, 4)] = v
    return sorted(clean.items())


DEFAULT_METRICS = {
    "total_contributions": 280,
    "public_commits": 57,
    "private_contributions": 220,
    "new_repos": 3,
    "public_projects": 7,
    "private_repos": 12,
    "total_repos": 22,
    "total_all_commits": 300,
    "total_public_commits": 70,
    "since_year": "2020",
    "today_date": "2026-12-05",
    "today_count": 0,
    "today_commits": 0,
    "today_public_commits": 0,
    "today_private_contribs": 0,
    "last7_total": 56,
    "current_streak": 7,
    "longest_streak": 12,
    "best_day_count": 17,
    "latest_project": {
        "name": "nexusflow",
        "commits": 34,
        "stars": 0,
        "lang": "JavaScript",
        "pushed_at": "2026-12-05T09:48:04Z",
        "last_commit_msg": "feat(studio): highlight canvas nodes with latest run status badges",
    },
    "top_languages": [
        {"name": "JavaScript", "size": 1400590, "pct": 64.9, "color": "#F1E05A"},
        {"name": "Jupyter Notebook", "size": 761871, "pct": 35.3, "color": "#DA5B0B"},
        {"name": "Python", "size": 476197, "pct": 22.1, "color": "#3572A5"},
    ],
    "monthly_series": [
        ("Jan", 0), ("Feb", 12), ("Mar", 18), ("Apr", 8), ("May", 4), ("Jun", 45),
        ("Jul", 10), ("Aug", 22), ("Sep", 15), ("Oct", 30), ("Nov", 44), ("Dec", 56),
    ],
    "recent_public_repos": [],
    "repos_by_name": {},
    "updated_utc": datetime.now(timezone.utc),
    "trigger_label": "manual sync",
}


# --------------------------------------------------------------------------- header
def header(t: str, name: str, m: dict | None = None) -> str:
    c = THEMES[t]
    m = m or DEFAULT_METRICS
    _, ist_short, ist_time = fmt_ist(m["updated_utc"])
    latest = m.get("latest_project") or {}
    latest_name = latest.get("name", "nexusflow")
    latest_msg = trunc(latest.get("last_commit_msg") or "live sync active", 35)
    top_langs = [
        l["name"].replace("Jupyter Notebook", "Jupyter")
        for l in m.get("top_languages", [])[:3]
    ] or ["Python", "JavaScript", "Jupyter"]
    short_map = {"JavaScript": "JS", "TypeScript": "TS", "Jupyter": "Jupyter"}
    chip_langs = [short_map.get(x, x) for x in top_langs[:3]]
    lang_chip = " · ".join(chip_langs)

    phrases = [
        "building local-first AI agents",
        "wiring MCP into everyday tools",
        "automating the repetitive stuff",
        "turning raw data into insight",
    ]
    char_w, x0, y0 = 13.2, 92, 186
    n = len(phrases)
    typing = []
    for i, p in enumerate(phrases):
        w = len(p) * char_w + 4
        track = keyframes_track(i / n)
        kt = ";".join(f"{k:g}" for k, _ in track)
        wv = ";".join(f"{v * w:.1f}" for _, v in track)
        base_w = w if i == 0 else 0
        typing.append(f"""
    <clipPath id="type{i}"><rect x="{x0}" y="{y0 - 24}" width="{base_w:.1f}" height="34">
      <animate attributeName="width" values="{wv}" keyTimes="{kt}" dur="16s" repeatCount="indefinite"/>
    </rect></clipPath>
    <text clip-path="url(#type{i})" x="{x0}" y="{y0}" font-family="{MONO}" font-size="22" fill="{c['text']}">{escape(p)}</text>""")

    cur_pts = {}
    for i, p in enumerate(phrases):
        w = len(p) * char_w + 4
        for k, v in keyframes_track(i / n):
            if v > 0 or k not in cur_pts:
                cur_pts[k] = max(cur_pts.get(k, 0), v * w)
    cur = sorted(cur_pts.items())
    cur_kt = ";".join(f"{k:g}" for k, _ in cur)
    cur_x = ";".join(f"{x0 + v + 2:.1f}" for _, v in cur)

    chips = ["AI Agents", "MCP", "Automation", "Data Science", trunc(lang_chip, 24)]
    chip_svg, cx = [], 56
    for i, ch in enumerate(chips):
        w = len(ch) * 7.9 + 28
        chip_svg.append(f"""
    <g class="rise" style="animation-delay:{0.9 + i * 0.12:.2f}s">
      <rect x="{cx}" y="226" width="{w:.0f}" height="30" rx="15" fill="{c['panel2']}" stroke="{c['border']}"/>
      <text x="{cx + w / 2:.0f}" y="246" text-anchor="middle" font-family="{MONO}" font-size="12.5" fill="{c['muted']}">{escape(ch)}</text>
    </g>""")
        cx += w + 10

    today_commits = int(m.get("today_commits", m.get("today_count", 0)))
    term_lines = [
        ("$", "gh pulse --live", c["teal"], c["text"]),
        ("", trunc(f"{m['total_contributions']:,} contribs · {today_commits}c today · {m['current_streak']}d streak", 38), None, c["indigo"]),
        ("$", trunc(f"git log -1 {latest_name}", 34), c["teal"], c["text"]),
        ("", latest_msg, None, c["muted"]),
        ("$", "sync --status", c["teal"], c["text"]),
        ("", trunc(f"live · {ist_short}", 37), None, c["amber"]),
    ]
    term = []
    for i, (pr, txt, pc, tc) in enumerate(term_lines):
        y = 116 + i * 25
        prompt = f'<tspan fill="{pc}">{pr} </tspan>' if pr else ""
        term.append(
            f'<text class="line" style="animation-delay:{0.6 + i * 0.35:.2f}s" x="796" y="{y}" '
            f'font-family="{MONO}" font-size="13.5" fill="{tc}">{prompt}{escape(txt)}</text>'
        )
    return f"""
<svg width="1200" height="300" viewBox="0 0 1200 300" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc_attr(name)} — live GitHub portfolio updated {esc_attr(ist_short)}">
  <style>
    .rise {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) both; }}
    .line {{ animation: line .5s ease-out both; }}
    .orb1 {{ animation: drift1 18s ease-in-out infinite alternate; }}
    .orb2 {{ animation: drift2 22s ease-in-out infinite alternate; }}
    .orb3 {{ animation: drift3 26s ease-in-out infinite alternate; }}
    .grid {{ animation: pan 30s linear infinite; }}
    .blink {{ animation: blink 1s steps(1) infinite; }}
    .pulse {{ animation: pulse 2.4s ease-in-out infinite; transform-origin: 72px 64px; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes line {{ from {{ opacity: 0; transform: translateX(-8px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes drift1 {{ to {{ transform: translate(-140px, 60px); }} }}
    @keyframes drift2 {{ to {{ transform: translate(160px, -50px); }} }}
    @keyframes drift3 {{ to {{ transform: translate(-90px, -70px); }} }}
    @keyframes pan {{ to {{ transform: translate(-40px, -40px); }} }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @keyframes pulse {{ 0%,100% {{ transform: scale(1); opacity: 1; }} 50% {{ transform: scale(1.6); opacity: .35; }} }}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1200" y2="300" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{c['bg1']}"/><stop offset="1" stop-color="{c['bg2']}"/>
    </linearGradient>
    <linearGradient id="nameGrad" x1="56" y1="0" x2="560" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{c['text']}"/><stop offset=".55" stop-color="{c['indigo']}"/><stop offset="1" stop-color="{c['pink']}"/>
    </linearGradient>
    <pattern id="dots" width="40" height="40" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.2" fill="{c['grid']}"/>
    </pattern>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>
    <clipPath id="frame"><rect width="1200" height="300" rx="18"/></clipPath>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="1200" height="300" fill="url(#bg)"/>
    <rect class="grid" x="0" y="0" width="1260" height="360" fill="url(#dots)"/>
    <circle class="orb1" cx="980" cy="40" r="150" fill="{c['indigo']}" opacity="{c['orb']}" filter="url(#blur)"/>
    <circle class="orb2" cx="160" cy="300" r="140" fill="{c['amber']}" opacity="{c['orb'] * .7:.2f}" filter="url(#blur)"/>
    <circle class="orb3" cx="640" cy="320" r="120" fill="{c['teal']}" opacity="{c['orb'] * .7:.2f}" filter="url(#blur)"/>
  </g>
  <rect x=".75" y=".75" width="1198.5" height="298.5" rx="17.25" stroke="{c['border']}" stroke-width="1.5"/>

  <!-- greeting -->
  <g class="rise" style="animation-delay:.1s">
    <circle class="pulse" cx="72" cy="64" r="5" fill="{c['teal']}"/>
    <circle cx="72" cy="64" r="5" fill="{c['teal']}"/>
    <text x="88" y="69" font-family="{MONO}" font-size="14" fill="{c['muted']}">hello, world — live · {escape(ist_short)}</text>
  </g>
  <text class="rise" style="animation-delay:.3s" x="54" y="136" font-family="{SANS}" font-size="58" font-weight="800" letter-spacing="-1.5" fill="url(#nameGrad)">{escape(name)}</text>

  <!-- typewriter -->
  <g class="rise" style="animation-delay:.55s">
    <text x="58" y="{y0}" font-family="{MONO}" font-size="22" fill="{c['indigo']}">&gt;_</text>
    {''.join(typing)}
    <rect class="blink" x="{x0 + len(phrases[0]) * char_w + 6:.1f}" y="{y0 - 19}" width="11" height="24" fill="{c['amber']}">
      <animate attributeName="x" values="{cur_x}" keyTimes="{cur_kt}" dur="16s" repeatCount="indefinite"/>
    </rect>
  </g>
  {''.join(chip_svg)}

  <!-- terminal -->
  <g class="rise" style="animation-delay:.4s">
    <rect x="770" y="44" width="380" height="224" rx="14" fill="{c['panel']}" fill-opacity=".92" stroke="{c['border']}"/>
    <path d="M770 58a14 14 0 0 1 14-14h352a14 14 0 0 1 14 14v22H770z" fill="{c['panel2']}"/>
    <circle cx="792" cy="62" r="5.5" fill="#FF5F57"/><circle cx="810" cy="62" r="5.5" fill="#FEBC2E"/><circle cx="828" cy="62" r="5.5" fill="#28C840"/>
    <text x="960" y="67" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c['faint']}">~/kanak — live · {escape(ist_time)}</text>
    {''.join(term)}
    <text class="line" style="animation-delay:2.8s" x="796" y="261" font-family="{MONO}" font-size="13.5" fill="{c['teal']}">$ <tspan fill="{c['muted']}">watching {m['total_repos']} repos </tspan><tspan class="blink" fill="{c['text']}">▍</tspan></text>
  </g>
</svg>"""


# --------------------------------------------------------------------------- stats strip
def stats(t: str, m: dict | None = None) -> str:
    c = THEMES[t]
    m = m or DEFAULT_METRICS
    ist_full, _, _ = fmt_ist(m["updated_utc"])
    utc_short = m["updated_utc"].strftime("%H:%M UTC")
    latest = m.get("latest_project") or {}
    latest_name = latest.get("name", "nexusflow")
    latest_commits = latest.get("commits", 0)
    top_langs = [l["name"].replace("Jupyter Notebook", "Jupyter") for l in m.get("top_languages", [])[:3]] or ["Python", "JavaScript", "Jupyter"]
    primary_lang = "Python" if any(l["name"] == "Python" for l in m.get("top_languages", [])) else top_langs[0]
    secondary_langs = [x for x in top_langs if x != primary_lang][:2] or ["JavaScript", "Jupyter"]
    primary_obj = next((l for l in m.get("top_languages", []) if l["name"] == primary_lang), None)
    py_repo_count = sum(
        1 for r in (m.get("recent_public_repos") or [])
        if r.get("lang") == "Python" or any(lg.get("name") == "Python" for lg in (r.get("langs") or []))
    )

    today_commits = int(m.get("today_commits", m.get("today_count", 0)))
    today_pub = int(m.get("today_public_commits", today_commits))
    today_priv = int(m.get("today_private_contribs", 0))
    today_cnt = int(m.get("today_count", today_commits))
    today_accent = c["green"] if today_commits > 0 else c["indigo"]
    today_goal = max(int(m.get("best_day_count", 0)), 10)
    today_ratio = min(1.0, max(0.08 if today_commits > 0 else 0.0, today_commits / today_goal))

    short_stack = {"JavaScript": "JS", "TypeScript": "TS", "Jupyter Notebook": "Jupyter"}
    sec_short = [short_stack.get(x, x) for x in secondary_langs]

    contrib_sub = f"{m['public_commits']} pub · {m['private_contributions']} priv · {m['new_repos']} new"
    today_sub = f"{today_pub} pub · {today_priv} priv" if today_commits == today_cnt else f"{today_pub} pub · {today_priv} priv · {today_cnt} tot"
    proj_sub = f"{m['private_repos']} priv · {m['total_all_commits']:,} commits"
    streak_sub = f"{m['last7_total']} in 7d · best {m['best_day_count']}"
    stack_sub = f"{' · '.join(sec_short)} · since {m['since_year']}"

    cols = [
        ("Contributions · 12m", f"{m['total_contributions']:,}", contrib_sub, c["indigo"], 1.0),
        ("Today's commits", f"{today_commits:,}", today_sub, today_accent, today_ratio),
        ("Public projects", str(m["public_projects"]), proj_sub, c["teal"], min(1.0, max(0.25, m["public_projects"] / max(m["total_repos"], 1)))),
        ("Current streak", f"{m['current_streak']}d", streak_sub, c["amber"], min(1.0, max(0.2, m["current_streak"] / max(m["longest_streak"], 1)))),
        ("Primary language", primary_lang, stack_sub, c["pink"], min(1.0, max(0.35, py_repo_count / max(m["public_projects"], 1))) if primary_obj else 0.7),
    ]
    parts = []
    for i, (label, big, sub, accent, fill_ratio) in enumerate(cols):
        x = 36 + i * 232
        bar_track_w = 192.0
        bar_w = max(18.0, min(bar_track_w, bar_track_w * fill_ratio)) if fill_ratio > 0 else 0.0
        big_font = "32" if len(big) > 8 else "36"
        parts.append(f"""
  <g class="rise" style="animation-delay:{0.12 + i * 0.10:.2f}s">
    <text x="{x}" y="44" font-family="{SANS}" font-size="13" font-weight="600" fill="{c['muted']}">{escape(label)}</text>
    <text x="{x}" y="88" font-family="{SANS}" font-size="{big_font}" font-weight="800" letter-spacing="-1" fill="{c['text']}">{escape(big)}</text>
    <rect x="{x}" y="102" width="{bar_track_w:.0f}" height="4" rx="2" fill="{c['grid']}"/>
    <rect class="bar" style="animation-delay:{0.32 + i * 0.10:.2f}s; transform-origin:{x}px 104px" x="{x}" y="102" width="{bar_w:.1f}" height="4" rx="2" fill="{accent}"/>
    <text x="{x}" y="128" font-family="{SANS}" font-size="12" fill="{c['faint']}">{escape(trunc(sub, 30))}</text>
  </g>""")
        if i:
            parts.append(f'<line x1="{x - 20}" y1="28" x2="{x - 20}" y2="132" stroke="{c["border"]}" stroke-opacity=".6"/>')

    trig = trunc(m.get("trigger_label") or "live event", 30)
    return f"""
<svg width="1200" height="186" viewBox="0 0 1200 186" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{m['total_contributions']} contributions in the last 12 months, {today_commits} commits today, {m['public_projects']} public projects, updated {esc_attr(ist_full)}">
  <style>
    .rise {{ animation: rise .8s cubic-bezier(.2,.7,.2,1) both; }}
    .bar {{ animation: grow 1.3s cubic-bezier(.2,.7,.2,1) both; }}
    .livepulse {{ animation: livepulse 2.2s ease-in-out infinite; transform-origin: 46px 164px; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    @keyframes livepulse {{ 0%,100% {{ transform: scale(1); opacity: 1; }} 50% {{ transform: scale(1.7); opacity: .35; }} }}
  </style>
  <rect x=".75" y=".75" width="1198.5" height="184.5" rx="16" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1.5"/>
  {''.join(parts)}
  <line x1="28" y1="144" x2="1172" y2="144" stroke="{c['border']}" stroke-opacity=".65"/>
  <circle class="livepulse" cx="46" cy="164" r="4.5" fill="{c['teal']}"/>
  <circle cx="46" cy="164" r="4.5" fill="{c['teal']}"/>
  <text x="60" y="169" font-family="{MONO}" font-size="12.5" font-weight="700" fill="{c['teal']}">LAST UPDATED</text>
  <text x="164" y="169" font-family="{MONO}" font-size="12.5" fill="{c['muted']}">{escape(ist_full)} ({escape(utc_short)})</text>
  <text x="1162" y="169" text-anchor="end" font-family="{MONO}" font-size="12.5" fill="{c['faint']}">trigger: {escape(trig)} · latest: {escape(latest_name)} ({latest_commits} commits)</text>
</svg>"""


# --------------------------------------------------------------------------- live languages + 12-month velocity
def activity(t: str, m: dict | None = None) -> str:
    c = THEMES[t]
    m = m or DEFAULT_METRICS
    _, ist_short, _ = fmt_ist(m["updated_utc"])

    langs = m.get("top_languages") or DEFAULT_METRICS["top_languages"]
    total_bytes = sum(l["size"] for l in langs) or 1

    # Stacked animated language bar (x=40..548, width=508)
    bar_x = 40.0
    bar_w = 508.0
    bar_segs = []
    cur_x = bar_x
    for idx, l in enumerate(langs[:6]):
        seg_w = (l["size"] / total_bytes) * bar_w
        if idx == len(langs[:6]) - 1:
            seg_w = (bar_x + bar_w) - cur_x
        if seg_w < 2:
            continue
        col = l.get("color") or LANG_PALETTE.get(l["name"], c["indigo"])
        bar_segs.append(
            f'<rect class="growx" style="animation-delay:{0.15 + idx * 0.08:.2f}s;transform-origin:{bar_x:.1f}px 88px" '
            f'x="{cur_x:.1f}" y="80" width="{seg_w:.1f}" height="14" fill="{col}">'
            f'<title>{escape(l["name"])}: {l["pct"]:.1f}% ({fmt_bytes(l["size"])})</title></rect>'
        )
        cur_x += seg_w

    lang_rows = []
    for idx, l in enumerate(langs[:6]):
        col_i = idx % 2
        row_i = idx // 2
        lx = 40 + col_i * 260
        ly = 122 + row_i * 34
        col = l.get("color") or LANG_PALETTE.get(l["name"], c["indigo"])
        lname = l["name"].replace("Jupyter Notebook", "Jupyter")
        lang_rows.append(
            f'<g class="rise" style="animation-delay:{0.25 + idx * 0.07:.2f}s">'
            f'<circle cx="{lx + 6}" cy="{ly}" r="5" fill="{col}"/>'
            f'<text x="{lx + 18}" y="{ly + 4}" font-family="{SANS}" font-size="13.5" font-weight="600" fill="{c["text"]}">{escape(trunc(lname, 14))}</text>'
            f'<text x="{lx + 236}" y="{ly + 4}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{c["muted"]}">{l["pct"]:.1f}% · {fmt_bytes(l["size"])}</text>'
            f'</g>'
        )

    # 12-Month Contribution Velocity chart (x=612..1160)
    monthly = m.get("monthly_series") or DEFAULT_METRICS["monthly_series"]
    max_m = max((cnt for _, cnt in monthly), default=1) or 1
    chart_x0 = 626.0
    chart_y_top = 82.0
    chart_y_base = 190.0
    chart_h = chart_y_base - chart_y_top
    slot_w = 520.0 / max(len(monthly), 1)
    bar_width = min(26.0, slot_w * 0.58)
    m_bars = []
    # Reference line
    m_bars.append(
        f'<line x1="616" y1="{chart_y_top:.1f}" x2="1158" y2="{chart_y_top:.1f}" stroke="{c["border"]}" stroke-dasharray="4 4" stroke-opacity=".5"/>'
        f'<line x1="616" y1="{chart_y_base:.1f}" x2="1158" y2="{chart_y_base:.1f}" stroke="{c["border"]}" stroke-opacity=".8"/>'
    )
    for i, (mlbl, cnt) in enumerate(monthly):
        bx = chart_x0 + i * slot_w + (slot_w - bar_width) / 2.0
        bh = max(3.0, (cnt / max_m) * chart_h) if cnt > 0 else 3.0
        by = chart_y_base - bh
        is_latest = i == len(monthly) - 1
        col = c["teal"] if is_latest else (c["indigo"] if cnt > 0 else c["grid"])
        m_bars.append(
            f'<g>'
            f'<rect class="growy" style="animation-delay:{0.15 + i * 0.05:.2f}s;transform-origin:{bx + bar_width / 2:.1f}px {chart_y_base:.1f}px" '
            f'x="{bx:.1f}" y="{by:.1f}" width="{bar_width:.1f}" height="{bh:.1f}" rx="4" fill="{col}">'
            f'<title>{escape(mlbl)}: {cnt} contributions</title></rect>'
        )
        if cnt > 0:
            m_bars.append(
                f'<text class="rise" style="animation-delay:{0.3 + i * 0.05:.2f}s" x="{bx + bar_width / 2:.1f}" y="{by - 6:.1f}" '
                f'text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="{c["teal"] if is_latest else c["muted"]}">{cnt}</text>'
            )
        m_bars.append(
            f'<text x="{bx + bar_width / 2:.1f}" y="{chart_y_base + 18:.1f}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="11.5" font-weight="{"700" if is_latest else "500"}" fill="{c["teal"] if is_latest else c["faint"]}">{escape(mlbl)}</text>'
        )
        m_bars.append("</g>")

    # Bottom recent public repos ticker
    recent = m.get("recent_public_repos") or []
    ticker_items = []
    for idx, repo in enumerate(recent[:3]):
        tx = 40 + idx * 380
        is_first = idx == 0
        dot_col = c["teal"] if is_first else c["indigo"]
        p_iso = repo.get("pushed_at")
        rdate = datetime.fromisoformat(p_iso.replace("Z", "+00:00")).astimezone(IST).strftime("%b %d") if p_iso else "—"
        rlang = (repo.get("lang") or "Code").replace("Jupyter Notebook", "Jupyter")
        rname = trunc(repo["name"], 16)
        rlabel = trunc(f"{rname} · {rlang} · {repo['commits']}c · {rdate}", 44)
        ticker_items.append(
            f'<g class="rise" style="animation-delay:{0.4 + idx * 0.1:.2f}s">'
            f'<rect x="{tx}" y="266" width="356" height="40" rx="10" fill="{c["panel2"]}" stroke="{c["border"]}"/>'
            f'<circle cx="{tx + 18}" cy="286" r="4.5" fill="{dot_col}"/>'
            f'<text x="{tx + 32}" y="291" font-family="{MONO}" font-size="12" fill="{c["text"] if is_first else c["muted"]}">{escape(rlabel)}</text>'
            f'</g>'
        )

    return f"""
<svg width="1200" height="328" viewBox="0 0 1200 328" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Live languages and 12-month contribution velocity updated {esc_attr(ist_short)}">
  <style>
    .rise {{ animation: rise .7s cubic-bezier(.2,.7,.2,1) both; }}
    .growx {{ animation: growx 1.1s cubic-bezier(.2,.7,.2,1) both; }}
    .growy {{ animation: growy .95s cubic-bezier(.2,.7,.2,1) both; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes growx {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    @keyframes growy {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
  </style>
  <defs>
    <clipPath id="langbar"><rect x="40" y="80" width="508" height="14" rx="7"/></clipPath>
  </defs>
  <rect x=".75" y=".75" width="1198.5" height="326.5" rx="16" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1.5"/>

  <text x="40" y="42" font-family="{SANS}" font-size="18" font-weight="700" fill="{c['text']}">Languages &amp; 12-Month Velocity</text>
  <text x="40" y="62" font-family="{MONO}" font-size="12" fill="{c['faint']}">computed live across public repositories</text>
  <text x="1160" y="42" text-anchor="end" font-family="{MONO}" font-size="12" font-weight="600" fill="{c['teal']}">LIVE · {escape(ist_short)}</text>

  <line x1="582" y1="74" x2="582" y2="236" stroke="{c['border']}" stroke-opacity=".6"/>

  <!-- Left: Languages -->
  <g clip-path="url(#langbar)">
    <rect x="40" y="80" width="508" height="14" fill="{c['grid']}"/>
    {''.join(bar_segs)}
  </g>
  {''.join(lang_rows)}

  <!-- Right: Monthly velocity -->
  <text x="616" y="64" font-family="{MONO}" font-size="12" font-weight="600" fill="{c['muted']}">MONTHLY CONTRIBUTIONS (LAST 12M)</text>
  {''.join(m_bars)}

  <!-- Bottom ticker -->
  <line x1="28" y1="248" x2="1172" y2="248" stroke="{c['border']}" stroke-opacity=".5"/>
  {''.join(ticker_items)}
</svg>"""


# --------------------------------------------------------------------------- project cards
ICONS = {
    "flow": '<circle cx="6" cy="8" r="4"/><circle cx="26" cy="8" r="4"/><circle cx="16" cy="26" r="4"/><path d="M10 8h12M8 11l6 11M24 11l-6 11"/>',
    "brain": '<path d="M16 4v24M16 7a5 5 0 0 0-9 3 5 5 0 0 0-2 8 5 5 0 0 0 4 7 4 4 0 0 0 7 1M16 7a5 5 0 0 1 9 3 5 5 0 0 1 2 8 5 5 0 0 1-4 7 4 4 0 0 1-7 1"/>',
    "mic": '<rect x="11" y="3" width="10" height="16" rx="5"/><path d="M6 15a10 10 0 0 0 20 0M16 25v4M11 29h10"/>',
    "chat": '<path d="M5 6h22v15H14l-6 5v-5H5z"/><path d="M10 12h12M10 16h8"/>',
    "chart": '<path d="M4 28h24M8 24v-8M14 24V10M20 24v-6M26 24V6"/>',
    "trend": '<path d="M4 28h24"/><path d="M5 22l7-7 5 4 10-11"/><path d="M21 8h6v6"/>',
}

CARDS = [
    ("nexusflow", "NexusFlow", "nexusflow", "AI AGENTS", "2026",
     "Drag-and-drop studio for composing agent pipelines: triggers, Gemini CLI workers, GitHub-synced skills and ready-made templates.",
     ["JavaScript", "Node.js", "Gemini CLI"], "indigo", "flow"),
    ("manifest", "Manifest", "manifest", "PKM · MCP", "2026",
     "Self-hosted second brain with notes, wikilinks, habits, focus timer, a built-in MCP server and a live kiosk display.",
     ["FastAPI", "SQLite FTS5", "MCP"], "teal", "brain"),
    ("voice", "Voice Assistant", "Voice-Assistant", "VOICE AI", "2023",
     "Windows desktop assistant that listens for spoken commands, searches Wikipedia, opens sites, plays music and tells the time.",
     ["Python", "pyttsx3", "SpeechRecognition"], "amber", "mic"),
    ("whatsapp", "WhatsApp AI Bot", "Whatsapp-Chatbot-Openai-Twilio", "CHATBOT", "2023",
     "WhatsApp chatbot that replies with OpenAI-generated text or images over Twilio webhooks, in both English and Hindi.",
     ["Python", "OpenAI", "Twilio"], "pink", "chat"),
    ("movies", "Movie Ratings Analysis", "Movie-Ratings-Dataset-Analysis-", "DATA SCIENCE", "2023",
     "Imputes missing ratings for 400 movies across 1,097 research participants using linear regression models.",
     ["Jupyter", "Python", "Linear Regression"], "sky", "chart"),
    ("steel", "Steel Price Regression", "Predicting-Steel-Item-Prices-A-Regression-Analysis-using-Daily-Offers-Dataset", "DATA SCIENCE", "2023",
     "Regression analysis on a daily-offers dataset to predict steel item prices from historical offer data.",
     ["Jupyter", "Python", "Regression"], "lime", "trend"),
]


def card(t: str, key: str, title: str, repo_name: str, tag: str, year: str, desc: str,
         fallback_stack: list[str], accent_key: str, icon: str, repo_info: dict | None = None,
         now_utc: datetime | None = None) -> None:
    c = THEMES[t]
    accent = c[accent_key]
    repo_info = repo_info or {}
    now_utc = now_utc or datetime.now(timezone.utc)

    live_desc = (repo_info.get("description") or "").strip()
    effective_desc = live_desc if len(live_desc) >= 24 else desc
    lines = wrap(effective_desc, 62)[:3]
    desc_svg = "".join(
        f'<text x="32" y="{114 + i * 24}" font-family="{SANS}" font-size="16.5" fill="{c["muted"]}">{escape(l)}</text>'
        for i, l in enumerate(lines)
    )

    commits = repo_info.get("commits")
    stars = repo_info.get("stars", 0)
    pushed_at = repo_info.get("pushed_at")
    pushed_lbl = fmt_iso_short(pushed_at) if pushed_at else year
    is_recent = False
    if pushed_at:
        dt_p = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
        is_recent = (now_utc - dt_p).total_seconds() <= 7 * 86400

    meta_parts = [year]
    if commits is not None:
        meta_parts.append(f"{commits} commits")
    if stars:
        meta_parts.append(f"★ {stars}")
    meta_parts.append(f"updated {pushed_lbl}")
    meta_str = " · ".join(meta_parts)

    live_langs = [l["name"] for l in (repo_info.get("langs") or []) if l.get("name")]
    stack = live_langs[:2] + [s for s in fallback_stack if s not in live_langs[:2]]
    stack = stack[:3]

    chips, cx = [], 32
    for s in stack:
        w = len(s) * 7.8 + 22
        if cx + w > 470:
            break
        chips.append(
            f'<rect x="{cx}" y="190" width="{w:.0f}" height="26" rx="7" fill="{c["panel2"]}" stroke="{c["border"]}"/>'
            f'<text x="{cx + w / 2:.0f}" y="207" text-anchor="middle" font-family="{MONO}" font-size="12.5" fill="{c["text"]}">{escape(s)}</text>'
        )
        cx += w + 8

    status_pill = ""
    if is_recent:
        status_pill = (
            f'<rect x="488" y="190" width="80" height="26" rx="13" fill="{c["teal"]}" fill-opacity=".14" stroke="{c["teal"]}" stroke-opacity=".45"/>'
            f'<circle cx="503" cy="203" r="4" fill="{c["teal"]}"/>'
            f'<text x="537" y="207" text-anchor="middle" font-family="{MONO}" font-size="11.5" font-weight="700" fill="{c["teal"]}">ACTIVE</text>'
        )

    tag_w = len(tag) * 7.2 + 22
    svg = f"""
<svg width="600" height="244" viewBox="0 0 600 244" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc_attr(title)}: {esc_attr(effective_desc)} ({esc_attr(meta_str)})">
  <style>
    .sweep {{ stroke-dasharray: 260 1400; animation: sweep 6s linear infinite; }}
    .glow {{ animation: glow 4s ease-in-out infinite; }}
    .rise {{ animation: rise .8s cubic-bezier(.2,.7,.2,1) both; }}
    .nudge {{ animation: nudge 2.2s ease-in-out infinite; }}
    @keyframes sweep {{ to {{ stroke-dashoffset: -1660; }} }}
    @keyframes glow {{ 0%,100% {{ opacity: .10; }} 50% {{ opacity: .24; }} }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes nudge {{ 0%,100% {{ transform: translate(0,0); }} 50% {{ transform: translate(3px,-3px); }} }}
  </style>
  <defs>
    <radialGradient id="g" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(560 10) scale(320 220)">
      <stop offset="0" stop-color="{accent}"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="8" y="8" width="584" height="228" rx="16" fill="{c['panel']}"/>
  <rect class="glow" x="8" y="8" width="584" height="228" rx="16" fill="url(#g)"/>
  <rect x="8.5" y="8.5" width="583" height="227" rx="15.5" stroke="{c['border']}"/>
  <rect class="sweep" x="8.5" y="8.5" width="583" height="227" rx="15.5" stroke="{accent}" stroke-width="2" stroke-linecap="round"/>

  <g class="rise">
    <rect x="32" y="30" width="44" height="44" rx="11" fill="{accent}" fill-opacity=".14" stroke="{accent}" stroke-opacity=".45"/>
    <g transform="translate(38 36)" stroke="{accent}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none">{ICONS[icon]}</g>
    <text x="92" y="50" font-family="{SANS}" font-size="24" font-weight="700" fill="{c['text']}">{escape(title)}</text>
    <rect x="92" y="58" width="{tag_w:.0f}" height="20" rx="10" fill="{accent}" fill-opacity=".14"/>
    <text x="{92 + tag_w / 2:.0f}" y="72" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="600" fill="{accent}">{escape(tag)}</text>
    <text x="{92 + tag_w + 10:.0f}" y="72" font-family="{MONO}" font-size="11" fill="{c['faint']}">{escape(trunc(meta_str, 40))}</text>
    <g class="nudge"><path d="M548 40l14-14M552 26h10v10" stroke="{c['muted']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>
  </g>
  <g class="rise" style="animation-delay:.15s">{desc_svg}</g>
  <g class="rise" style="animation-delay:.3s">{''.join(chips)}{status_pill}</g>
</svg>"""
    save(f"card-{key}", t, svg)


# --------------------------------------------------------------------------- journey timeline
def timeline(t: str, m: dict | None = None) -> str:
    c = THEMES[t]
    m = m or DEFAULT_METRICS
    repos = m.get("repos_by_name") or {}
    _, ist_short, ist_time = fmt_ist(m["updated_utc"])

    data_commits = sum(
        (repos.get(n) or {}).get("commits", 0)
        for n in (
            "Movie-Ratings-Dataset-Analysis-",
            "Predicting-Steel-Item-Prices-A-Regression-Analysis-using-Daily-Offers-Dataset",
            "Superstore-Food-Data-Analysis",
        )
    ) or 11
    conv_commits = sum(
        (repos.get(n) or {}).get("commits", 0)
        for n in ("Voice-Assistant", "Whatsapp-Chatbot-Openai-Twilio")
    ) or 18
    manifest_commits = (repos.get("manifest") or {}).get("commits", 12)
    nexus_commits = (repos.get("nexusflow") or {}).get("commits", 34)
    latest = m.get("latest_project") or {}
    latest_name = latest.get("name", "nexusflow")

    stops = [
        (str(m["since_year"]), "Joined GitHub", f"{m['total_repos']} total repos built", c["faint"]),
        ("2023", "Data science", f"3 repos · {data_commits} commits", c["sky"]),
        ("2023", "Conversational AI", f"2 repos · {conv_commits} commits", c["amber"]),
        ("2026", "Local-first tools", f"manifest · {manifest_commits} commits", c["teal"]),
        ("2026", "Agent orchestration", f"nexusflow · {nexus_commits} commits", c["indigo"]),
        ("LIVE", trunc(latest_name, 16), f"{m['total_contributions']:,} contribs · {ist_time}", c["pink"]),
    ]
    xs = [100 + i * 200 for i in range(len(stops))]
    nodes = []
    for i, ((yr, title, sub, col), x) in enumerate(zip(stops, xs)):
        d = 0.25 + i * 0.28
        dash = ' stroke-dasharray="4 4"' if yr == "LIVE" else ""
        nodes.append(f"""
  <g class="rise" style="animation-delay:{d:.2f}s">
    <circle class="ring" style="animation-delay:{d:.2f}s; transform-origin:{x}px 124px" cx="{x}" cy="124" r="14" stroke="{col}" stroke-width="2"/>
    <circle cx="{x}" cy="124" r="9" fill="{c['panel']}" stroke="{col}" stroke-width="3"{dash}/>
    <text x="{x}" y="86" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{col}">{escape(yr)}</text>
    <text x="{x}" y="170" text-anchor="middle" font-family="{SANS}" font-size="15" font-weight="700" fill="{c['text']}">{escape(title)}</text>
    <text x="{x}" y="192" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c['muted']}">{escape(sub)}</text>
  </g>""")
    return f"""
<svg width="1200" height="236" viewBox="0 0 1200 236" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Live journey timeline updated {esc_attr(ist_short)}">
  <style>
    .draw {{ stroke-dasharray: 1000; animation: draw 2.2s cubic-bezier(.4,0,.2,1) both; }}
    .rise {{ animation: rise .7s cubic-bezier(.2,.7,.2,1) both; }}
    .ring {{ animation: ring 3s ease-out infinite; }}
    .flow {{ animation: flow 1.2s linear infinite; }}
    @keyframes draw {{ from {{ stroke-dashoffset: 1000; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes ring {{ 0% {{ transform: scale(.7); opacity: .9; }} 70%,100% {{ transform: scale(1.7); opacity: 0; }} }}
    @keyframes flow {{ to {{ stroke-dashoffset: -16; }} }}
  </style>
  <defs>
    <linearGradient id="line" x1="100" y1="0" x2="1100" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{c['faint']}"/><stop offset=".35" stop-color="{c['amber']}"/>
      <stop offset=".7" stop-color="{c['teal']}"/><stop offset="1" stop-color="{c['indigo']}"/>
    </linearGradient>
  </defs>
  <rect x=".75" y=".75" width="1198.5" height="234.5" rx="16" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1.5"/>
  <text x="1164" y="30" text-anchor="end" font-family="{MONO}" font-size="11.5" fill="{c['faint']}">LIVE TIMELINE · UPDATED {escape(ist_short)}</text>
  <path class="draw" d="M100 124H900" stroke="url(#line)" stroke-width="3" stroke-linecap="round"/>
  <path class="flow" d="M900 124H1100" stroke="{c['pink']}" stroke-width="3" stroke-dasharray="8 8" stroke-linecap="round"/>
  {''.join(nodes)}
</svg>"""


# --------------------------------------------------------------------------- footer
def footer(t: str, m: dict | None = None) -> str:
    c = THEMES[t]
    m = m or DEFAULT_METRICS
    ist_full, _, _ = fmt_ist(m["updated_utc"])
    latest = (m.get("latest_project") or {}).get("name", "nexusflow")
    sub = f"last synced {ist_full} · {m['total_contributions']:,} contributions · {m['total_repos']} repos · latest: {latest}"
    return f"""
<svg width="1200" height="140" viewBox="0 0 1200 140" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Thanks for stopping by — {esc_attr(sub)}">
  <style>
    .w1 {{ animation: wave 9s ease-in-out infinite alternate; }}
    .w2 {{ animation: wave 13s ease-in-out infinite alternate-reverse; }}
    .rise {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) both; }}
    @keyframes wave {{ to {{ transform: translateX(-200px); }} }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
  </style>
  <defs><clipPath id="f"><rect width="1200" height="140" rx="16"/></clipPath></defs>
  <g clip-path="url(#f)">
    <rect width="1200" height="140" fill="{c['panel']}"/>
    <path class="w1" d="M0 100 C150 70 250 130 400 100 S650 70 800 100 S1050 130 1200 100 S1450 70 1600 100 V140 H0Z" fill="{c['indigo']}" fill-opacity=".18"/>
    <path class="w2" d="M0 112 C150 132 250 92 400 112 S650 132 800 112 S1050 92 1200 112 S1450 132 1600 112 V140 H0Z" fill="{c['teal']}" fill-opacity=".16"/>
  </g>
  <rect x=".75" y=".75" width="1198.5" height="138.5" rx="15.25" stroke="{c['border']}" stroke-width="1.5"/>
  <text class="rise" x="600" y="56" text-anchor="middle" font-family="{SANS}" font-size="24" font-weight="700" fill="{c['text']}">Thanks for stopping by.</text>
  <text class="rise" style="animation-delay:.25s" x="600" y="84" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{c['muted']}">{escape(sub)}</text>
</svg>"""


def generate_all(metrics: dict | None = None) -> None:
    m = metrics or DEFAULT_METRICS
    repos_by_name = m.get("repos_by_name") or {}
    now_utc = m.get("updated_utc") or datetime.now(timezone.utc)
    for theme in THEMES:
        save("header", theme, header(theme, "Kanak Poddar", m))
        save("stats", theme, stats(theme, m))
        save("activity", theme, activity(theme, m))
        save("timeline", theme, timeline(theme, m))
        save("footer", theme, footer(theme, m))
        for key, title, repo_name, tag, year, desc, stack, accent_key, icon in CARDS:
            card(theme, key, title, repo_name, tag, year, desc, stack, accent_key, icon,
                 repo_info=repos_by_name.get(repo_name), now_utc=now_utc)


if __name__ == "__main__":
    generate_all()
    print("assets written to", OUT)
