"""Generate the animated SVG assets used by the profile README (dark + light variants).

Run:  python scripts/build_assets.py
"""
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"
SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'Cascadia Code', Consolas, Menlo, monospace"

THEMES = {
    "dark": dict(bg1="#0D1117", bg2="#111827", panel="#161B22", panel2="#1C2330", border="#30363D",
                 text="#F0F6FC", muted="#9DA7B3", faint="#6E7681", grid="#1F2937",
                 indigo="#818CF8", amber="#FBBF24", teal="#2DD4BF", pink="#F472B6",
                 sky="#38BDF8", lime="#A3E635", orb=0.30),
    "light": dict(bg1="#FFFFFF", bg2="#F6F8FA", panel="#FFFFFF", panel2="#F6F8FA", border="#D0D7DE",
                  text="#1F2328", muted="#57606A", faint="#8C959F", grid="#E5E7EB",
                  indigo="#6366F1", amber="#D97706", teal="#0D9488", pink="#DB2777",
                  sky="#0284C7", lime="#65A30D", orb=0.18),
}


def save(name, theme, svg):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}-{theme}.svg").write_text(svg.strip() + "\n", encoding="utf-8")


def keyframes_track(start, total=1.0, type_len=0.09, hold=0.11, erase=0.04):
    """(keyTime, fraction-visible) pairs for one phrase in a looping typewriter."""
    pts = [(0.0, 0.0), (start, 0.0), (start + type_len, 1.0),
           (start + type_len + hold, 1.0), (start + type_len + hold + erase, 0.0), (total, 0.0)]
    clean = {}
    for t, v in pts:
        clean[round(t, 4)] = v
    return sorted(clean.items())


# --------------------------------------------------------------------------- header
def header(t, name):
    c = THEMES[t]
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
    # cursor follows the active phrase
    cur_pts = {}
    for i, p in enumerate(phrases):
        w = len(p) * char_w + 4
        for k, v in keyframes_track(i / n):
            if v > 0 or k not in cur_pts:
                cur_pts[k] = max(cur_pts.get(k, 0), v * w)
    cur = sorted(cur_pts.items())
    cur_kt = ";".join(f"{k:g}" for k, _ in cur)
    cur_x = ";".join(f"{x0 + v + 2:.1f}" for _, v in cur)

    chips = ["AI Agents", "MCP", "Automation", "Data Science", "Python · JS · TS"]
    chip_svg, cx = [], 56
    for i, ch in enumerate(chips):
        w = len(ch) * 7.9 + 30
        chip_svg.append(f"""
    <g class="rise" style="animation-delay:{0.9 + i * 0.12:.2f}s">
      <rect x="{cx}" y="226" width="{w:.0f}" height="30" rx="15" fill="{c['panel2']}" stroke="{c['border']}"/>
      <text x="{cx + w / 2:.0f}" y="246" text-anchor="middle" font-family="{MONO}" font-size="12.5" fill="{c['muted']}">{escape(ch)}</text>
    </g>""")
        cx += w + 10

    term_lines = [
        ("$", "whoami", c["teal"], c["text"]),
        ("", "kanak poddar · builder", None, c["muted"]),
        ("$", "ls ./interests", c["teal"], c["text"]),
        ("", "agents  mcp  automation  data", None, c["indigo"]),
        ("$", "cat status.txt", c["teal"], c["text"]),
        ("", "shipping local-first tools", None, c["amber"]),
    ]
    term = []
    for i, (pr, txt, pc, tc) in enumerate(term_lines):
        y = 116 + i * 25
        prompt = f'<tspan fill="{pc}">{pr} </tspan>' if pr else ""
        term.append(f'<text class="line" style="animation-delay:{0.6 + i * 0.45:.2f}s" x="796" y="{y}" '
                    f'font-family="{MONO}" font-size="14" fill="{tc}">{prompt}{escape(txt)}</text>')
    return f"""
<svg width="1200" height="300" viewBox="0 0 1200 300" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(name)} — building local-first AI agents, MCP tools, automation and data projects">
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
    <text x="88" y="69" font-family="{MONO}" font-size="14" fill="{c['muted']}">hello, world — I'm</text>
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
    <text x="960" y="67" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c['faint']}">~/kanak — zsh</text>
    {''.join(term)}
    <text class="line" style="animation-delay:3.3s" x="796" y="266" font-family="{MONO}" font-size="14" fill="{c['teal']}">$ <tspan class="blink" fill="{c['text']}">▍</tspan></text>
  </g>
</svg>"""


# --------------------------------------------------------------------------- stats strip
DEFAULT_METRICS = {
    "total_contributions": 234,
    "public_commits": 16,
    "private_contributions": 215,
    "new_repos": 3,
    "public_projects": 7,
    "private_repos": 11,
    "since_year": "2020",
}


