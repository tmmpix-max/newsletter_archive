"""Offline regression test for weekly imports."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sync
from validation import ACCOUNT


class ImportTest(unittest.TestCase):
    def test_original_only_and_repeatable(self):
        campaign = dict(id="abc", status="sent", type="regular", send_time="2020-12-20T09:00:00Z",
                        long_archive_url="https://mailchi.mp/example",
                        settings=dict(title="New Sunday email (copy 1)", subject_line="Winter"))
        resend = dict(campaign, id="def", settings=dict(title="Resend: New Sunday email"))
        html = """<div class="mceText">Introduction</div>
        <img src="https://mcusercontent.com/168bc742adb7b62908b6793d5/images/photo.jpg" width="560">
        <div class="mceText">Winter light</div>
        <div class="mceText">Copyright 2026<br>unsubscribe</div>"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "issues.json"
            path.write_text("[]")
            with patch.object(sync, "Path", return_value=path), \
                 patch.object(sync, "campaigns", return_value=[resend, dict(campaign, status="draft"), campaign]), \
                 patch.object(sync, "get", return_value={"html": html}) as request:
                sync.main()
                sync.main()
                request.assert_called_once_with("campaigns/abc/content")
            issue, = json.loads(path.read_text())
            self.assertEqual(issue["intro"], ["Introduction"])
            self.assertEqual(issue["photos"][0]["description"], ["Winter light"])

    def test_untrusted_sources(self):
        for value in ["http://mailchi.mp/example", "https://mailchi.mp.example.org/news",
                      "https://mailchi.mp/example?recipient=friend"]:
            self.assertFalse(sync.allowed_url(value))
        for value in ["https://mcusercontent.com/other/images/photo.jpg",
                      "https://example.org/photo.jpg"]:
            self.assertFalse(sync.allowed_url(value, photo=True))

    def test_incomplete_import_leaves_archive_intact(self):
        campaign = dict(id="abc", status="sent", type="regular", send_time="2020-12-20T09:00:00Z",
                        long_archive_url="https://mailchi.mp/example",
                        settings=dict(title="New Sunday email", subject_line="Winter"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "issues.json"
            path.write_text("[]")
            with patch.object(sync, "Path", return_value=path), \
                 patch.object(sync, "campaigns", return_value=[campaign]), \
                 patch.object(sync, "get", return_value={"html": "<p>Unexpected template</p>"}):
                with self.assertRaises(ValueError):
                    sync.main()
            self.assertEqual(path.read_text(), "[]")


class NewsletterTest(unittest.TestCase):
    def test_classic_header_and_shared_caption(self):
        base = f"https://mcusercontent.com/{ACCOUNT}/images/"
        html = f"""<table><tr>
        <td id="templateHeader" style="background:#333 url(&quot;{base}upper.jpg&quot;)"></td>
        <td class="mcnTextContent">THIS WEEK'S IMAGES</td>
        <td><img width="524" src="{base}lower.jpg"></td>
        <td class="mcnTextContent">Harbor (above) Temple (below)</td>
        </tr></table>"""
        self.assertEqual(self.parse(html)["photos"], [
            dict(url=base+"upper.jpg", description=["Harbor (above) Temple (below)"]),
            dict(url=base+"lower.jpg", description=[]),
        ])
        single = html.replace("IMAGES", "IMAGE").replace("Harbor (above) Temple (below)", "Temple")
        self.assertEqual(len(self.parse(single)["photos"]), 1)
        with self.assertRaises(ValueError):
            self.parse(html.replace(base+"upper.jpg", "https://example.org/banner.jpg"))

    def test_text_between_inline_photos(self):
        base = f"https://mcusercontent.com/{ACCOUNT}/images/"
        issue = self.parse(f"""
        <div class="mceText"><h1>Now Available Archive</h1><h1>of prior issues</h1></div>
        <div class="mceText">Introduction</div>
        <img width="600" src="{base}first.jpg">
        <div class="mceText">Shared caption</div>
        <img width="600" src="{base}second.jpg">""")
        self.assertEqual(issue["intro"], ["Now Available Archive of prior issues", "Introduction"])
        self.assertEqual([p["description"] for p in issue["photos"]], [["Shared caption"], []])

    def parse(self, html):
        return sync.extract(dict(id="test", settings=dict(subject_line="Test"),
                            send_time="2021-06-27", long_archive_url=""), html)
