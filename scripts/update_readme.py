import concurrent.futures
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = os.environ.get("GITHUB_OWNER", "Dhanush0254")
PORTFOLIO_URL = "https://dhanush-a.netlify.app/"
README_PATH = Path("README.md")

# Recruiter-first ranking: strongest AI / full-stack systems always stay at the top
PRIORITY_ORDER = [
    "ALIP-Main",
    "BharatBuild",
    "DocuMind-AI",
    "ScanFeast-Main",
    "codeinsight-ai",
    "SmartNews",
    "NeuroLearn",
    "UPI-Fraud-Shield",
    "mirofish-gemini-groq",
    "Smaran-AI",
    "Medical-AI",
    "GradeCast-AI",
    "Next-Gen-Learning-Dashboard",
    "sales-dashboard",
    "Aurevia-One",
    "ALIP-Website",
    "itzfizz-scroll-animation",
    "Airline-reservation",
    "Sanjeeeveni",
]
PRIORITY_INDEX = {name.lower(): idx for idx, name in enumerate(PRIORITY_ORDER)}

CURATED_STACKS = {
    "alip-main": "Python · FastAPI · React 19",
    "bharatbuild": "MERN · FastAPI · ML",
    "documind-ai": "React · Express · FastAPI · FAISS",
    "scanfeast-main": "MERN · Socket.IO",
    "codeinsight-ai": "React · Node · Gemini",
    "smartnews": "JS · Gemini · 7 APIs",
    "neurolearn": "React · Node · Gemini · Ollama",
    "upi-fraud-shield": "JS · MongoDB GridFS",
    "mirofish-gemini-groq": "Python · Gemini · Groq",
    "smaran-ai": "TS · React 19 · Supabase",
    "medical-ai": "Python · OCR · ML",
    "gradecast-ai": "Flask · scikit-learn",
    "next-gen-learning-dashboard": "Next.js · Supabase · Framer",
    "sales-dashboard": "Next.js 15 · TypeScript",
    "aurevia-one": "React · JS",
    "alip-website": "React 18 · Vite · Framer",
    "itzfizz-scroll-animation": "TypeScript",
    "airline-reservation": "HTML · CSS · JS",
    "sanjeeeveni": "Python · Whisper · Flutter",
}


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
        "Vercel": ("Vercel", "000000", "vercel", "white"),
        "Render": ("Render", "46E3B7", "render", "black"),
        "GitHub Pages": ("Pages", "222222", "githubpages", "white"),
        "Netlify": ("Netlify", "00C7B7", "netlify", "white"),
        "Other": ("Live", "238636", "", "white"),
    }
    label, color, logo, logo_color = styles.get(platform, styles["Other"])
    logo_part = f"&logo={logo}&logoColor={logo_color}" if logo else ""
    return f"[![{label}](https://img.shields.io/badge/{label}-{color}?style=flat-square{logo_part})]({url})"


def check_url(item: tuple[str, str, str]) -> dict:
    key, plat, url = item
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"User-Agent": "Mozilla/5.0 (compatible; GitHub-Profile-Status-Check)"},
    )
    timeout_s = 25 if plat == "Render" else 15
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            code = resp.status
            if 200 <= code < 400:
                return {"key": key, "plat": plat, "url": url, "label": "Online", "color": "2EA043", "up": True}
            return {"key": key, "plat": plat, "url": url, "label": f"HTTP {code}", "color": "D29922", "up": False}
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429):
            return {"key": key, "plat": plat, "url": url, "label": "Reachable", "color": "9E6A03", "up": True}
        if e.code in (502, 503, 504) and plat == "Render":
            return {"key": key, "plat": plat, "url": url, "label": "Sleeping", "color": "D29922", "up": False}
        return {"key": key, "plat": plat, "url": url, "label": f"HTTP {e.code}", "color": "DA3633", "up": False}
    except Exception:
        if plat == "Render":
            return {"key": key, "plat": plat, "url": url, "label": "Sleeping", "color": "D29922", "up": False}
        return {"key": key, "plat": plat, "url": url, "label": "Offline", "color": "DA3633", "up": False}


def status_badge(label: str, color: str) -> str:
    safe_label = label.replace("-", "--").replace(" ", "_")
    return f"![{label}](https://img.shields.io/badge/{safe_label}-{color}?style=flat-square)"