def stats(t, m=None):
    c = THEMES[t]
    m = m or DEFAULT_METRICS
    contrib_sub = f"{m['public_commits']} public · {m['private_contributions']} private · {m['new_repos']} new repos"
    priv_sub = f"plus {m['private_repos']} private repositories"
    cols = [
        ("Contributions · last 12 months", str(m["total_contributions"]), contrib_sub, c["indigo"]),
        ("Public projects", str(m["public_projects"]), priv_sub, c["teal"]),
        ("Building on GitHub since", str(m["since_year"]), "from notebooks to agent tooling", c["amber"]),
        ("Problem spaces", "4", "agents · knowledge · voice · data", c["pink"]),
    ]
    parts = []
    for i, (label, big, sub, accent) in enumerate(cols):
        x = 40 + i * 290
        parts.append(f"""
  <g class="rise" style="animation-delay:{0.15 + i * 0.15:.2f}s">
    <text x="{x}" y="46" font-family="{SANS}" font-size="13" font-weight="500" fill="{c['muted']}">{escape(label)}</text>
    <text x="{x}" y="92" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="-1" fill="{c['text']}">{big}</text>
    <rect x="{x}" y="106" width="210" height="4" rx="2" fill="{c['grid']}"/>
    <rect class="bar" style="animation-delay:{0.4 + i * 0.15:.2f}s; transform-origin:{x}px 108px" x="{x}" y="106" width="210" height="4" rx="2" fill="{accent}"/>
    <text x="{x}" y="132" font-family="{SANS}" font-size="13" fill="{c['faint']}">{escape(sub)}</text>
  </g>""")
        if i:
            parts.append(f'<line x1="{x - 24}" y1="30" x2="{x - 24}" y2="134" stroke="{c["border"]}" stroke-opacity=".6"/>')
    return f"""
<svg width="1200" height="160" viewBox="0 0 1200 160" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{m['total_contributions']} contributions in the last 12 months, {m['public_projects']} public projects, on GitHub since {m['since_year']}, 4 problem spaces">
  <style>
    .rise {{ animation: rise .8s cubic-bezier(.2,.7,.2,1) both; }}
    .bar {{ animation: grow 1.4s cubic-bezier(.2,.7,.2,1) both; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
  </style>
  <rect x=".75" y=".75" width="1198.5" height="158.5" rx="16" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1.5"/>
  {''.join(parts)}
</svg>"""


# --------------------------------------------------------------------------- project cards
ICONS = {
    # simple line glyphs drawn in a 32x32 box
    "flow": '<circle cx="6" cy="8" r="4"/><circle cx="26" cy="8" r="4"/><circle cx="16" cy="26" r="4"/><path d="M10 8h12M8 11l6 11M24 11l-6 11"/>',
    "brain": '<path d="M16 4v24M16 7a5 5 0 0 0-9 3 5 5 0 0 0-2 8 5 5 0 0 0 4 7 4 4 0 0 0 7 1M16 7a5 5 0 0 1 9 3 5 5 0 0 1 2 8 5 5 0 0 1-4 7 4 4 0 0 1-7 1"/>',
    "mic": '<rect x="11" y="3" width="10" height="16" rx="5"/><path d="M6 15a10 10 0 0 0 20 0M16 25v4M11 29h10"/>',
    "chat": '<path d="M5 6h22v15H14l-6 5v-5H5z"/><path d="M10 12h12M10 16h8"/>',
    "chart": '<path d="M4 28h24M8 24v-8M14 24V10M20 24v-6M26 24V6"/>',
    "trend": '<path d="M4 28h24"/><path d="M5 22l7-7 5 4 10-11"/><path d="M21 8h6v6"/>',
}


def card(t, key, title, tag, year, desc, stack, accent_key, icon):
    c = THEMES[t]
    accent = c[accent_key]
    lines = wrap(desc, 64)[:3]
    desc_svg = "".join(
        f'<text x="32" y="{114 + i * 24}" font-family="{SANS}" font-size="17" fill="{c["muted"]}">{escape(l)}</text>'
        for i, l in enumerate(lines))
    chips, cx = [], 32
    for s in stack:
        w = len(s) * 7.9 + 24
        chips.append(f'<rect x="{cx}" y="190" width="{w:.0f}" height="26" rx="7" fill="{c["panel2"]}" stroke="{c["border"]}"/>'
                     f'<text x="{cx + w / 2:.0f}" y="207" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{c["text"]}">{escape(s)}</text>')
        cx += w + 8
    tag_w = len(tag) * 7.2 + 24
    svg = f"""
<svg width="600" height="244" viewBox="0 0 600 244" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(title)}: {escape(desc)}">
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
    <text x="{92 + tag_w + 12:.0f}" y="72" font-family="{MONO}" font-size="11" fill="{c['faint']}">{year}</text>
    <g class="nudge"><path d="M548 40l14-14M552 26h10v10" stroke="{c['muted']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>
  </g>
  <g class="rise" style="animation-delay:.15s">{desc_svg}</g>
  <g class="rise" style="animation-delay:.3s">{''.join(chips)}</g>
</svg>"""
    save(f"card-{key}", t, svg)


