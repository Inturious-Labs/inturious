#!/usr/bin/env python3
"""Build the Hermes Skins gallery at /hermes-skins/ from the YAML skins it ships.

Reads hermes-skins/skins/*.yaml (the catalog snapshot committed alongside the page),
renders one terminal-preview card per skin into hermes-skins/index.html, and prints
the counts. Static output: the public page can preview and copy commands, but it
cannot apply a skin to anyone's machine (that only exists in the local loopback
gallery at 127.0.0.1:9120).

Run from site/: python3 scripts/build_hermes_skins.py
"""

import html
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
SKINS_DIR = os.path.join(PROJECT_ROOT, "hermes-skins", "skins")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "hermes-skins", "index.html")

KEYS = [
    "background", "ui_text", "ui_primary", "ui_accent", "ui_tool",
    "banner_dim", "ui_ok", "ui_warn", "ui_error", "ui_border",
    "status_bar_bg", "status_bar_text", "prompt",
]

HEX_RE = re.compile(r'^\s+(\w+):\s*"?#([0-9a-fA-F]{6})"?')
NAME_RE = re.compile(r'^name:\s*"?([\w.-]+)"?')
DESC_RE = re.compile(r'^description:\s*"?([^"\n]+)"?')


def parse(path):
    name, description, colors, in_colors = None, "", {}, False
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = NAME_RE.match(line)
            if m:
                name = m.group(1)
            m = DESC_RE.match(line)
            if m and not description:
                description = m.group(1).replace("\\u00b7", "·")
            if re.match(r"^colors:", line):
                in_colors = True
                continue
            if in_colors:
                if line and not line[0].isspace():
                    in_colors = False
                    continue
                m = HEX_RE.match(line)
                if m:
                    colors[m.group(1)] = "#" + m.group(2)
    return name, description, colors


