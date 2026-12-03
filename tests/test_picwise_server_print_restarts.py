"""Why the site started again with no deployment, printed from the server's journal by a
read-only workflow (`deployment/server/print_restarts.py`, `.github/workflows/server-look-restarts.yml`).

Pinned here: of a window's journal, only systemd's lines about PicWise's units and the whole
system, the site's own lines of its start and stop, the updaters' and the kernel's about
memory are printed, never a request; the package manager's runs name the packages without
their versions; and nothing secret reaches the public log: every value of the server's
environment files, every link, every long token and the server's own names are masked.

Every value here is invented: `.invalid` links, fictional keys and names.
"""
from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deployment" / "server"))

import print_restarts as restarts  # noqa: E402

KEY = "f00dfeedcafe1234f00dfeedcafe1234"
ENV_TEXT = f"AWIN_FEED_URL='https://feeds.example.invalid/datafeed/apikey/{KEY}/fid/1'\nAWIN_API_TOKEN=tok-0123456789ab\n"

WINDOW = """2026-12-02T06:04:58+00:00 host-a systemd[1]: Starting apt-daily-upgrade.service - Daily apt upgrade and clean activities...
2026-12-02T06:05:01+00:00 host-a needrestart[901]: Restarting services...
2026-12-02T06:05:02+00:00 host-a systemd[1]: Stopping picwise-web.service - PicWise web...
2026-12-02T06:05:02+00:00 host-a gunicorn[700]: [2026-12-02 06:05:02 +0000] [700] [INFO] Handling signal: term
2026-12-02T06:05:03+00:00 host-a gunicorn[700]: 10.0.0.9 - - "GET /search?q=private+words HTTP/1.1" 200
2026-12-02T06:05:05+00:00 host-a systemd[1]: picwise-web.service: Deactivated successfully.
2026-12-02T06:05:06+00:00 host-a systemd[1]: Started picwise-web.service - PicWise web.
2026-12-02T06:05:06+00:00 host-a systemd[1]: Started picwise-checks@3.service - PicWise: a checks' bot.
2026-12-02T06:05:07+00:00 host-a systemd[1]: Started snapd.service - Snap Daemon.
2026-12-02T06:05:08+00:00 host-a kernel: picwise invoked oom-killer: gfp_mask=0x140cca
2026-12-02T06:05:09+00:00 host-a python3[800]: fetch https://shop.invalid/p/1?token=abc for host-a
"""
HISTORY = """Start-Date: 2026-11-20  06:10:01
Commandline: /usr/bin/unattended-upgrade
Upgrade: curl:amd64 (8.5.0-2ubuntu10.4, 8.5.0-2ubuntu10.5)
End-Date: 2026-11-20  06:10:09

Start-Date: 2026-12-02  06:04:59
Commandline: /usr/bin/unattended-upgrade
Requested-By: ubuntu (1000)
Upgrade: python3.12:amd64 (3.12.3-1ubuntu0.8, 3.12.3-1ubuntu0.9), libpython3.12-stdlib:amd64 (3.12.3-1ubuntu0.8, 3.12.3-1ubuntu0.9)
Install: linux-image-6.8.0-90-generic:amd64 (6.8.0-90.91, automatic)
End-Date: 2026-12-02  06:05:12
"""
UPGRADES = """2026-11-20 06:10:01,100 INFO Starting unattended upgrades script
2026-12-02 06:04:59,100 INFO Starting unattended upgrades script
2026-12-02 06:05:00,200 INFO Packages that will be upgraded: libpython3.12-stdlib python3.12
2026-12-02 06:05:12,300 INFO All upgrades installed
2026-12-02 06:05:12,400 WARNING Found /var/run/reboot-required, rebooting
"""


def _runner(command):
    command = list(command)
    names = {("hostname",): "host-a\n", ("hostname", "-f"): "host-a.example.invalid\n", ("hostname", "-I"): "203.0.113.7 \n"}
    if tuple(command) in names:
        return names[tuple(command)]
    if command[:2] == ["systemctl", "show"]:
        return "ActiveEnterTimestamp=Wed 2026-12-02 06:05:06 UTC\nNRestarts=0\nResult=success\n"
    if command[:2] == ["journalctl", "--list-boots"]:
        return f" -1 {KEY} Mon 2026-11-24 10:00:00 UTC Wed 2026-11-25 09:40:00 UTC\n  0 {KEY[::-1]} Wed 2026-11-25 09:41:00 UTC\n"
    if command[:1] == ["uptime"]:
        return "2026-11-25 09:41:00\n"
    if command[:2] == ["journalctl", "-t"]:
        return "2026-12-02T06:05:01+00:00 host-a needrestart[901]: Restarting services...\n"
    if command[:1] == ["journalctl"]:
        return WINDOW if "2026-12-02 05:55:00" in command else ""
    return ""


def _reader(path):
    name = path.name
    if name == "picwise.env":
        return ENV_TEXT
    if name == "history.log":
        return HISTORY
    if name == "unattended-upgrades.log":
        return UPGRADES
    return ""


class PrintRestartsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = restarts.main(["--since", "2026-11-26 00:00:00", "--window", "2026-12-02 05:55:00",
                                        "2026-12-02 06:15:00"], runner=_runner, reader=_reader)
        cls.printed = out.getvalue()

    def test_it_ends_well(self) -> None:
        self.assertEqual(self.status, 0)

    def test_the_window_keeps_what_tells_a_restart(self) -> None:
        for kept in ("Starting apt-daily-upgrade.service", "needrestart[901]: Restarting services",
                     "Stopping picwise-web.service", "Handling signal: term", "picwise-web.service: Deactivated successfully",
                     "Started picwise-web.service", "Started picwise-checks@3.service", "invoked oom-killer"):
            self.assertIn(kept, self.printed)

    def test_never_a_request_nor_another_service(self) -> None:
        self.assertNotIn("GET /search", self.printed)
        self.assertNotIn("private", self.printed)
        self.assertNotIn("snapd", self.printed)
        self.assertNotIn("fetch", self.printed)

    def test_the_packages_by_name_only(self) -> None:
        self.assertIn("Upgrade: python3.12, libpython3.12-stdlib", self.printed)
        self.assertIn("Install: linux-image-6.8.0-90-generic", self.printed)
        self.assertNotIn("3.12.3-1ubuntu0.9", self.printed)
        self.assertNotIn("curl", self.printed)  # a run before the day asked from

    def test_the_updaters_own_lines(self) -> None:
        self.assertIn("Packages that will be upgraded: libpython3.12-stdlib python3.12", self.printed)
        self.assertIn("Found /var/run/reboot-required, rebooting", self.printed)
        self.assertNotIn("2026-11-20 06:10:01,100", self.printed)

    def test_nothing_secret_or_of_the_server_is_printed(self) -> None:
        for hidden in (KEY, KEY[::-1], "tok-0123456789ab", "host-a", "203.0.113.7", "https://", "shop.invalid"):
            self.assertNotIn(hidden, self.printed)
        self.assertIn("<token>", self.printed)

    def test_a_package_line_and_a_line_worth_printing(self) -> None:
        self.assertEqual(restarts.package_names("Remove: snapd:amd64 (2.66)"), "Remove: snapd")
        self.assertTrue(restarts.worth_a_line("2026-12-03T03:05:30+00:00 h systemd[1]: Reloading finished in 300 ms."))
        self.assertFalse(restarts.worth_a_line("2026-12-03T03:05:30+00:00 h systemd[1]: Started fwupd.service."))


if __name__ == "__main__":
    unittest.main()