CARDS = [
    ("nexusflow", "NexusFlow", "AI AGENTS", "2026",
     "Drag-and-drop studio for composing agent pipelines: triggers, Gemini CLI workers, GitHub-synced skills and ready-made templates.",
     ["JavaScript", "Node.js", "Gemini CLI"], "indigo", "flow"),
    ("manifest", "Manifest", "PKM · MCP", "2026",
     "Self-hosted second brain with notes, wikilinks, habits, focus timer, a built-in MCP server and a live kiosk display.",
     ["FastAPI", "SQLite FTS5", "MCP"], "teal", "brain"),
    ("voice", "Voice Assistant", "VOICE AI", "2023",
     "Windows desktop assistant that listens for spoken commands, searches Wikipedia, opens sites, plays music and tells the time.",
     ["Python", "pyttsx3", "SpeechRecognition"], "amber", "mic"),
    ("whatsapp", "WhatsApp AI Bot", "CHATBOT", "2023",
     "WhatsApp chatbot that replies with OpenAI-generated text or images over Twilio webhooks, in both English and Hindi.",
     ["Python", "OpenAI", "Twilio"], "pink", "chat"),
    ("movies", "Movie Ratings Analysis", "DATA SCIENCE", "2023",
     "Imputes missing ratings for 400 movies across 1,097 research participants using linear regression models.",
     ["Jupyter", "Python", "Linear Regression"], "sky", "chart"),
    ("steel", "Steel Price Regression", "DATA SCIENCE", "2023",
     "Regression analysis on a daily-offers dataset to predict steel item prices from historical offer data.",
     ["Jupyter", "Python", "Regression"], "lime", "trend"),
]


# --------------------------------------------------------------------------- journey timeline
def timeline(t):
    c = THEMES[t]
    stops = [
        ("2020", "Joined GitHub", "first repos & experiments", c["faint"]),
        ("2023", "Data science", "regression, forecasting, Tableau", c["sky"]),
        ("2023", "Conversational AI", "voice assistant · WhatsApp bot", c["amber"]),
        ("2026", "Local-first tools", "second brain + MCP server", c["teal"]),
        ("2026", "Agent orchestration", "visual pipelines & automation", c["indigo"]),
        ("NEXT", "What's next", "more agents, more automation", c["pink"]),
    ]
    xs = [100 + i * 200 for i in range(len(stops))]
    nodes = []
    for i, ((yr, title, sub, col), x) in enumerate(zip(stops, xs)):
        d = 0.3 + i * 0.35
        dash = ' stroke-dasharray="4 4"' if yr == "NEXT" else ""
        nodes.append(f"""
  <g class="rise" style="animation-delay:{d:.2f}s">
    <circle class="ring" style="animation-delay:{d:.2f}s; transform-origin:{x}px 120px" cx="{x}" cy="120" r="14" stroke="{col}" stroke-width="2"/>
    <circle cx="{x}" cy="120" r="9" fill="{c['panel']}" stroke="{col}" stroke-width="3"{dash}/>
    <text x="{x}" y="82" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{col}">{yr}</text>
    <text x="{x}" y="166" text-anchor="middle" font-family="{SANS}" font-size="15" font-weight="700" fill="{c['text']}">{escape(title)}</text>
    <text x="{x}" y="188" text-anchor="middle" font-family="{SANS}" font-size="12.5" fill="{c['muted']}">{escape(sub)}</text>
  </g>""")
    return f"""
<svg width="1200" height="230" viewBox="0 0 1200 230" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Journey: 2020 joined GitHub, 2023 data science and conversational AI, 2026 local-first tools and agent orchestration">
  <style>
    .draw {{ stroke-dasharray: 1000; animation: draw 2.4s cubic-bezier(.4,0,.2,1) both; }}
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
  <rect x=".75" y=".75" width="1198.5" height="228.5" rx="16" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1.5"/>
  <path class="draw" d="M100 120H900" stroke="url(#line)" stroke-width="3" stroke-linecap="round"/>
  <path class="flow" d="M900 120H1100" stroke="{c['pink']}" stroke-width="3" stroke-dasharray="8 8" stroke-linecap="round"/>
  {''.join(nodes)}
</svg>"""


# --------------------------------------------------------------------------- footer
def footer(t):
    c = THEMES[t]
    return f"""
<svg width="1200" height="140" viewBox="0 0 1200 140" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Thanks for stopping by">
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
  <text class="rise" x="600" y="58" text-anchor="middle" font-family="{SANS}" font-size="24" font-weight="700" fill="{c['text']}">Thanks for stopping by.</text>
  <text class="rise" style="animation-delay:.25s" x="600" y="86" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{c['muted']}">local-first · open by default · always shipping</text>
</svg>"""


if __name__ == "__main__":
    for theme in THEMES:
        save("header", theme, header(theme, "Kanak Poddar"))
        save("stats", theme, stats(theme))
        save("timeline", theme, timeline(theme))
        save("footer", theme, footer(theme))
        for spec in CARDS:
            card(theme, *spec)
    print("assets written to", OUT)
