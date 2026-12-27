"""Refresh public newsletter content from sent Mailchimp campaigns."""
import base64
import json
import os
from pathlib import Path
import re
from urllib.request import Request, HTTPRedirectHandler, build_opener

from bs4 import BeautifulSoup

from validation import allowed_url, validate_issue


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected Mailchimp redirect")


def get(path):
    prefix = os.getenv("MAILCHIMP_SERVER_PREFIX") or os.environ["MAILCHIMP_API_KEY"].rsplit("-", 1)[-1]
    if not re.fullmatch(r"us[0-9]+", prefix):
        raise ValueError("Unexpected Mailchimp region")
    auth = base64.b64encode(("user:" + os.environ["MAILCHIMP_API_KEY"]).encode()).decode()
    request = Request(f"https://{prefix}.api.mailchimp.com/3.0/{path}",
                      headers={"Authorization": "Basic " + auth})
    with build_opener(NoRedirect).open(request, timeout=45) as response:
        return json.load(response)


def restore_header_photo(soup, photos):
    # Classic Mailchimp templates sometimes put the upper photograph in CSS.
    # A header alone is insufficient evidence (it could be branding).
    header = soup.select_one("#templateHeader")
    if header is None or len(photos) != 1:
        return
    caption = " ".join(photos[0]["description"]).lower()
    plural = any(node.get_text(strip=True) == "THIS WEEK'S IMAGES"
                 for node in soup.select(".mcnTextContent"))
    if not plural and not ("below" in caption and
                           re.search(r"above|on top|at the top", caption)):
        return
    match = re.search(r"""background(?:-image)?\s*:[^;]*?url\(\s*["']?([^"')\s]+)""",
                      header.get("style", ""), re.I)
    if not match or match[1] == photos[0]["url"]:
        return
    if not allowed_url(match[1], photo=True):
        raise ValueError("Unexpected newsletter header image source")
    photos.insert(0, dict(url=match[1], description=photos[0]["description"]))
    photos[1]["description"] = []


def extract(campaign, html):
    soup = BeautifulSoup(html, "html.parser")
    intro, photos = [], []
    paragraphs = intro
    for node in soup.select(".mceText, .mcnTextContent, img"):
        if node.name == "img":
            src = node.get("src", "")
            if float(node.get("width", "0").rstrip("%")) < 200:
                continue
            if not allowed_url(src, photo=True):
                raise ValueError("Unexpected newsletter image source")
            paragraphs = []
            photos.append(dict(url=src, description=paragraphs))
            continue
        headings = node.select("h1")
        if headings and headings[0].get_text(strip=True) == "Now Available Archive":
            intro.append(" ".join(node.get_text(" ", strip=True).split()))
            continue
        if node.get_text(strip=True).lower().startswith("copyright"):
            continue
        for br in node.select("br"):
            br.replace_with("\n")
        for p in node.select("p,h1,h2,h3,li"):
            p.insert_after("\n")
        for line in node.get_text().splitlines():
            line = " ".join(line.split())
            if not line or re.match(r"view this email|copyright|I would love to hear|unsubscribe", line, re.I):
                continue
            if "*|" in line or "@" in line:
                continue
            if line in {"Thomas Mueller Photography", "and Digital Art", "A Newsletter",
                        "The Photography and Digital Art of", "Tom Mueller",
                        "Portrait and Fine Art Photography - Digital Art",
                        "The Photography of Tom Mueller", "Portrait and Fine Art Photography",
                        "an Art Update Newsletter", "THIS WEEK'S IMAGE", "THIS WEEK'S IMAGES"}:
                continue
            paragraphs.append(line)
    restore_header_photo(soup, photos)
    return dict(id=campaign["id"], subject=campaign["settings"]["subject_line"],
                send_time=campaign["send_time"], url=campaign["long_archive_url"],
                intro=intro, photos=photos)


def campaigns():
    offset = 0
    while True:
        result = get(f"campaigns?status=sent&count=500&offset={offset}&sort_field=send_time&sort_dir=DESC"
                     "&fields=total_items,campaigns.id,campaigns.status,campaigns.type,campaigns.settings.title,campaigns.settings.subject_line,"
                     "campaigns.send_time,campaigns.long_archive_url")
        batch = result["campaigns"]
        yield from batch
        offset += len(batch)
        if offset >= result["total_items"]:
            return
        if not batch:
            raise ValueError("Incomplete campaign listing")


def main():
    path = Path("issues.json")
    issues = {i["id"]: i for i in json.loads(path.read_text())}
    for c in campaigns():
        title = c["settings"]["title"]
        if c["id"] in issues or c["status"] != "sent" or c["type"] != "regular":
            continue
        if not re.fullmatch(r"(New Sunday email|General Newsletter)( \(copy [0-9]+\))*", title.strip()):
            continue
        if not re.fullmatch(r"[a-zA-Z0-9]{1,64}", c["id"]):
            raise ValueError("Invalid campaign identifier")
        issue = extract(c, get(f"campaigns/{c['id']}/content")["html"])
        validate_issue(issue, new=True)
        issues[c["id"]] = issue
    ordered = sorted(issues.values(), key=lambda i: i["send_time"], reverse=True)
    path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
