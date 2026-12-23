"""Offline regression test for weekly imports."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sync


class ImportTest(unittest.TestCase):
    def test_original_only_and_repeatable(self):
        campaign = dict(id="abc", send_time="2026-12-20T09:00:00Z",
                        long_archive_url="https://mailchi.mp/example",
                        settings=dict(title="New Sunday email (copy 1)", subject_line="Winter"))
        resend = dict(campaign, id="def", settings=dict(title="Resend: New Sunday email"))
        html = """<div class="mceText">Introduction</div>
        <img src="https://mcusercontent.com/photo.jpg" width="560">
        <div class="mceText">Winter light</div>
        <div class="mceText">Copyright 2026<br>unsubscribe</div>"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "issues.json"
            path.write_text("[]")
            with patch.object(sync, "Path", return_value=path), \
                 patch.object(sync, "campaigns", return_value=[resend, campaign]), \
                 patch.object(sync, "get", return_value={"html": html}) as request:
                sync.main()
                sync.main()
                request.assert_called_once_with("campaigns/abc/content")
            issue, = json.loads(path.read_text())
            self.assertEqual(issue["intro"], ["Introduction"])
            self.assertEqual(issue["photos"][0]["description"], ["Winter light"])
