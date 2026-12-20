"""Exercise the layout guard without creating anything in the real mod."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import check


class RootLayoutTests(unittest.TestCase):
    def test_loose_artifacts_only(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(check, "ROOT", Path(tmp)):
            root = Path(tmp)
            (root / "agent_tools").mkdir()
            for name in ("descriptor.mod", "thumbnail.png", "AGENTS.md", "agent_tools/check.py"):
                (root / name).touch()
            report = check.Report()
            check.check_root_layout(report)
            self.assertEqual(report.new, [])
            for name in ("one_off.py", "report.CSV", "errors.txt"):
                (root / name).touch()
            check.check_root_layout(report)
            self.assertEqual(len(report.new), 3)
