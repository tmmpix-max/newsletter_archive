"""Build the public photography archive from the newsletter export."""

import argparse
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from validation import IMAGE_HOSTS, validate_issue


SITE = Path(__file__).resolve().parents[1] / "site"
LOGO = "images/LogoEyeForWebsite.jpg"
PORTRAIT = "images/TomMuellerRaleighMag-Edit.jpg"
ASSETS = {name: (SITE / name).read_bytes() for name in ("archive.css", "contact.js", "search.js", "menu.js", LOGO, PORTRAIT)}
VERSIONS = {name: sha256(data).hexdigest()[:16] for name, data in ASSETS.items()}
# The stylesheet loads this texture directly, outside the HTML asset links.
ASSETS["images/grain.svg"] = (SITE / "images/grain.svg").read_bytes()


IMAGE_SOURCES = " ".join("https://" + host for host in IMAGE_HOSTS)


def page(title, content, root="", *, show_issue_nav=True):
    issue_nav = f"""<nav class="archive-nav" aria-label="Newsletter issues">
  <a href="{root}index.html">Latest issue</a>
  <a href="{root}archive.html">Archived Issues</a>
</nav>""" if show_issue_nav else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' {IMAGE_SOURCES}">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Thomas Mueller Photography</title>
<link rel="stylesheet" href="{root}archive.css?v={VERSIONS['archive.css']}">
</head>
<body id="top">
<div class="archive-bar">
  <a href="{root}index.html">Newsletter Archive</a>
  <div role="search" id="issue-search" data-index="{root}search-index.js?v={VERSIONS['search-index.js']}">
    <input type="search" placeholder="Search newsletters" aria-label="Search newsletters" aria-controls="matches" autocomplete="off">
    <div id="matches" hidden>
      <div role="status"></div>
      <div id="result-links"></div>
    </div>
  </div>
</div>
<script defer src="{root}search.js?v={VERSIONS['search.js']}"></script>
<header class="site-header">
  <a class="brand" href="https://www.tommuellerphoto.com/">
    <span class="mobile-name">Thomas Mueller Photography</span>
    <svg class="wordmark" viewBox="0 0 390 178" role="img" aria-label="Thomas Mueller Photography">
      <g fill="currentColor" text-anchor="middle">
        <text x="195" y="48" textLength="214" lengthAdjust="spacingAndGlyphs">THOMAS</text>
        <text x="195" y="107" textLength="241" lengthAdjust="spacingAndGlyphs">MUELLER</text>
        <text x="195" y="166" textLength="378" lengthAdjust="spacingAndGlyphs">PHOTOGRAPHY</text>
      </g>
    </svg>
    <img alt="" src="{root}{LOGO}?v={VERSIONS[LOGO]}">
  </a>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-links" hidden>Menu</button>
  <nav aria-label="Main" id="site-links">
    <a href="https://www.tommuellerphoto.com/">Home</a>
    <a href="https://www.tommuellerphoto.com/Portfolios">Portfolios</a>
    <a href="{root}index.html">Newsletter Archive</a>
    <a href="https://www.tommuellerphoto.com/search">Search</a>
    <a href="mailto:tom@tommuellerphoto.com" id="contact-link">Contact Me</a>
    <a href="https://www.tommuellerphoto.com/AboutMe/About-Me">About Me</a>
  </nav>
</header>
<script src="{root}menu.js?v={VERSIONS['menu.js']}"></script>
<main>
{issue_nav}
<div class="masthead">Thomas Mueller – Portrait and Fine Art Photography</div>
{content}<footer><a href="#top">Back to top ↑</a></footer></main>
<dialog id="contact" aria-labelledby="contact-title">
  <h2 id="contact-title">Contact Thomas Mueller</h2>
  <form method="dialog">
    <div class="contact-body">
      <img src="{root}{PORTRAIT}?v={VERSIONS[PORTRAIT]}" alt="Thomas Mueller in the studio" loading="lazy">
      <div class="contact-fields">
        To: Thomas Mueller
        <label>Your Email Address<input name="email" type="email" autocomplete="email" required autofocus></label>
        <label>Subject<input name="subject" maxlength="150" required></label>
        <label>Message<textarea name="message" rows="6" required></textarea></label>
        <small role="status">Your email app will open a draft for you to review and send.</small>
      </div>
    </div>
    <div class="contact-actions">
      <button type="button">Cancel</button>
      <button type="submit">Open email app</button>
    </div>
  </form>
