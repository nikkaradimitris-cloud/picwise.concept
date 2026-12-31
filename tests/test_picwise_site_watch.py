"""The site's own watch on its server (owner, 2026-12-28: «Όταν πέσει το site δεν θα με ρωτήσεις να το ανεβάσεις θα λύσεις
το πρόβλημα αμέσως»): `deployment/server/watch_site.py`, its timer, its place in a deployment and its line of the health look.

No service is touched and nothing is asked of the network: every command is a stub.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "deployment" / "server"
if str(SERVER) not in sys.path:
    sys.path.insert(0, str(SERVER))

import print_health  # noqa: E402
import watch_site  # noqa: E402

MINUTE = 60


def _looks(*answers: tuple[bool, bool], every: float = MINUTE, state: dict | None = None, start: float = 1_000_000.0):
    """What each look starts again, one look every `every` seconds, and the state after the last."""
    held, found = dict(state or {}), []
    for place, (site, door) in enumerate(answers):
        held, again = watch_site.decide(held, site, door, start + place * every)
        found.append(again)
    return found, held


UP, SITE_DOWN, DOOR_DOWN = (True, True), (False, False), (True, False)


class DecideTests(unittest.TestCase):
    def test_a_site_that_answers_is_left_alone(self) -> None:
        found, state = _looks(*[UP] * 10)
        self.assertEqual(found, [None] * 10)
        self.assertIsNone(state["down_since"])

    def test_two_misses_are_a_slow_moment(self) -> None:
        self.assertEqual(_looks(SITE_DOWN, SITE_DOWN, UP, SITE_DOWN, SITE_DOWN, UP)[0], [None] * 6)

    def test_three_misses_in_a_row_start_the_site(self) -> None:
        self.assertEqual(_looks(SITE_DOWN, SITE_DOWN, SITE_DOWN)[0], [None, None, "site"])

    def test_the_door_is_judged_only_while_the_site_answers(self) -> None:
        self.assertEqual(_looks(DOOR_DOWN, DOOR_DOWN, DOOR_DOWN)[0], [None, None, "door"])
        # The door cannot answer for a site that is down: the site is what is started.
        self.assertEqual(_looks(SITE_DOWN, SITE_DOWN, SITE_DOWN)[0][-1], "site")
        self.assertEqual(_looks(DOOR_DOWN, DOOR_DOWN, SITE_DOWN)[0], [None, None, None])

    def test_a_start_is_left_ten_minutes(self) -> None:
        found, _state = _looks(*[SITE_DOWN] * 14)
        self.assertEqual([place for place, again in enumerate(found) if again], [2, 12])

    def test_three_starts_an_hour_and_no_more(self) -> None:
        found, _state = _looks(*[SITE_DOWN] * 61)
        self.assertEqual([place for place, again in enumerate(found) if again], [2, 12, 22])
        # An hour after the first, one more is tried.
        found, _state = _looks(*[SITE_DOWN] * 64)
        self.assertEqual([place for place, again in enumerate(found) if again], [2, 12, 22, 62])

    def test_a_state_it_cannot_read_is_a_first_look(self) -> None:
        self.assertEqual(watch_site.decide({}, False, False, 5.0)[1], None)
        self.assertEqual(watch_site.decide({"site": None, "door": None, "starts": None}, False, False, 5.0)[0]["site"], 1)


class LookTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state, self.starts = Path(folder.name) / "run" / "state.json", Path(folder.name) / "watch" / "starts.jsonl"
        self.now, self.asked = 1_700_000_000.0, []
        self.site = self.door = self.enabled = True

    def _run(self, command: list[str], seconds: int) -> bool:
        self.asked.append(command)
        if command[:2] == ["systemctl", "is-enabled"]:
            return self.enabled
        if command[0] == "curl":
            return self.door if "--resolve" in command else self.site
        return True

    def _look(self) -> str | None:
        self.now += MINUTE
        return watch_site.look(state_file=self.state, starts_file=self.starts, run=self._run, clock=lambda: self.now)

    def test_a_silent_site_is_started_and_told(self) -> None:
        self._look()
        self.site = self.door = False
        self.assertEqual([self._look() for _ in range(3)], [None, None, "site"])
        self.assertIn(["systemctl", "restart", "picwise-web.service"], self.asked)
        self.assertNotIn(["systemctl", "restart", "caddy.service"], self.asked)
        self.site = self.door = True
        self.assertIsNone(self._look())
        self.assertIsNone(self._look())
        started, up = [json.loads(line) for line in self.starts.read_text(encoding="utf-8").splitlines()]
        self.assertEqual((started["started"], started["well"]), ("site", True))
        self.assertEqual((up["up"], up["minutes"]), (True, 3.0))

    def test_a_stopped_door_is_started_alone(self) -> None:
        self.door = False
        self.assertEqual([self._look() for _ in range(3)], [None, None, "door"])
        self.assertIn(["systemctl", "restart", "caddy.service"], self.asked)
        self.assertNotIn(["systemctl", "restart", "picwise-web.service"], self.asked)

    def test_a_site_taken_down_on_purpose_is_left_down(self) -> None:
        self.enabled = self.site = self.door = False
        self.assertEqual([self._look() for _ in range(5)], [None] * 5)
        self.assertFalse(self.state.exists())
        self.assertFalse(any(command[0] == "curl" for command in self.asked))

    def test_a_good_day_writes_no_line(self) -> None:
        for _ in range(5):
            self._look()
        self.assertFalse(self.starts.exists())
        self.assertEqual(json.loads(self.state.read_text(encoding="utf-8"))["at"], self.now)

    def test_it_opens_the_health_page_alone(self) -> None:
        self._look()
        opened = [part for command in self.asked for part in command if part.startswith("http")]
        self.assertEqual(set(opened), {"http://127.0.0.1:8016/health", f"https://{watch_site.DOMAIN}/health"})


class HealthLineTests(unittest.TestCase):
    NOW = datetime(2026, 12, 29, 6, 0, tzinfo=timezone.utc)

    def _said(self, state: dict | None, *starts: dict) -> print_health.Health:
        with tempfile.TemporaryDirectory() as folder:
            held, lines = Path(folder) / "state.json", Path(folder) / "starts.jsonl"
            if state is not None:
                held.write_text(json.dumps(state), encoding="utf-8")
            if starts:
                lines.write_text("".join(json.dumps(line) + "\n" for line in starts) + "not json\n", encoding="utf-8")
            check = print_health.Health(self.NOW)
            print_health.look_at_watch(check, held, lines)
        return check

    def _at(self, **ago: float) -> str:
        return (self.NOW - timedelta(**ago)).isoformat(timespec="seconds")

    def test_a_quiet_day(self) -> None:
        check = self._said({"at": self.NOW.timestamp() - 40})
        self.assertEqual(check.lines, ["the site's watch: last look 1 min ago; nothing started again in 26 h"])
        self.assertEqual(check.over, [])

    def test_a_release_without_it(self) -> None:
        check = self._said(None)
        self.assertEqual((check.lines, check.over), (["the site's watch: not running on this release"], []))

    def test_a_start_is_told_for_a_day(self) -> None:
        check = self._said(
            {"at": self.NOW.timestamp()},
            {"at": self._at(hours=40), "started": "site", "well": True},
            {"at": self._at(hours=3), "started": "site", "well": True},
            {"at": self._at(hours=2, minutes=58), "up": True, "minutes": 4.0},
        )
        self.assertEqual(
            check.lines,
            ["the site's watch: last look 0 min ago; 03:00 UTC the site started again; 03:02 UTC it answered again, after 4.0 minutes"],
        )
        self.assertEqual(check.over, ["the site did not answer and its watch started it again"])

    def test_a_watch_that_stopped_looking(self) -> None:
        self.assertEqual(self._said({"at": self.NOW.timestamp() - 1200}).over, ["the site's watch does not look"])


class DeploymentTests(unittest.TestCase):
    deploy = (SERVER / "deploy.sh").read_text(encoding="utf-8")

    def test_its_units_go_in_and_come_back_with_a_release(self) -> None:
        self.assertIn("for unit in picwise-watch.service picwise-watch.timer; do", self.deploy)
        units = re.search(r'UNITS="([^"]*)"', self.deploy).group(1).split()
        self.assertIn("picwise-watch.service", units)
        self.assertIn("picwise-watch.timer", units)

    def test_it_starts_once_the_release_answers(self) -> None:
        answered = self.deploy.index('curl -fsS -m 5 "$HEALTH_URL"')
        self.assertGreater(self.deploy.index("systemctl enable --now picwise-watch.timer"), answered)

    def test_the_timer_runs_the_file_of_the_release_in_place(self) -> None:
        service = (SERVER / "picwise-watch.service").read_text(encoding="utf-8")
        self.assertIn("ExecStart=/usr/bin/python3 -I /srv/picwise/current/deployment/server/watch_site.py", service)
        self.assertIn("ConditionPathExists=/srv/picwise/current/deployment/server/watch_site.py", service)
        self.assertIn("RuntimeDirectoryPreserve=yes", service)
        self.assertIn("OnUnitInactiveSec=1min", (SERVER / "picwise-watch.timer").read_text(encoding="utf-8"))
        # The port and the domain are the deployment's own.
        self.assertIn(watch_site.SITE[-1], self.deploy)
        # Alone, or among the names the front door opens (`test_picwise_site_address`).
        self.assertRegex((ROOT / "deployment" / "web" / "Caddyfile").read_text(encoding="utf-8"), rf"(?m)^(?:\S+, )*{re.escape(watch_site.DOMAIN)}(?:, \S+)* \{{$")


if __name__ == "__main__":
    unittest.main()
