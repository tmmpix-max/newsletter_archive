"""Public archive policy shared by the Mailchimp importer and Pages build."""
from datetime import datetime, timezone
import re
from urllib.parse import urlsplit

ACCOUNT = "168bc742adb7b62908b6793d5"
IMAGE_HOSTS = ("mcusercontent.com", "dim.mcusercontent.com", "gallery.mailchimp.com")


def allowed_url(value, *, photo=False):
    if not isinstance(value, str) or len(value) > 2048 or re.search(r"[\s\\\x00-\x1f]", value):
        return False
    try:
        url = urlsplit(value)
    except ValueError:
        return False
    if url.scheme != "https" or not url.path.strip("/") or url.fragment:
        return False
    if not photo:
        return url.netloc == "mailchi.mp" and not url.query
    prefix = "/cs/" if url.netloc == "dim.mcusercontent.com" else "/"
    return (url.netloc in IMAGE_HOSTS and url.path.startswith(prefix + ACCOUNT + "/")
            and ".." not in url.path and "%" not in url.path)


def validate_issue(issue, *, new=False):
    if not re.fullmatch(r"[a-zA-Z0-9]{1,64}", issue["id"]):
        raise ValueError("Invalid issue identifier")
    sent = datetime.fromisoformat(issue["send_time"])
    if sent.utcoffset() is None or (new and sent > datetime.now(timezone.utc)):
        raise ValueError("Invalid send time")
    if not allowed_url(issue["url"]):
        raise ValueError("Expected public Mailchimp archive link")
    if not isinstance(issue["photos"], list) or not issue["photos"]:
        raise ValueError("Missing photographs")
    if new and not issue["intro"]:
        raise ValueError("Missing introduction")
    blocks = [issue["intro"]]
    for photo in issue["photos"]:
        if not allowed_url(photo["url"], photo=True):
            raise ValueError("Unexpected photograph source")
        blocks.append(photo["description"])
    if any(not isinstance(block, list) for block in blocks):
        raise ValueError("Expected paragraph lists")
    lines = [issue["subject"]] + [line for block in blocks for line in block]
    for line in lines:
        if not isinstance(line, str) or not line.strip() or "*|" in line or "@" in line:
            raise ValueError("Invalid or personalized newsletter text")
    if new and (len(issue["photos"]) > 20 or sum(map(len, lines)) > 100000):
        raise ValueError("Unexpected newsletter size")