def count_badge(label: str, count: int, total_up: int, color: str, logo: str = "", logo_color: str = "white") -> str:
    msg = f"{total_up}%2F{count}_up" if count > 0 else "0"
    safe_label = label.replace("-", "--").replace(" ", "_")
    logo_part = f"&logo={logo}&logoColor={logo_color}" if logo else ""
    return f"![{label}](https://img.shields.io/badge/{safe_label}-{msg}-{color}?style=for-the-badge{logo_part})"


def truncate(text: str, limit: int = 80) -> str:
    clean = " ".join((text or "").replace("|", "\\|").split())
    if len(clean) <= limit:
        return clean or "—"
    return clean[: limit - 1].rstrip() + "…"


def build_projects_section(repos: list[dict]) -> str:
    # Sort best projects first; any newly created public repos slot right after by newest push
    ranked = sorted(
        repos,
        key=lambda r: (
            PRIORITY_INDEX.get(r["name"].lower(), len(PRIORITY_ORDER)),
            "" if r["name"].lower() in PRIORITY_INDEX else f"~{r.get('pushed_at') or ''}",
            r["name"].lower(),
        ),
    )

    # Check Portfolio (Netlify) + every public repo with a homepage URL
    checks_to_run: list[tuple[str, str, str]] = [("__portfolio__", "Netlify", PORTFOLIO_URL)]
    for r in ranked:
        home = (r.get("homepage") or "").strip()
        if home.startswith(("http://", "https://")):
            checks_to_run.append((r["name"], detect_platform(home), home))

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(check_url, checks_to_run))

    status_by_key = {x["key"]: x for x in results}

    plat_counts: dict[str, tuple[int, int]] = {}
    for plat in ("Vercel", "Render", "GitHub Pages", "Netlify", "Other"):
        subset = [x for x in results if x["plat"] == plat]
        if subset:
            plat_counts[plat] = (len(subset), sum(1 for x in subset if x["up"]))

    total_live = len(results)
    total_up = sum(1 for x in results if x["up"])
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    safe_now = now_str.replace("-", "--").replace(" ", "_").replace(":", "%3A")
    overall_color = "2EA043" if total_up == total_live else ("D29922" if total_up > 0 else "DA3633")

    summary = [
        f"![Total Live](https://img.shields.io/badge/Total_Live-{total_up}%2F{total_live}_Up-{overall_color}?style=for-the-badge)",
    ]
    if "Vercel" in plat_counts:
        summary.append(count_badge("Vercel", *plat_counts["Vercel"], "000000", "vercel", "white"))
    if "Render" in plat_counts:
        summary.append(count_badge("Render", *plat_counts["Render"], "46E3B7", "render", "black"))
    if "GitHub Pages" in plat_counts:
        summary.append(count_badge("Pages", *plat_counts["GitHub Pages"], "222222", "githubpages", "white"))
    if "Netlify" in plat_counts:
        summary.append(count_badge("Netlify", *plat_counts["Netlify"], "00C7B7", "netlify", "white"))
    if "Other" in plat_counts:
        summary.append(count_badge("Other", *plat_counts["Other"], "58A6FF"))

    lines = [
        '<div align="center">',
        "",
        " ".join(summary),
        "",
        f"![Last Checked](https://img.shields.io/badge/Last_Checked-{safe_now}-58A6FF?style=flat-square)",
        "",
        "</div>",
        "",
        f"> **{len(ranked)} public projects** ranked best first (+ [Portfolio]({PORTFOLIO_URL}) on Netlify). Live status & counts are auto-checked daily via GitHub Actions.",
        "",
        "| # | Project | Stack | Overview | Status | Live |",
        "| :---: | --- | --- | --- | :---: | :---: |",
    ]
    for idx, r in enumerate(ranked, 1):
        name = r["name"]
        fork_tag = " *(fork)*" if r.get("fork") else ""
        stack = CURATED_STACKS.get(name.lower()) or (r.get("language") or "Docs")
        desc = truncate(r.get("description") or "", 76)
        st = status_by_key.get(name)
        if st:
            st_cell = status_badge(st["label"], st["color"])
            live_cell = platform_badge(st["plat"], st["url"])
        else:
            st_cell = "—"
            live_cell = "—"
        lines.append(
            f"| {idx} | [**{name}**](https://github.com/{OWNER}/{name}){fork_tag} | {stack} | {desc} | {st_cell} | {live_cell} |"
        )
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
    updated = replace_block(original, "AUTO-PROJECTS", build_projects_section(repos))
    if updated != original:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"README.md updated with {len(repos)} public projects.")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