</dialog>
<script src="{root}contact.js?v={VERSIONS['contact.js']}"></script>
</body>
</html>
"""


def safe_url(value):
    parsed = urlsplit(value)
    return escape(value) if parsed.scheme == "https" and parsed.hostname else ""


def photo_markup(photo, loading):
    url = safe_url(photo["url"]) if photo else ""
    if not url:
        return '<span class="photo-placeholder">Photograph unavailable</span>'
    return f'<img src="{url}" alt="" loading="{loading}" decoding="async">'


def date_markup(date):
    return f'<time datetime="{date.date()}">{date:%B} {date.day}, {date.year}</time>'


def issue_card(issue, date, loading, root=""):
    subject = escape(issue["subject"])
    photo = next((p for p in issue["photos"] if safe_url(p["url"])), None)
    return f"""<article class="issue-card">
<a href="{root}issues/{issue["id"]}.html">
  <div class="thumbnail">{photo_markup(photo, loading)}</div>
  <h2>{subject}</h2>
  {date_markup(date)}
</a>
</article>"""


def adjacent_issues(entries, index, root):
    links = []
    for target, rel, label in ((index + 1, "prev", "← Previous issue"),
                               (index - 1, "next", "Next issue →")):
        if 0 <= target < len(entries):
            item, date = entries[target]
            links.append(
                f'<a rel="{rel}" href="{root}issues/{item["id"]}.html">'
                f'<span>{label}</span>{photo_markup(item["photos"][0], "lazy")}'
                f'<span>{escape(item["subject"])}</span>{date_markup(date)}</a>'
            )
    if not links:
        return ""
    return '<nav class="neighbors" aria-label="Adjacent issues">' + "".join(links) + "</nav>"


def issue_page(entries, index, root="../"):
    issue, date = entries[index]
    intro = "".join(
        f'<p><a href="{root}archive.html">{escape(line)}</a></p>'
        if line.startswith("Now Available Archive ") else f"<p>{escape(line)}</p>"
        for line in issue["intro"]
    )
    subject = escape(issue["subject"])
    figures = []
    for photo_index, photo in enumerate(issue["photos"]):
        caption = "".join(f"<p>{escape(text)}</p>" for text in photo["description"])
        figures.append(
            f'<figure>{photo_markup(photo, "eager" if photo_index == 0 else "lazy")}'
            f"<figcaption>{caption}</figcaption></figure>"
        )
    lead = figures.pop(0) if figures else ""
    body = (
        f'<article class="letter"><div class="opening"><div class="intro">'
        f'<div class="label">Newsletter &nbsp; / &nbsp; {date_markup(date)}</div>'
        f'<h1>{subject}</h1>{intro}</div>{lead}</div>'
        f'{"".join(figures)}{adjacent_issues(entries, index, root)}</article>'
    )
    body += recent_issues(entries, root, issue["id"])
    return page(issue["subject"], body, root=root)


def recent_issues(entries, root="", current_id=None):
    recent = [(item, date) for item, date in entries[:4] if item["id"] != current_id][:3]
    cards = "".join(issue_card(item, date, "lazy", root) for item, date in recent)
    return (
        '<section><div class="section-title"><h2>Recent issues</h2>'
        f'<a href="{root}archive.html">View all issues →</a></div>'
        f'<div class="gallery">{cards}</div></section>'
    )


def gallery(title, issues, years, recent, selected=None):
    current = ' aria-current="page"' if selected is None else ""
    links = [f'<a href="archive.html"{current}>All years</a>']
    for year in years:
        current = ' aria-current="page"' if year == selected else ""
        links.append(f'<a href="{year}.html"{current}>{year}</a>')
    cards = "".join(
        issue_card(issue, date, "eager" if index < 3 else "lazy")
        for index, (issue, date) in enumerate(issues)
    )
    return page(title, (
        f'<h1>{escape(title)}</h1>'
        f'<nav class="years" aria-label="Browse by year">{"".join(links)}</nav>'
        '<a class="scroll-top" href="#top" aria-label="Back to top" title="Back to top" hidden>↑</a>'
        f'<div class="gallery">{cards}</div>'
    ) + recent_issues(recent), show_issue_nav=False)


def check_pages(destination, entries, years):
    """Stop both the weekly import and Pages deployment on a broken layout."""
    issues = {f"issues/{item['id']}.html": item for item, _ in entries}
    issues["index.html"] = entries[0][0]
    order = [item["id"] for item, _ in entries]
    positions = {key: index for index, key in enumerate(order)}
    galleries = ["archive.html", *(f"{year}.html" for year in years)]
    for name in [*issues, *galleries]:
        html = (destination / name).read_text(encoding="utf-8")
        root = "../" if name.startswith("issues/") else ""
        for asset, version in VERSIONS.items():
            if f'"{root}{asset}?v={version}"' not in html:
                raise ValueError(f"{name} missing current {asset}")
        header = html.partition('<header class="site-header">')[2].partition("</header>")[0]
        if header.count("<a href=") != 6:
            raise ValueError(f"{name} missing portfolio navigation")
        nav = html.partition('<nav class="archive-nav"')[2].partition("</nav>")[0]
        expected_links = [] if name in galleries else [root + "index.html", root + "archive.html"]
        if re.findall(r'href="([^"]+)"', nav) != expected_links:
            raise ValueError(f"{name} has incorrect issue navigation")
        if 'href="#top"' not in html or html.count("<h2>Recent issues</h2>") != 1:
            raise ValueError(f"{name} missing footer or recent issues")
        current = issues.get(name)
        if current:
            index = positions[current["id"]]
            expected_neighbors = []
            if index + 1 < len(order):
                expected_neighbors.append(("prev", f"{root}issues/{order[index + 1]}.html"))
            if index > 0:
                expected_neighbors.append(("next", f"{root}issues/{order[index - 1]}.html"))
            if re.findall(r'<a rel="(prev|next)" href="([^"]+)"', html) != expected_neighbors:
                raise ValueError(f"{name} has incorrect adjacent issue links")
            for text in [current["subject"], *current["intro"]]:
                if escape(text) not in html.split("</article>")[0]:
                    raise ValueError(f"{name} missing issue text")
        recent = html.split("<h2>Recent issues</h2>")[1].partition("</section>")[0]
        expected = [f"{root}issues/{item['id']}.html" for item, _ in entries[:4]
                    if item is not current][:3]
        if re.findall(r'<a href="([^"]*issues/[^"]+)"', recent) != expected:
            raise ValueError(f"{name} has incorrect recent issue links")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    source = args.archive
    # The original Pages workflow passes the old ZIP beside the restored JSON.
    if source.suffix == ".zip":
        source = source.with_name("issues.json")
    issues = json.loads(source.read_text(encoding="utf-8"))
    for issue in issues:
        validate_issue(issue)
    eastern = ZoneInfo("America/New_York")
    entries = [
        (issue, datetime.fromisoformat(issue["send_time"]).astimezone(eastern))
        for issue in issues
    ]
    entries.sort(key=lambda item: item[1], reverse=True)
    ids = [issue["id"] for issue, _ in entries]
    if not ids or len(ids) != len(set(ids)) or any(not re.fullmatch(r"[a-zA-Z0-9]+", i) for i in ids):
        raise ValueError("Expected a nonempty archive with unique, alphanumeric issue IDs")
    index = [
        dict(id=item["id"], title=item["subject"], date=f"{date:%B} {date.day}, {date.year}",
             text=" ".join(item["intro"] + [line for photo in item["photos"]
                                              for line in photo["description"]]))
        for item, date in entries
    ]
    data = ("window.newsletterIndex = " + json.dumps(index) + ";").encode()
    ASSETS["search-index.js"] = data
    VERSIONS["search-index.js"] = sha256(data).hexdigest()[:16]
    destination = args.destination
    (destination / "issues").mkdir(parents=True, exist_ok=True)
    years = defaultdict(list)
    for index, (issue, date) in enumerate(entries):
        years[date.year].append((issue, date))
        (destination / "issues" / f'{issue["id"]}.html').write_text(
            issue_page(entries, index), encoding="utf-8"
        )
    (destination / "index.html").write_text(
        issue_page(entries, 0, root=""), encoding="utf-8"
    )
    (destination / "archive.html").write_text(
        gallery("Archived Issues", entries, years, entries), encoding="utf-8"
    )
    for year, year_entries in years.items():
        (destination / f"{year}.html").write_text(
            gallery(f"Archived Issues · {year}", year_entries, years, entries, year),
            encoding="utf-8",
        )
    for name, data in ASSETS.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    check_pages(destination, entries, years)
    print(f"Built {len(entries)} issues across {len(years)} years")


if __name__ == "__main__":
    main()
