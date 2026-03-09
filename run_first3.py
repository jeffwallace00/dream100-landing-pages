#!/usr/bin/env python3
"""Build landing page drafts for first 3 prospects in prospects.csv.

Workflow:
1) Read first 3 rows from prospects.csv
2) Scrape basic homepage metadata and style tokens
3) Generate single-file landing pages + research JSON
4) Create GitHub repos, upload index.html, enable GitHub Pages
5) Write prospects_with_pages.csv with the live pages URL
"""

from __future__ import annotations

import base64
import csv
import html
import json
import os
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


INPUT_CSV = Path("prospects.csv")
OUTPUT_ROOT = Path("generated_pages")
OUTPUT_CSV = Path("prospects_with_pages.csv")
GITHUB_API = "https://api.github.com"


@dataclass
class ProspectResearch:
    name: str
    website: str
    title: str
    description: str
    headings: List[str]
    inferred_voice: str
    inferred_offer: str
    inferred_audience: str
    primary_color: str
    background_color: str


def fetch_html(url: str) -> str:
    req = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ProspectResearchBot/1.0)"},
    )
    with urlopen(req, timeout=20) as resp:
        raw = resp.read()
    return raw.decode("utf-8", errors="ignore")


def first_match(pattern: str, text: str, default: str = "") -> str:
    m = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    return html.unescape(m.group(1).strip()) if m else default


def collect_headings(page: str) -> List[str]:
    matches = re.findall(r"<(h1|h2|h3)[^>]*>(.*?)</\1>", page, flags=re.IGNORECASE | re.DOTALL)
    cleaned = []
    for _, content in matches:
        value = re.sub(r"<[^>]+>", " ", content)
        value = re.sub(r"\s+", " ", html.unescape(value)).strip()
        if value:
            cleaned.append(value)
    return cleaned[:8]


def infer_voice(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["evidence", "clinical", "science", "protocol"]):
        return "Clinical and evidence-led"
    if any(k in t for k in ["freedom", "hustle", "crush", "dominate"]):
        return "Direct and motivational"
    if any(k in t for k in ["luxury", "bespoke", "premium", "exclusive"]):
        return "Premium and aspirational"
    return "Clear, practical, and results-focused"


def infer_offer(text: str) -> str:
    t = text.lower()
    if "course" in t or "program" in t:
        return "Flagship coaching/program offer"
    if "agency" in t or "services" in t:
        return "Done-for-you service engagement"
    if "consult" in t or "call" in t:
        return "Consultation and strategic advisory"
    return "Transformation-focused primary offer"


def infer_audience(text: str) -> str:
    t = text.lower()
    if "founder" in t or "ceo" in t or "startup" in t:
        return "Founders and business leaders"
    if "women" in t or "moms" in t:
        return "Women seeking a practical transformation plan"
    if "coaches" in t or "consultants" in t:
        return "Coaches and service professionals"
    return "Ambitious people seeking measurable results"


def parse_colors(page: str) -> Dict[str, str]:
    hexes = re.findall(r"#(?:[0-9a-fA-F]{3}){1,2}\b", page)
    primary = hexes[0] if hexes else "#111827"
    bg = "#ffffff"
    for h in hexes:
        if h.lower() in {"#ffffff", "#fff", "#f8f8f8", "#fafafa"}:
            bg = h
            break
    return {"primary": primary, "bg": bg}


