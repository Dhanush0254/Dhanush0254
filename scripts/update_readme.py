import json
import os
import re
import urllib.request
from pathlib import Path

OWNER = os.environ.get("GITHUB_OWNER", "Dhanush0254")
PORTFOLIO_URL = "https://dhanush-a.netlify.app/"
README_PATH = Path("README.md")


def fetch_public_repos() -> list[dict]:
    url = f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner&sort=pushed"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    # Strictly public, non-profile repos
    return [r for r in data if not r.get("private") and r.get("name", "").lower() != OWNER.lower()]


def detect_platform(url: str) -> str:
    low = url.lower()
    if "vercel.app" in low:
        return "Vercel"
    if "onrender.com" in low or "render.com" in low:
        return "Render"
    if "github.io" in low:
        return "GitHub Pages"
    if "netlify.app" in low:
        return "Netlify"
    return "Other"


def platform_badge(platform: str, url: str) -> str:
    styles = {
        "Vercel": ("Vercel", "000000", "vercel"),
        "Render": ("Render", "46E3B7", "render"),
        "GitHub Pages": ("Pages", "222222", "githubpages"),
        "Netlify": ("Netlify", "00C7B7", "netlify"),
        "Other": ("Live", "238636", ""),
    }
    label, color, logo = styles.get(platform, styles["Other"])
    logo_part = f"&logo={logo}&logoColor=white" if logo else ""
    if platform == "Render":
        logo_part = f"&logo={logo}&logoColor=black"
    return f"[![{label}](https://img.shields.io/badge/{label}-{color}?style=flat-square{logo_part})]({url})"


def truncate(text: str, limit: int = 95) -> str:
    clean = " ".join((text or "").replace("|", "\\|").split())
    if len(clean) <= limit:
        return clean or "—"
    return clean[: limit - 1].rstrip() + "…"


def build_live_section(repos: list[dict]) -> str:
    entries = [("Portfolio", "Netlify", PORTFOLIO_URL, "Personal developer portfolio website")]
    for r in repos:
        home = (r.get("homepage") or "").strip()
        if not home or not home.startswith(("http://", "https://")):
            continue
        plat = detect_platform(home)
        entries.append((r["name"], plat, home, truncate(r.get("description") or "", 80)))

    order = {"Vercel": 0, "Render": 1, "GitHub Pages": 2, "Netlify": 3, "Other": 4}
    entries.sort(key=lambda x: (order.get(x[1], 9), x[0].lower()))

    lines = [
        "> Auto-synced from every public repo's **About → Website** field via GitHub Actions. Set a Vercel, Render, or Pages URL on any public repo and it shows up here automatically.",
        "",
        "| Project | Platform | Overview | Open |",
        "| --- | --- | --- | :---: |",
    ]
    for name, plat, url, desc in entries:
        if name == "Portfolio":
            proj_cell = "**Portfolio**"
        else:
            proj_cell = f"[**{name}**](https://github.com/{OWNER}/{name})"
        lines.append(f"| {proj_cell} | {plat} | {desc} | {platform_badge(plat, url)} |")
    return "\n".join(lines)


def build_recent_section(repos: list[dict], count: int = 6) -> str:
    sorted_repos = sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:count]
    lines = [
        "> Automatically updated daily with the latest public repositories pushed on this account.",
        "",
        "| Repository | Updated | Stack | Description | Live |",
        "| --- | :---: | :---: | --- | :---: |",
    ]
    for r in sorted_repos:
        name = r["name"]
        updated = (r.get("pushed_at") or "")[:10]
        lang = r.get("language") or "Docs"
        desc = truncate(r.get("description") or "", 85)
        home = (r.get("homepage") or "").strip()
        live = platform_badge(detect_platform(home), home) if home.startswith(("http://", "https://")) else "—"
        lines.append(f"| [**{name}**](https://github.com/{OWNER}/{name}) | `{updated}` | `{lang}` | {desc} | {live} |")
    return "\n".join(lines)


def replace_block(content: str, marker: str, body: str) -> str:
    start = f"<!-- {marker}:START -->"
    end = f"<!-- {marker}:END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    replacement = f"{start}\n{body}\n{end}"
    if not pattern.search(content):
        raise RuntimeError(f"Markers {start} / {end} not found in README.md")
    return pattern.sub(replacement, content, count=1)


def main():
    repos = fetch_public_repos()
    original = README_PATH.read_text(encoding="utf-8")
    updated = replace_block(original, "AUTO-LIVE", build_live_section(repos))
    updated = replace_block(updated, "AUTO-RECENT", build_recent_section(repos))
    if updated != original:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"README.md updated using {len(repos)} public repositories.")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