def relative_luminance(hex_color):
    """WCAG relative luminance of an sRGB hex background; >= 0.5 reads as light."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def linearize(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * linearize(r) + 0.7152 * linearize(g) + 0.0722 * linearize(b)


def esc(value):
    return html.escape(str(value), quote=True)


def card(name, colors):
    short = name[len("catalog-"):] if name.startswith("catalog-") else name
    bg = colors["background"]
    tx = colors["ui_text"]
    accent = colors.get("ui_accent", colors.get("banner_accent", tx))
    tool = colors.get("ui_tool", accent)
    dim = colors.get("banner_dim", tx)
    thinking = colors.get("ui_thinking", dim)
    ok, warn, err = (colors.get(k, tx) for k in ("ui_ok", "ui_warn", "ui_error"))
    border = colors.get("ui_border", colors.get("banner_border", dim))
    sbg = colors.get("status_bar_bg", bg)
    sbt = colors.get("status_bar_text", dim)
    prompt = colors.get("prompt", tx)
    polarity = "light" if relative_luminance(bg) >= 0.5 else "dark"
    swatches = "".join(
        f'<span class="hs-sw" style="background:{esc(colors[k])}"></span>'
        for k in KEYS if colors.get(k)
    )
    return f'''<article class="hs-card" data-name="{esc(short.lower())}" data-bg="{esc(bg.lower())}" data-pol="{polarity}" aria-label="Preview skin {esc(short)}">
<div class="hs-term" style="background:{esc(bg)};border-color:{esc(border)}">
 <div class="hs-hd" style="color:{esc(accent)}">⚕ Hermes <span class="hs-cmd" style="color:{esc(dim)}">/skin {esc(short)}</span></div>
 <div style="color:{esc(tool)}">● read_file docs/plan.md · 0.4s</div>
 <div style="color:{esc(thinking)}">thinking: mapping palette keys…</div>
 <div style="color:{esc(tx)}">The wall rises stone by stone.</div>
 <div style="color:{esc(ok)}">✓ build passed</div>
 <div style="color:{esc(warn)}">⚠ contrast low on ui_warn</div>
 <div style="color:{esc(err)}">✗ 23:59 deadline overdue</div>
 <div class="hs-pl" style="color:{esc(prompt)}">▸ dig the next course</div>
 <div class="hs-sb" style="background:{esc(sbg)};color:{esc(sbt)}">hermes · catalog skin · 606</div>
</div>
<div class="hs-meta">
 <span class="hs-nm">{esc(short)}</span>
 <span class="hs-sws">{swatches}</span>
 <button class="hs-copy" data-cmd="hermes skin use {esc(name)}" aria-label="Copy install command for {esc(short)}">copy cmd</button>
 <a class="hs-dl" href="skins/{esc(name)}.yaml" download data-name="{esc(short)}" aria-label="Download {esc(name)} YAML">YAML</a>
</div>
</article>'''


def build():
    if not os.path.isdir(SKINS_DIR):
        print(f"missing skins directory: {SKINS_DIR}", file=sys.stderr)
        return 1
    cards, light, dark, skipped = [], 0, 0, 0
    for fn in sorted(os.listdir(SKINS_DIR)):
        if not fn.endswith(".yaml"):
            continue
        name, _description, colors = parse(os.path.join(SKINS_DIR, fn))
        if not name or "background" not in colors or "ui_text" not in colors:
            skipped += 1
            continue
        c = card(name, colors)
        cards.append(c)
        if 'data-pol="light"' in c:
            light += 1
        else:
            dark += 1
    page = PAGE.replace("__TOTAL__", str(len(cards)))
    page = page.replace("__LIGHT__", str(light))
    page = page.replace("__DARK__", str(dark))
    page = page.replace("__GRID__", "\n".join(cards))
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {OUTPUT_FILE}: {len(cards)} skins ({light} light, {dark} dark), skipped {skipped}")
    return 0


PAGE = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Hermes Skins Gallery — __TOTAL__ Terminal Color Schemes for Hermes Agent</title>
  <meta name="description" content="Hermes Skins Gallery — browse __TOTAL__ terminal color schemes in the Hermes Agent skin catalog. Preview each skin as a Hermes terminal, download its YAML, and install it into ~/.hermes/skins/.">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="keywords" content="Hermes Agent, Hermes skins, skin catalog, terminal color schemes, YAML skins, iTerm2-Color-Schemes">
  <link rel="canonical" href="https://inturious.com/hermes-skins/">

  <!-- Open Graph / Facebook -->
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_US">
  <meta property="og:site_name" content="Inturious Labs">
  <meta property="og:url" content="https://inturious.com/hermes-skins/">
  <meta property="og:title" content="Hermes Skins Gallery — __TOTAL__ Terminal Color Schemes for Hermes Agent">
  <meta property="og:description" content="Browse __TOTAL__ terminal color schemes in the Hermes Agent skin catalog. Preview each skin as a Hermes terminal and download its YAML.">
  <meta property="og:image" content="https://inturious.com/hermes-skins/og.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@InturiousLabs">
  <meta name="twitter:url" content="https://inturious.com/hermes-skins/">
  <meta name="twitter:title" content="Hermes Skins Gallery — __TOTAL__ Terminal Color Schemes for Hermes Agent">
  <meta name="twitter:description" content="Browse __TOTAL__ terminal color schemes in the Hermes Agent skin catalog. Preview each skin as a Hermes terminal and download its YAML.">
  <meta name="twitter:image" content="https://inturious.com/hermes-skins/og.jpg">

  <!-- Favicon -->
  <link rel="icon" type="image/x-icon" href="../img/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="../img/favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="../img/favicon-16x16.png">
  <link rel="icon" type="image/svg+xml" href="../img/favicon.svg">
  <link rel="apple-touch-icon" sizes="180x180" href="../img/apple-touch-icon.png">
  <link rel="icon" type="image/png" sizes="192x192" href="../img/android-chrome-192x192.png">
  <link rel="icon" type="image/png" sizes="512x512" href="../img/android-chrome-512x512.png">

  <!-- DNS Prefetch & Preconnect for analytics -->
  <link rel="dns-prefetch" href="https://www.googletagmanager.com">
  <link rel="preconnect" href="https://www.googletagmanager.com" crossorigin>
  <link rel="dns-prefetch" href="https://www.google-analytics.com">
  <link rel="preconnect" href="https://www.google-analytics.com" crossorigin>

  <link rel="stylesheet" href="../css/pico.min.css">
  <link rel="stylesheet" href="../css/style.css?v=20261130">

  <script src="../scripts/analytics.js" defer></script>

  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    "name": "Hermes Skins Gallery",
    "description": "A gallery of __TOTAL__ terminal color schemes in the Hermes Agent skin catalog. Each skin is previewed as a Hermes terminal and offered as a downloadable YAML file.",
    "url": "https://inturious.com/hermes-skins/",
    "isPartOf": { "@type": "WebSite", "name": "Inturious Labs", "url": "https://inturious.com/" },
    "publisher": { "@type": "Organization", "name": "Inturious Labs", "url": "https://inturious.com/" },
    "about": { "@type": "SoftwareApplication", "name": "Hermes Agent", "url": "https://hermes-agent.nousresearch.com/" },
    "mainEntity": { "@type": "ItemList", "name": "Hermes Agent skin catalog", "numberOfItems": __TOTAL__, "itemListOrder": "https://schema.org/ItemListOrderAscending" },
    "keywords": ["Hermes Agent", "Hermes skins", "skin catalog", "terminal color schemes", "YAML skins"]
  }
  </script>

  <style>
    /* Page-scoped styles: the gallery is a dark terminal grid on the site's dark theme. */
    .hs-hero { text-align: center; padding: 0.6rem 0 0.2rem; }
    .hs-hero h1 { color: #ffffff; font-weight: 700; margin-bottom: 0.3rem; }
    .hs-hero .hs-lede {
      max-width: 800px; margin: 0.2rem auto 0; color: #e0e0e0; font-size: 1rem;
    }
    .hs-lede a { color: #22d3ee; }
    .hs-lede strong { font-weight: 600; }

    a.hs-back {
      display: inline-flex; align-items: center; gap: 0.45rem;
      padding: 0.35rem 0.8rem 0.35rem 0.45rem;
      margin-bottom: 1rem;
      border: 1px solid rgba(255, 255, 255, 0.16);
      border-radius: 999px;
      background: #262626;
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.35);
      color: #22d3ee; font-size: 0.8rem; font-weight: 600;
      text-decoration: none;
      transition: background-color 0.2s, border-color 0.2s, color 0.2s;
    }
    a.hs-back:hover {
      border-color: #22d3ee; background: #303030; color: #67e8f9;
    }
    .hs-back-icon {
      display: inline-flex; width: 1.35rem; height: 1.35rem;
      align-items: center; justify-content: center;
      border-radius: 50%; background: rgba(34, 211, 238, 0.14);
      border: 1px solid rgba(34, 211, 238, 0.35); font-size: 0.85rem;
    }

    .container > section.hs-gallery { max-width: none; text-align: left; margin-top: 0.8rem; }

    .hs-install { text-align: left; max-width: 800px; margin: 0.8rem auto 0; }
    .hs-install summary {
      cursor: pointer; color: #f472b6; font-weight: 600; font-size: 0.95rem;
    }
    .hs-install summary:hover { color: #22d3ee; }
    .hs-install ol { padding-left: 1.5rem; margin-top: 0.6rem; }
    .hs-install li {
      margin-bottom: 0.4rem; color: rgba(245, 245, 245, 0.75);
      font-size: 0.9rem; line-height: 1.6;
    }
    .hs-install code {
      background: rgba(255, 255, 255, 0.08); color: #67e8f9;
      padding: 0.1rem 0.35rem; border-radius: 4px;
      font-family: ui-monospace, Menlo, monospace; font-size: 0.85em;
    }
    .hs-install .hs-note {
      margin-top: 0.5rem; color: rgba(245, 245, 245, 0.5); font-size: 0.8rem;
    }
    .hs-install .hs-note a { color: #22d3ee; }

    .hs-bar {
      position: sticky; top: 0; z-index: 5;
      display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center;
      padding: 0.7rem 0; background: #2d2d2d;
    }
    .hs-q {
      flex: 1 1 260px; width: auto; font-size: 1rem; padding: 0.55rem 0.8rem;
      border-radius: 8px; border: 1px solid #555; background: #1f1f1f; color: #eee;
    }
    .hs-q::placeholder { color: rgba(245, 245, 245, 0.45); }
    .hs-q:focus { outline: 2px solid #22d3ee; border-color: transparent; }
    .hs-chips { display: flex; gap: 0.35rem; flex: 0 0 auto; }
    .hs-chip {
      flex: 0 0 auto; width: auto;
      font-size: 0.8rem; padding: 0.35rem 0.7rem; border-radius: 6px;
      border: 1px solid #555; background: #1f1f1f; color: #ddd; cursor: pointer;
    }
    .hs-chip:hover { border-color: #22d3ee; color: #fff; }
    .hs-chip.is-on { background: #22d3ee; border-color: #22d3ee; color: #111; font-weight: 600; }
    .hs-sort {
      flex: 0 0 auto; width: auto;
      font-size: 0.8rem; padding: 0.35rem 0.5rem; border-radius: 6px;
      border: 1px solid #555; background: #1f1f1f; color: #ddd;
    }
    .hs-count { flex: 0 0 auto; font-size: 0.8rem; color: rgba(245, 245, 245, 0.55); white-space: nowrap; }

    .hs-grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
      gap: 0.9rem; margin-top: 0.8rem;
    }
    .hs-card {
      border-radius: 10px; overflow: hidden; border: 1px solid #333;
      cursor: pointer; background: #1f1f1f;
    }
    .hs-card:hover { outline: 2px solid #22d3ee; }
    .hs-card:focus-visible { outline: 2px solid #22d3ee; }
    .hs-term {
      border: 1px solid; font-family: ui-monospace, Menlo, monospace;
      font-size: 11.5px; line-height: 1.55; padding: 0.5rem 0.6rem;
    }
    .hs-hd { font-weight: 600; margin-bottom: 3px; }
    .hs-cmd { font-weight: 400; font-size: 10px; }
    .hs-pl { margin-top: 3px; }
    .hs-sb { margin-top: 7px; border-radius: 4px; padding: 1px 6px; font-size: 10px; }
    .hs-meta {
      display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem 0.5rem;
      padding: 0.4rem 0.5rem; background: #262626;
    }
    .hs-nm {
      flex: 1 1 100%; font-size: 0.8rem; font-weight: 600;
      overflow-wrap: anywhere; color: #fff;
    }
    .hs-sws { display: flex; gap: 2px; flex-wrap: wrap; flex: 1 1 auto; }
    .hs-sw { width: 9px; height: 9px; border-radius: 2px; border: 1px solid rgba(0,0,0,0.4); display: inline-block; }
    .hs-copy, .hs-dl {
      font-size: 0.7rem; background: #333; color: #9fb3c8;
      border: 1px solid #555; border-radius: 5px; padding: 0.2rem 0.35rem;
      cursor: pointer; text-decoration: none; white-space: nowrap;
    }
    .hs-copy:hover, .hs-dl:hover { color: #fff; border-color: #22d3ee; }
    .hs-copy.is-copied { color: #4ade80; }

    .hs-toast {
      position: fixed; bottom: 1.1rem; left: 50%; transform: translateX(-50%);
      background: #333; border: 1px solid #22d3ee; color: #eaf6ef;
      padding: 0.5rem 1rem; border-radius: 8px; font-size: 0.8rem;
      opacity: 0; transition: opacity 0.25s; pointer-events: none; z-index: 9;
    }

    @media (max-width: 768px) {
      .hs-grid { grid-template-columns: 1fr; }
      .hs-sws { max-width: 90px; }
    }
  </style>
</head>
<body>
<main class="container">
  <a class="back-link hs-back" href="../"><span class="hs-back-icon" aria-hidden="true">←</span> Inturious Labs</a>

  <section class="hs-hero">
    <h1>Hermes Skins Gallery</h1>
    <p class="hs-lede">__TOTAL__ terminal color schemes for the <a href="https://hermes-agent.nousresearch.com/" target="_blank" rel="noopener noreferrer">Hermes Agent</a> <strong>skin catalog</strong>.</p>
  </section>

  <section class="hs-install">
    <details>
      <summary>How to install a skin</summary>
      <ol>
        <li><strong>Download the YAML.</strong> Click <em>YAML</em> on any card below. The file is named <code>catalog-&lt;name&gt;.yaml</code>.</li>
        <li><strong>Drop it into Hermes.</strong> Move it to <code>~/.hermes/skins/</code>, keeping the filename.</li>
        <li><strong>Activate it.</strong> Run <code>hermes skin use catalog-&lt;name&gt;</code> to set your default skin, or <code>/skin catalog-&lt;name&gt;</code> inside a session.</li>
      </ol>
      <p class="hs-note">Palettes adapted from the <a href="https://github.com/mbadolato/iTerm2-Color-Schemes" target="_blank" rel="noopener noreferrer">iTerm2-Color-Schemes</a> catalog. Catalog skins are user skins — Hermes reads them from <code>~/.hermes/skins/*.yaml</code>. Built-in skins (default, ares, mono, slate…) are separate.</p>
      <p class="hs-note">With profiles, run <code>hermes -p &lt;profile&gt; skin use catalog-&lt;name&gt;</code>.</p>
    </details>
  </section>

  <section class="hs-gallery">
    <div class="hs-bar">
      <input class="hs-q" id="hs-q" type="search" placeholder="filter by name or hex (gruvbox, light, #282828)…" aria-label="Filter skins by name or background hex">
      <div class="hs-chips" aria-label="Filter by background polarity">
        <button class="hs-chip is-on" type="button" data-pol="all">All __TOTAL__</button>
        <button class="hs-chip" type="button" data-pol="light">Light __LIGHT__</button>
        <button class="hs-chip" type="button" data-pol="dark">Dark __DARK__</button>
      </div>
      <select class="hs-sort" id="hs-sort" aria-label="Sort skins">
        <option value="az">A → Z</option>
        <option value="za">Z → A</option>
        <option value="light">Light first</option>
        <option value="dark">Dark first</option>
      </select>
      <span class="hs-count" id="hs-count">__TOTAL__ skins</span>
    </div>
    <div class="hs-grid" id="hs-grid">
__GRID__
    </div>
  </section>
</main>

<div class="hs-toast" id="hs-toast"></div>

<footer>
  <div class="container">
    <div class="social-links">
      <a href="https://x.com/InturiousLabs" target="_blank" rel="noopener noreferrer" aria-label="Follow us on X (Twitter)">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" xmlns="http://www.w3.org/2000/svg">
          <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
        </svg>
      </a>
      <a href="https://github.com/Inturious-Labs" target="_blank" rel="noopener noreferrer" aria-label="Visit us on GitHub">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
        </svg>
      </a>
    </div>
    <p>&copy; 2026 Inturious Labs. All rights reserved.</p>
    <p><small>A project by <a href="https://herbertyang.xyz/docs/about/herbert-yang/" target="_blank" rel="noopener noreferrer">Herbert Yang</a></small></p>
  </div>
</footer>

<script>
const grid = document.getElementById('hs-grid');
const cards = [...grid.querySelectorAll('.hs-card')];
const q = document.getElementById('hs-q');
const count = document.getElementById('hs-count');
const sort = document.getElementById('hs-sort');
const toast = document.getElementById('hs-toast');
let pol = 'all';

function say(message) {
  toast.textContent = message;
  toast.style.opacity = 1;
  clearTimeout(say.timer);
  say.timer = setTimeout(() => { toast.style.opacity = 0; }, 2500);
}

function applyFilters() {
  const v = q.value.trim().toLowerCase();
  let shown = 0;
  for (const card of cards) {
    const matchesPol = pol === 'all' || card.dataset.pol === pol;
    const matchesQ = !v || card.dataset.name.includes(v) || card.dataset.bg.includes(v);
    card.hidden = !(matchesPol && matchesQ);
    if (!card.hidden) shown += 1;
  }
  count.textContent = shown + ' of ' + cards.length + ' skins';
}

function sortCards() {
  const mode = sort.value;
  cards.sort((a, b) => {
    if (mode === 'za') return b.dataset.name.localeCompare(a.dataset.name);
    if (mode === 'light') {
      return (a.dataset.pol === 'light' ? 0 : 1) - (b.dataset.pol === 'light' ? 0 : 1)
        || a.dataset.name.localeCompare(b.dataset.name);
    }
    if (mode === 'dark') {
      return (a.dataset.pol === 'dark' ? 0 : 1) - (b.dataset.pol === 'dark' ? 0 : 1)
        || a.dataset.name.localeCompare(b.dataset.name);
    }
    return a.dataset.name.localeCompare(b.dataset.name);
  });
  cards.forEach(card => grid.appendChild(card));
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (error) {
    const helper = document.createElement('textarea');
    helper.value = text;
    helper.setAttribute('readonly', '');
    helper.style.position = 'absolute';
    helper.style.left = '-9999px';
    document.body.appendChild(helper);
    helper.select();
    const copied = document.execCommand('copy');
    helper.remove();
    return copied;
  }
}

q.addEventListener('input', applyFilters);
sort.addEventListener('change', () => { sortCards(); applyFilters(); });

document.querySelectorAll('.hs-chip').forEach(chip => {
  chip.addEventListener('click', () => {
    pol = chip.dataset.pol;
    document.querySelectorAll('.hs-chip').forEach(other => {
      other.classList.toggle('is-on', other === chip);
    });
    applyFilters();
  });
});

grid.addEventListener('click', async event => {
  const download = event.target.closest('.hs-dl');
  if (download) {
    if (window.gtag) window.gtag('event', 'download_skin_yaml', { skin: download.dataset.name });
    return; // let the browser download the YAML
  }

  const copyButton = event.target.closest('.hs-copy');
  const card = event.target.closest('.hs-card');
  if (!copyButton && !card) return;

  const command = (copyButton || card).dataset.cmd;
  const name = (copyButton ? card : card).dataset.name;
  if (await copyText(command)) {
    if (window.gtag) window.gtag('event', 'copy_skin_command', { skin: name, command });
    if (copyButton) {
      copyButton.classList.add('is-copied');
      copyButton.textContent = 'copied ✓';
      setTimeout(() => {
        copyButton.classList.remove('is-copied');
        copyButton.textContent = 'copy cmd';
      }, 1200);
    }
    say('copied: ' + command + ' — download the YAML and drop it in ~/.hermes/skins/');
  } else {
    say('could not copy — select the command manually');
  }
});

document.addEventListener('keydown', event => {
  if (event.key === '/' && document.activeElement !== q) {
    event.preventDefault();
    q.focus();
  }
});
</script>
</body>
</html>'''


if __name__ == "__main__":
    sys.exit(build())