def research_prospect(name: str, website: str) -> ProspectResearch:
    try:
        page = fetch_html(website)
    except (URLError, TimeoutError, OSError):
        page = ""
    title = first_match(r"<title[^>]*>(.*?)</title>", page, default=name)
    description = first_match(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        page,
        default=f"Learn how {name} helps clients get better outcomes.",
    )
    headings = collect_headings(page)
    colors = parse_colors(page)
    sample_text = " ".join([title, description] + headings)
    return ProspectResearch(
        name=name,
        website=website,
        title=title,
        description=description,
        headings=headings,
        inferred_voice=infer_voice(sample_text),
        inferred_offer=infer_offer(sample_text),
        inferred_audience=infer_audience(sample_text),
        primary_color=colors["primary"],
        background_color=colors["bg"],
    )


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def build_html(r: ProspectResearch) -> str:
    bullets = "".join(f"<li>{html.escape(h)}</li>" for h in (r.headings or [r.description]))
    return f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>{html.escape(r.name)} | Custom Funnel</title>
  <style>
    :root {{ --primary: {r.primary_color}; --bg: {r.background_color}; --text: #111; }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; font-family: Inter, Arial, sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
    .container {{ width:min(1040px, 92%); margin:0 auto; }}
    nav {{ display:flex; justify-content:space-between; align-items:center; padding:18px 0; }}
    .btn {{ background:var(--primary); color:#fff; border:0; border-radius:10px; padding:12px 18px; text-decoration:none; display:inline-block; }}
    section {{ padding:56px 0; border-top:1px solid #ececec; }}
    h1,h2 {{ line-height:1.15; }}
    .hero h1 {{ font-size:clamp(2rem, 4.5vw, 3.4rem); margin:0 0 12px; }}
    .card {{ background:#fff; border:1px solid #eaeaea; border-radius:14px; padding:20px; }}
    .grid {{ display:grid; gap:20px; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); }}
  </style>
</head>
<body>
  <div class=\"container\">
    <nav>
      <strong>{html.escape(r.name)}</strong>
      <a class=\"btn\" href=\"#cta\">Book a Call</a>
    </nav>
  </div>
  <section class=\"hero\">
    <div class=\"container\">
      <h1>{html.escape(r.title)}</h1>
      <p>{html.escape(r.description)}</p>
      <a class=\"btn\" href=\"#cta\">See If This Is a Fit</a>
    </div>
  </section>
  <section><div class=\"container\"><h2>Who This Is For</h2><p>{html.escape(r.inferred_audience)}</p></div></section>
  <section><div class=\"container\"><h2>The Problem We Solve</h2><p>If you're tired of inconsistent results, scattered tactics, and advice overload, this page is built to convert your next best clients.</p></div></section>
  <section><div class=\"container\"><h2>The Mechanism</h2><p>{html.escape(r.inferred_offer)} delivered with a {html.escape(r.inferred_voice.lower())} voice.</p></div></section>
  <section><div class=\"container\"><h2>Proof & Message Pulls</h2><div class=\"card\"><ul>{bullets}</ul></div></div></section>
  <section><div class=\"container grid\"><div class=\"card\"><h2>Free Lead Magnet</h2><p>Get the 7-point readiness checklist before you apply.</p><a class=\"btn\" href=\"#\">Download</a></div><div class=\"card\"><h2>Offer</h2><p>Primary offer details and pricing should be inserted from live sales pages.</p><a class=\"btn\" href=\"#\">Apply Now</a></div></div></section>
  <section id=\"cta\"><div class=\"container\"><h2>Ready for the next level?</h2><p>Book a call and map your custom plan.</p><a class=\"btn\" href=\"#\">Book a Call</a></div></section>
</body>
</html>"""


def github_request(token: str, method: str, path: str, payload: Optional[dict] = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(
        f"{GITHUB_API}{path}",
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "prospect-funnel-automation",
            "Content-Type": "application/json",
        },
    )
    with urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body) if body else {}


def github_create_or_reuse_repo(token: str, owner: str, repo: str) -> None:
    try:
        github_request(
            token,
            "POST",
            "/user/repos",
            {"name": repo, "private": False, "auto_init": True, "description": f"Landing page funnel for {repo}"},
        )
    except HTTPError as e:
        if e.code != 422:
            raise


def github_upload_index(token: str, owner: str, repo: str, html_content: str) -> None:
    encoded = base64.b64encode(html_content.encode("utf-8")).decode("ascii")
    github_request(
        token,
        "PUT",
        f"/repos/{owner}/{repo}/contents/index.html",
        {"message": "Add generated landing page", "content": encoded, "branch": "main"},
    )


def github_enable_pages(token: str, owner: str, repo: str) -> str:
    try:
        resp = github_request(
            token,
            "POST",
            f"/repos/{owner}/{repo}/pages",
            {"source": {"branch": "main", "path": "/"}},
        )
        return resp.get("html_url", f"https://{owner}.github.io/{repo}/")
    except HTTPError as e:
        if e.code == 409 or e.code == 422:
            details = github_request(token, "GET", f"/repos/{owner}/{repo}/pages")
            return details.get("html_url", f"https://{owner}.github.io/{repo}/")
        raise


def deploy_page(token: str, owner: str, repo: str, html_content: str) -> str:
    github_create_or_reuse_repo(token, owner, repo)
    github_upload_index(token, owner, repo, html_content)
    pages_url = github_enable_pages(token, owner, repo)
    # Allow GitHub Pages provisioning to settle.
    time.sleep(1.5)
    return pages_url


def deploy_owner_from_token(token: str) -> str:
    profile = github_request(token, "GET", "/user")
    login = profile.get("login", "")
    if not login:
        raise RuntimeError("Unable to resolve GitHub login from token.")
    return login


def run() -> None:
    if not INPUT_CSV.exists():
        raise FileNotFoundError(f"Missing {INPUT_CSV}. Add it to the repo root and rerun.")

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    with INPUT_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    first_three = rows[:3]
    if not first_three:
        raise RuntimeError("prospects.csv has no data rows")

    github_token = os.environ.get("GITHUB_TOKEN", "").strip()
    owner = deploy_owner_from_token(github_token) if github_token else ""

    out_rows = []
    for row in first_three:
        name = (row.get("name") or row.get("Name") or "").strip()
        website = (row.get("website") or row.get("url") or row.get("Website") or "").strip()
        if not name or not website:
            continue

        research = research_prospect(name, website)
        slug = slugify(name)
        prospect_dir = OUTPUT_ROOT / slug
        prospect_dir.mkdir(parents=True, exist_ok=True)

        html_output = build_html(research)
        (prospect_dir / "research.json").write_text(json.dumps(asdict(research), indent=2), encoding="utf-8")
        (prospect_dir / "index.html").write_text(html_output, encoding="utf-8")

        repo_name = f"{slug}-funnel"
        if github_token:
            try:
                row["github_pages_url"] = deploy_page(github_token, owner, repo_name, html_output)
            except Exception:
                row["github_pages_url"] = f"DEPLOY_FAILED/{repo_name}"
        else:
            row["github_pages_url"] = f"PENDING_DEPLOYMENT/{repo_name}"

        out_rows.append(row)

    fieldnames = list(out_rows[0].keys()) if out_rows else ["name", "website", "github_pages_url"]
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"Generated {len(out_rows)} pages under {OUTPUT_ROOT}")
    if github_token:
        print("GitHub deployment attempted for all generated pages.")
    else:
        print("GITHUB_TOKEN not set. Wrote placeholder deployment URLs.")


if __name__ == "__main__":
    run()
