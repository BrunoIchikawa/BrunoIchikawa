#!/usr/bin/env python3
"""Gera cards SVG (Dark/Light) estilo GitHub Primer com peso normalizado por projeto."""

import html
import json
import os
import urllib.request
from pathlib import Path

OWNER = (
    os.environ.get("GITHUB_REPOSITORY_OWNER")
    or os.environ.get("GITHUB_USER")
    or "BrunoIchikawa"
)
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OUT_DIR = Path(os.environ.get("OUT_DIR", "dist"))

LINGUIST_COLORS = {
    "C#": "#178600",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "Java": "#b07219",
    "Dart": "#00B4AB",
    "PHP": "#4F5D95",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "JavaScript": "#f1e05a",
    "HTML/CSS/PHP": "#e34c26",
    "HTML/CSS": "#e34c26",
    "Outros": "#8b949e",
}

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "border": "#30363d",
        "divider": "#21262d",
        "title": "#e6edf3",
        "text": "#c9d1d9",
        "secondary": "#8b949e",
        "muted": "#6e7681",
        "track": "#21262d",
    },
    "light": {
        "bg": "#ffffff",
        "border": "#d0d7de",
        "divider": "#d8dee4",
        "title": "#1f2328",
        "text": "#24292f",
        "secondary": "#57606a",
        "muted": "#6e7781",
        "track": "#eaeef2",
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"


def api_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "BrunoIchikawa-profile-card",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_normalized_languages():
    repos = api_get(f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner")
    selected = [
        r
        for r in repos
        if not r.get("private")
        and not r.get("fork")
        and r.get("name", "").lower() != OWNER.lower()
    ]

    totals = {}
    counted_repos = 0

    for repo in selected:
        name = repo["name"]
        langs = api_get(f"https://api.github.com/repos/{OWNER}/{name}/languages")
        total_bytes = sum(langs.values())
        if total_bytes <= 0:
            continue
        counted_repos += 1
        for lang, bcount in langs.items():
            totals[lang] = totals.get(lang, 0.0) + (bcount / total_bytes)

    if counted_repos == 0:
        raise RuntimeError("Nenhum repositorio publico com codigo encontrado.")

    avg = {k: (v / counted_repos) * 100.0 for k, v in totals.items()}

    items = sorted(avg.items(), key=lambda kv: kv[1], reverse=True)
    if len(items) > 6:
        web_keys = {"HTML", "CSS", "PHP"}
        kept = []
        web_sum = 0.0
        other_sum = 0.0
        for lang, pct in items:
            if lang in web_keys:
                web_sum += pct
            elif len(kept) < 5:
                kept.append((lang, pct))
            else:
                other_sum += pct
        if web_sum > 0:
            kept.append(("HTML/CSS/PHP", web_sum))
        if other_sum > 0:
            if len(kept) < 6:
                kept.append(("Outros", other_sum))
            else:
                last_k, last_v = kept[-1]
                kept[-1] = (last_k, last_v + other_sum)
        items = sorted(kept, key=lambda kv: kv[1], reverse=True)[:6]

    sum_pct = sum(v for _, v in items)
    normalized = [(k, (v / sum_pct) * 100.0) for k, v in items]
    return counted_repos, normalized


def render_svg(mode: str, repo_count: int, items: list[tuple[str, float]]) -> str:
    t = THEMES[mode]
    bar_x, bar_y, bar_w, bar_h = 20, 46, 300, 8
    gap = 1.5
    n = len(items)
    usable_w = bar_w - gap * max(0, n - 1)

    segments = []
    cur_x = float(bar_x)
    for idx, (lang, pct) in enumerate(items):
        color = LINGUIST_COLORS.get(lang, "#8b949e")
        w = (bar_x + bar_w - cur_x) if idx == n - 1 else (usable_w * (pct / 100.0))
        if w < 1.0:
            w = 1.0
        segments.append(
            f'    <rect x="{cur_x:.2f}" y="{bar_y}" width="{w:.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += w + gap

    legend = []
    col_x = [20, 178]
    row_y = [78, 104, 130]
    for idx, (lang, pct) in enumerate(items[:6]):
        col = idx % 2
        row = idx // 2
        x = col_x[col]
        y = row_y[row]
        color = LINGUIST_COLORS.get(lang, "#8b949e")
        label = html.escape(lang)
        pct_text = f"{pct:.1f}%"
        pct_x = 160 if col == 0 else 320
        legend.append(
            f'  <circle cx="{x + 4.5:.1f}" cy="{y - 4:.1f}" r="4.5" fill="{color}"/>'
        )
        legend.append(
            f'  <text x="{x + 15}" y="{y}" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t["text"]}">{label}</text>'
        )
        legend.append(
            f'  <text x="{pct_x}" y="{y}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t["secondary"]}">{pct_text}</text>'
        )

    repos_label = f"{repo_count} repos públicos" if repo_count != 1 else "1 repo público"
    seg_block = "\n".join(segments)
    leg_block = "\n".join(legend)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="340" height="192" viewBox="0 0 340 192" fill="none" role="img" aria-label="Linguagens nos Projetos">
  <defs>
    <clipPath id="bar-clip-{mode}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4"/>
    </clipPath>
  </defs>

  <rect x="0.5" y="0.5" width="339" height="191" rx="10" fill="{t["bg"]}" stroke="{t["border"]}"/>

  <text x="20" y="30" font-family="{FONT_SANS}" font-size="13.5" font-weight="600" fill="{t["title"]}">Linguagens nos Projetos</text>
  <text x="320" y="30" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t["secondary"]}">{html.escape(repos_label)}</text>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{t["track"]}"/>
  <g clip-path="url(#bar-clip-{mode})">
{seg_block}
  </g>

{leg_block}

  <line x1="20" y1="152" x2="320" y2="152" stroke="{t["divider"]}" stroke-width="1"/>
  <text x="20" y="172" font-family="{FONT_SANS}" font-size="10.2" fill="{t["muted"]}">Peso normalizado por projeto · atualizado via GitHub Actions</text>
</svg>
"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    repo_count, items = collect_normalized_languages()
    for mode in ("dark", "light"):
        out_path = OUT_DIR / f"langs-{mode}.svg"
        out_path.write_text(render_svg(mode, repo_count, items), encoding="utf-8", newline="\n")
    print(f"Gerado dist/langs-*.svg para {repo_count} repositorios:", [(k, round(v, 1)) for k, v in items])


if __name__ == "__main__":
    main()
