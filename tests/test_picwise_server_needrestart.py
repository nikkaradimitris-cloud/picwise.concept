"""The server's security updates do not restart the checks' bots in the middle of their day (the
owner's «Ναι και στα τρία», 2026-12-03; `deployment/server/needrestart-picwise.conf`).

Pinned here: the setting's rule leaves the eight bots (and the single bot's unit) to their next
start and no other PicWise unit; the base setup writes the same text on a new server; the
workflow that puts it on the server writes that file only when needrestart reads its folder,
puts it in place only when the server's copy is the same, and checks it after.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / "deployment" / "server" / "needrestart-picwise.conf"
BASE = ROOT / "deployment" / "server" / "base_setup.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "server-needrestart.yml"


def _rules(text: str) -> list[tuple[str, str]]:
    """The setting's override rules: (the regular expression, its value)."""
    return re.findall(r"^\$nrconf\{override_rc\}\{qr\((.*)\)\} = (\d+);$", text, re.MULTILINE)


class NeedrestartSettingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = CONF.read_text(encoding="utf-8")

    def test_one_rule_that_leaves_a_unit_to_its_next_start(self) -> None:
        rules = _rules(self.text)
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0][1], "0")
        # Every other line is a comment.
        self.assertTrue(all(line.startswith("#") or line.startswith("$nrconf") for line in self.text.splitlines()))

    def test_the_bots_and_only_them(self) -> None:
        rule = re.compile(_rules(self.text)[0][0])
        for unit in [f"picwise-checks@{number}.service" for number in range(1, 9)] + ["picwise-checks.service"]:
            self.assertTrue(rule.search(unit), unit)
        for unit in ("picwise-web.service", "picwise-assist.service", "picwise-families.service", "picwise-prepare.service",
                     "picwise-meter.service", "picwise-checks-record.service", "picwise-checks.timer",
                     "picwise-checks@1.timer", "ssh.service"):
            self.assertIsNone(rule.search(unit), unit)

    def test_the_base_setup_writes_the_same_text(self) -> None:
        base = BASE.read_text(encoding="utf-8")
        written = re.search(r"cat > /etc/needrestart/conf\.d/50-picwise\.conf <<'EOF'\n(.*?)\nEOF\n", base, re.DOTALL)
        self.assertIsNotNone(written)
        self.assertEqual(written.group(1) + "\n", self.text)

    def test_the_workflow_writes_it_with_care_and_checks_it(self) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('sudo grep -q "/etc/needrestart/conf.d" /etc/needrestart/needrestart.conf', workflow)
        self.assertIn("< deployment/server/needrestart-picwise.conf", workflow)
        self.assertIn('if [ "$ours" != "$theirs" ]; then', workflow)
        self.assertIn("/etc/needrestart/conf.d/50-picwise.conf.part /etc/needrestart/conf.d/50-picwise.conf", workflow)
        self.assertIn("do '/etc/needrestart/needrestart.conf';", workflow)
        self.assertIn("group: server-setup", workflow)


if __name__ == "__main__":
    unittest.main()
