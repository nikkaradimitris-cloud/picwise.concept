"""A deployment never leaves the site without products (owner, 2026-11-20, of three remedies
put to them after the day's two deployments whose preparations were killed for memory:
«κάνε μόνο το ένα»).

On 2026-11-20 a deployment's preparation was killed, and the deployment then restarted the
site with code that refuses the prepared file in place (a file is read only by the code
that wrote it, `prepared_catalogue.code_fingerprint`): no product for 80 minutes.
`deploy.sh` now asks, after the preparation and before the site is restarted, whether the
new release can read the catalogue in place (`deployment/server/prepared_state.py`, which
reads the file's first fields without loading the catalogue). If not, the site stays on the
release it runs, not restarted, with that release's units, and the deployment fails.
Pinned here: the state of real prepared files and of broken ones, as the site's own check
names them; and the deployment's step itself, run in bash with its services stubbed, both
ways.

Then (owner, the same day: «ότι αφορά τον κατάλογο okay από ποια αλλαγή δεν αφορά τον
κατάλογο γιατί πρέπει να περιμένουμε μισή ώρα?»): a deployment prepares the catalogue
again only when the change concerns it: the new release would not read the file in place,
the preparation's own script or service changed, or the file is a day old or more. Pinned
too, by running that step in bash, each way.

Every product here is local test data (`.invalid` links).
"""
from __future__ import annotations

import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT / "src", ROOT / "deployment" / "server"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import prepared_state  # noqa: E402
import test_picwise_prepared_catalogue as prepared_tests  # noqa: E402
from picwise_providers import prepared_catalogue  # noqa: E402

DEPLOY = ROOT / "deployment" / "server" / "deploy.sh"


def _write(path: Path, payload: dict) -> None:
    path.write_bytes(gzip.compress(json.dumps(payload, ensure_ascii=True).encode("ascii")))


def _payload(**change) -> dict:
    payload = {
        "format": prepared_catalogue._FORMAT,
        "version": prepared_catalogue._VERSION,
        "code": prepared_catalogue.code_fingerprint(),
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "feed_status": {"code": "not the file's own"},
        "products": [],
    }
    payload.update(change)
    return payload


class RealFileTests(prepared_tests._PreparedMixin, unittest.TestCase):
    def test_a_file_this_code_wrote_is_fresh_as_the_site_reads_it(self) -> None:
        self._write_feed(prepared_tests._feed_rows())
        self._prepare()
        state, prepared_at = prepared_state.state_of(self.prepared_path)
        self.assertEqual(state, "fresh")
        self.assertEqual(prepared_catalogue.check_prepared_catalogue(self.prepared_path).state, "fresh")
        self.assertTrue(prepared_at)

    def test_a_file_cut_short_is_unreadable(self) -> None:
        self._write_feed(prepared_tests._feed_rows())
        self._prepare()
        data = self.prepared_path.read_bytes()
        self.prepared_path.write_bytes(data[: len(data) // 2])
        self.assertEqual(prepared_state.state_of(self.prepared_path), ("unreadable", ""))
        self.assertEqual(prepared_catalogue.check_prepared_catalogue(self.prepared_path).state, "unreadable")


class StateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.path = self.folder / "catalogue.json.gz"

    def test_each_state_as_the_site_names_it(self) -> None:
        cases = {
            "fresh": _payload(),
            "other_code": _payload(code="0" * 64),
            "too_old": _payload(prepared_at=(datetime.now(timezone.utc) - timedelta(hours=31)).isoformat()),
            "other_format": _payload(version=prepared_catalogue._VERSION + 1),
        }
        for expected, payload in cases.items():
            with self.subTest(expected):
                _write(self.path, payload)
                self.assertEqual(prepared_state.state_of(self.path)[0], expected)
                if expected != "fresh":
                    # Decided by the site before it reads the catalogue itself; "fresh" is
                    # compared on a file the real writer wrote (RealFileTests), since this
                    # one carries no catalogue.
                    self.assertEqual(prepared_catalogue.check_prepared_catalogue(self.path).state, expected)

    def test_only_the_files_own_first_fields_are_read(self) -> None:
        # A "code" inside a later object is not the file's: the file has none of its own.
        payload = _payload()
        del payload["code"]
        payload["feed_status"] = {"code": prepared_catalogue.code_fingerprint()}
        _write(self.path, payload)
        self.assertEqual(prepared_state.state_of(self.path)[0], "other_code")

    def test_no_file_or_not_a_gzip_file(self) -> None:
        self.assertEqual(prepared_state.state_of(self.path), ("missing", ""))
        self.path.write_bytes(b"not a gzip file")
        self.assertEqual(prepared_state.state_of(self.path), ("unreadable", ""))

    def test_the_command_prints_the_state_and_the_time(self) -> None:
        when = datetime.now(timezone.utc).isoformat()
        _write(self.path, _payload(prepared_at=when))
        done = subprocess.run(
            [sys.executable, str(ROOT / "deployment" / "server" / "prepared_state.py"), str(self.path)],
            capture_output=True, text=True, check=False, cwd=str(self.folder),
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), f"fresh {when}")
        wrong = subprocess.run(
            [sys.executable, str(ROOT / "deployment" / "server" / "prepared_state.py")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(wrong.returncode, 2)

    def test_within_hours_a_day_old_file_is_too_old_for_a_deployment(self) -> None:
        when = datetime.now(timezone.utc) - timedelta(hours=25)
        _write(self.path, _payload(prepared_at=when.isoformat()))
        self.assertEqual(prepared_state.state_of(self.path)[0], "fresh")  # the site still reads it
        self.assertEqual(prepared_state.state_of(self.path, within_hours=24)[0], "too_old")
        self.assertEqual(prepared_state.state_of(self.path, within_hours=26)[0], "fresh")
        done = subprocess.run(
            [sys.executable, str(ROOT / "deployment" / "server" / "prepared_state.py"), "--within-hours", "24",
             str(self.path)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.startswith("too_old "))


class DeployStepTests(unittest.TestCase):
    """The deployment's step, cut from deploy.sh and run in bash: `python3`, `install` and
    `systemctl` are stubbed; the release folders and the `current` link are real."""

    def setUp(self) -> None:
        text = DEPLOY.read_text(encoding="utf-8")
        start = text.index('echo "== the catalogue in place, as this release reads it"')
        end = text.index("systemctl enable --now picwise-prepare.timer", start)
        self.step = text[start:end]
        self.app = Path(tempfile.mkdtemp()) / "app"
        for release in ("old", "new"):
            (self.app / "releases" / release / "deployment" / "server").mkdir(parents=True)
        (self.app / "releases" / "old" / "deployment" / "server" / "picwise-web.service").write_text("old unit\n")
        os.symlink("releases/new", self.app / "current")
        self.log = self.app / "calls.log"

    def _run(self, state: str, previous: str = "releases/old") -> subprocess.CompletedProcess:
        script = "\n".join(
            [
                "set -euo pipefail",
                f"APP='{self.app}'",
                'RELEASE="$APP/releases/new"',
                'SHARED="$APP/shared"',
                f"PREVIOUS='{previous}'",
                f"python3() {{ echo '{state}'; }}",
                f"install() {{ echo \"install $*\" >> '{self.log}'; }}",
                f"systemctl() {{ echo \"systemctl $*\" >> '{self.log}'; }}",
                self.step,
                'echo "this release went in"',
            ]
        )
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)

    def _current(self) -> str:
        return os.readlink(self.app / "current")

    def _calls(self) -> str:
        return self.log.read_text() if self.log.exists() else ""

    def test_a_release_that_reads_the_catalogue_goes_in(self) -> None:
        done = self._run("fresh 2026-11-20T10:19:40+00:00")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("this release went in", done.stdout)
        self.assertEqual(self._current(), "releases/new")
        self.assertEqual(self._calls(), "")

    def test_a_release_that_cannot_read_it_leaves_the_site_on_the_one_it_runs(self) -> None:
        for state in ("other_code 2026-11-20T04:33:55+00:00", "too_old", "unreadable", "missing", ""):
            with self.subTest(state):
                os.remove(self.app / "current")
                os.symlink("releases/new", self.app / "current")
                done = self._run(state)
                self.assertEqual(done.returncode, 1)
                self.assertNotIn("this release went in", done.stdout)
                self.assertIn("the site stays on releases/old, not restarted", done.stderr)
                self.assertEqual(self._current(), "releases/old")
                calls = self._calls()
                self.assertIn(f"install -m 644 {self.app}/releases/old/deployment/server/picwise-web.service", calls)
                # A unit the old release has not is left as it is.
                self.assertNotIn("picwise-prepare.timer", calls)
                self.assertEqual(calls.count("install -m 644"), 1)
                self.assertIn("systemctl daemon-reload", calls)
                self.assertNotIn("restart", calls)
                self.log.unlink()

    def test_with_no_release_before_it_the_release_goes_in(self) -> None:
        done = self._run("missing", previous="")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("no release before this one to stay on", done.stdout)
        self.assertEqual(self._current(), "releases/new")

    def test_the_step_puts_back_every_unit_the_services_step_installs(self) -> None:
        text = DEPLOY.read_text(encoding="utf-8")
        services = text[text.index('echo "== services"'):text.index("systemctl daemon-reload")]
        installed = set(re.findall(r"picwise-[a-z@-]+\.(?:service|timer)", services))
        put_back = set(re.findall(r"picwise-[a-z@-]+\.(?:service|timer)", self.step.split("UNITS=", 1)[1].split('"')[1]))
        # 13, the checks' service and timer (2026-11-21, docs/PICWISE_CHECKS_RULES.md), the
        # AI's category of the products not asked yet (22/11, the checks' rules 5.5), and the
        # AI's answer to "is it the kind itself" and the quality meter (22/11,
        # docs/PICWISE_KIND_ITSELF_RULES.md 8.2 and 9); the checks' clones and their night's
        # recording (25/11, the checks' rules 22); the site's own watch (28/12, watch_site.py).
        self.assertEqual(len(installed), 27)
        self.assertEqual(put_back, installed)

    def test_the_step_comes_after_the_preparation_and_before_the_site_restarts(self) -> None:
        text = DEPLOY.read_text(encoding="utf-8")
        prepare = text.index("systemctl start picwise-prepare.service")
        step = text.index('echo "== the catalogue in place, as this release reads it"')
        restart = text.index("systemctl restart picwise-web.service")
        offers = text.index("systemctl start picwise-offers.service")
        self.assertLess(prepare, step)
        self.assertLess(step, offers)
        self.assertLess(step, restart)
        self.assertIn('prepared_state.py" "$SHARED/prepared/catalogue.json.gz"', text)


class PrepareOnlyWhenNeededTests(unittest.TestCase):
    """The deployment's preparation step, cut from deploy.sh and run in bash: `python3`,
    `systemctl` and `journalctl` are stubbed; the two releases' files are real."""

    def setUp(self) -> None:
        text = DEPLOY.read_text(encoding="utf-8")
        start = text.index('echo "== the catalogue, prepared as a Vercel build prepares it')
        end = text.index('echo "== the catalogue in place, as this release reads it"', start)
        self.step = text[start:end]
        self.app = Path(tempfile.mkdtemp()) / "app"
        for release in ("old", "new"):
            folder = self.app / "releases" / release
            (folder / "tools").mkdir(parents=True)
            (folder / "deployment" / "server").mkdir(parents=True)
            (folder / "tools" / "prepare_catalogue.py").write_text("the preparation\n")
            (folder / "deployment" / "server" / "picwise-prepare.service").write_text("[Service]\n")
            (folder / "deployment" / "bot").mkdir(parents=True)
            (folder / "deployment" / "bot" / "shop_checks_bot.py").write_text("the bot\n")
            (folder / "src" / "picwise_checks").mkdir(parents=True)
            (folder / "src" / "picwise_checks" / "ledger.py").write_text("the ledger\n")
            (folder / "data").mkdir(parents=True)
            (folder / "data" / "checks_clones.json").write_text('{"clones": 8, "bots": []}\n')
        self.log = self.app / "calls.log"

    def _run(self, state: str, previous: str = "releases/old") -> str:
        script = "\n".join(
            [
                "set -euo pipefail",
                f"APP='{self.app}'",
                'RELEASE="$APP/releases/new"',
                'SHARED="$APP/shared"',
                f"PREVIOUS='{previous}'",
                f"python3() {{ echo \"python3 $*\" >> '{self.log}'; echo '{state}'; }}",
                f"systemctl() {{ echo \"systemctl $*\" >> '{self.log}'; }}",
                f"journalctl() {{ echo \"journalctl $*\" >> '{self.log}'; }}",
                self.step,
            ]
        )
        done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def _prepared(self) -> bool:
        return "systemctl start picwise-prepare.service" in (self.log.read_text() if self.log.exists() else "")

    def test_a_change_that_does_not_concern_the_catalogue_is_not_prepared_again(self) -> None:
        said = self._run("fresh 2026-11-20T10:17:27+00:00")
        self.assertFalse(self._prepared())
        self.assertIn("not prepared again: the change does not concern the catalogue", said)
        calls = self.log.read_text()
        self.assertIn("prepared_state.py --within-hours 24", calls)
        self.assertIn("shared/prepared/catalogue.json.gz", calls)

    def test_a_change_of_the_rules_or_a_day_old_file_is_prepared_again(self) -> None:
        for state in ("other_code 2026-11-20T10:17:27+00:00", "too_old 2026-11-19T04:17:00+00:00", "missing",
                      "unreadable", ""):
            with self.subTest(state):
                self._run(state)
                self.assertTrue(self._prepared())
                self.log.unlink()

    def test_a_change_of_the_preparation_itself_is_prepared_again(self) -> None:
        for name in ("tools/prepare_catalogue.py", "deployment/server/picwise-prepare.service"):
            with self.subTest(name):
                changed = self.app / "releases" / "new" / name
                kept = changed.read_text()
                changed.write_text(kept + "changed\n")
                self._run("fresh 2026-11-20T10:17:27+00:00")
                self.assertTrue(self._prepared())
                changed.write_text(kept)
                self.log.unlink()

    def test_the_checks_round_is_started_again_only_when_the_bots_code_changed(self) -> None:
        # 24/11: a round running keeps the code it started with; the mend of a round ended by
        # an error must reach the round of the same day.
        said = self._run("fresh 2026-11-20T10:17:27+00:00")
        self.assertNotIn("systemctl stop picwise-checks.service", self.log.read_text())
        self.assertNotIn("the checks' bot changed", said)
        self.log.unlink()
        # And when the bots switched on changed (the checks' rules 23): a shop never asked by two.
        for name in ("deployment/bot/shop_checks_bot.py", "src/picwise_checks/ledger.py", "data/checks_clones.json"):
            with self.subTest(name):
                changed = self.app / "releases" / "new" / name
                kept = changed.read_text()
                changed.write_text(kept + "changed\n")
                said = self._run("fresh 2026-11-20T10:17:27+00:00")
                self.assertFalse(self._prepared())
                self.assertIn("systemctl stop picwise-checks.service", self.log.read_text())
                self.assertIn("the checks' bot changed: its round is started again on this release", said)
                changed.write_text(kept)
                self.log.unlink()

    def test_the_compiled_files_alone_do_not_start_the_round_again(self) -> None:
        # 6/12: each release's .pyc carry the time of its own commit (`git archive`, then
        # `compileall`), so they differ though the code is the same; the home page's deployment
        # of 5/12 started the bots again with no file of theirs changed.
        for release, stamp in (("old", b"\x00" * 8 + b"1127"), ("new", b"\x00" * 8 + b"1205")):
            for folder in ("src/picwise_checks", "deployment/bot"):
                compiled = self.app / "releases" / release / folder / "__pycache__"
                compiled.mkdir(parents=True, exist_ok=True)
                (compiled / "ledger.cpython-312.pyc").write_bytes(stamp)
        said = self._run("fresh 2026-11-20T10:17:27+00:00")
        self.assertFalse(self._prepared())
        self.assertNotIn("systemctl stop picwise-checks.service", self.log.read_text())
        self.assertNotIn("the checks' bot changed", said)
        self.log.unlink()
        # The code itself changed beside them: started again, as before.
        ledger = self.app / "releases" / "new" / "src" / "picwise_checks" / "ledger.py"
        ledger.write_text("the ledger\nchanged\n")
        said = self._run("fresh 2026-11-20T10:17:27+00:00")
        self.assertIn("systemctl stop picwise-checks.service", self.log.read_text())
        self.assertIn("the checks' bot changed: its round is started again on this release", said)

    def test_with_no_release_before_it_the_catalogue_is_prepared(self) -> None:
        self._run("fresh 2026-11-20T10:17:27+00:00", previous="")
        self.assertTrue(self._prepared())


class GoingBackTests(unittest.TestCase):
    """A release that goes back takes minutes (3 January 2027): the catalogue in place is kept when a release prepares its own over it, and the release
    before, put back, goes in with it. The steps are cut from deploy.sh and run in bash; `python3` reads a file whose word names the release that wrote it."""

    FILES = ("prepared/catalogue.json.gz", "prepared/price_notes.json.gz", "public/prepared.json")

    def setUp(self) -> None:
        text = DEPLOY.read_text(encoding="utf-8")
        self.step = text[text.index('echo "== the catalogue, prepared as a Vercel build prepares it'):text.index('echo "== the catalogue in place, as this release reads it"')]
        self.functions = self.step[self.step.index("KEPT=$SHARED/prepared/kept"):self.step.index("PREPARE=yes\n")]
        self.after = text[text.index('if [ "$PREPARE_AFTER" = yes ]; then\n  echo'):]
        self.after = self.after[: self.after.index("\nfi\n") + 4]
        self.unanswered = text[text.index('if [ "$healthy" != yes ]; then'):text.index('curl -fsS -m 5 "$HEALTH_URL"\necho\n')]
        self.app = Path(tempfile.mkdtemp()) / "app"
        for release in ("old", "new"):
            for name in ("tools/prepare_catalogue.py", "deployment/server/picwise-prepare.service", "deployment/bot/bot.py", "src/picwise_checks/ledger.py"):
                (self.app / "releases" / release / name).parent.mkdir(parents=True, exist_ok=True)
                # The night's release changes the preparation too, so nothing rests on the two scripts being the same.
                (self.app / "releases" / release / name).write_text(f"{name} of {release}\n")
        self.shared = self.app / "shared"
        (self.shared / "public").mkdir(parents=True)
        (self.shared / "prepared" / "kept").mkdir(parents=True)
        self.log = self.app / "calls.log"

    def _put(self, writer: str, *, kept: bool = False) -> None:
        for name in self.FILES:
            (self.shared / "prepared" / "kept" / Path(name).name if kept else self.shared / name).write_text(f"{writer}\n")

    def _held(self, *, kept: bool = False) -> set[str]:
        return {(self.shared / "prepared" / "kept" / Path(name).name if kept else self.shared / name).read_text().strip() for name in self.FILES}

    def _run(self, *steps: str, release: str, previous: str, more: str = "") -> subprocess.CompletedProcess:
        script = "\n".join([
            "set -euo pipefail",
            f"APP='{self.app}'",
            f'RELEASE="$APP/releases/{release}"',
            'SHARED="$APP/shared"',
            f"PREVIOUS='releases/{previous}'",
            # The release whose script is run reads only what it wrote.
            """python3() { local file="${@: -1}" by="${1%/deployment/server/prepared_state.py}"; """
            """if [ "$(cat "$file" 2> /dev/null)" = "${by##*/}" ]; then echo "fresh now"; else echo "other_code then"; fi; }""",
            f"systemctl() {{ echo \"systemctl $*\" >> '{self.log}'; }}",
            f"journalctl() {{ echo \"journalctl $*\" >> '{self.log}'; }}",
            more, *steps, 'echo "after: $PREPARE_AFTER"',
        ])
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)

    def _calls(self) -> str:
        return self.log.read_text() if self.log.exists() else ""

    def test_the_catalogue_in_place_is_kept_when_a_release_prepares_its_own(self) -> None:
        self._put("old")
        done = self._run(self.step, release="new", previous="old")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("after: no", done.stdout)
        self.assertIn("systemctl start picwise-prepare.service", self._calls())
        self.assertEqual((self._held(), self._held(kept=True)), ({"old"}, {"old"}))
        self.assertEqual(sorted(path.name for path in (self.shared / "prepared" / "kept").iterdir()), sorted(Path(name).name for name in self.FILES))

    def test_one_file_that_is_not_there_stops_no_release(self) -> None:
        self._put("old")
        (self.shared / "prepared" / "price_notes.json.gz").unlink()
        done = self._run(self.step, release="new", previous="old")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("prepared/price_notes.json.gz was not kept for going back", done.stdout)
        self.assertIn("systemctl start picwise-prepare.service", self._calls())

    def test_the_release_before_goes_back_in_with_it_and_prepares_afterwards(self) -> None:
        self._put("new")
        self._put("old", kept=True)
        done = self._run(self.step, release="old", previous="new")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("back in place, and prepared again once the site answers", done.stdout)
        self.assertNotIn("does not concern the catalogue", done.stdout)
        self.assertIn("after: yes", done.stdout)
        # A night's preparation under way by the newer release is stopped: at its end it would put its own over this one.
        self.assertIn("systemctl stop picwise-prepare.service", self._calls())
        self.assertNotIn("systemctl start picwise-prepare.service", self._calls())
        # The other way round too: the newer one goes in again as soon.
        self.assertEqual((self._held(), self._held(kept=True)), ({"old"}, {"new"}))
        self.assertEqual([path.name for path in self.shared.rglob("*") if path.name.endswith((".partial", ".out"))], [])

    def test_they_change_places_with_nothing_copied(self) -> None:
        """On a full disk too: the file kept is put in place by its name, and what cannot be kept stops nothing."""
        self._put("new")
        self._put("old", kept=True)
        for broken in ("cp() { return 1; }", "cp() { return 1; }; ln() { return 1; }"):
            with self.subTest(broken):
                done = self._run(self.step, release="old", previous="new", more=broken)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self._held(), {"old"})
                self._put("new")
                self._put("old", kept=True)

    def test_one_about_to_grow_too_old_is_not_put_back(self) -> None:
        """The site reads none older than 30 hours, and the next takes an hour."""
        self.assertIn('reads_it "$RELEASE" "$KEPT/catalogue.json.gz" 28; then', self.step)
        done = self._run(self.functions, 'reads_it "$RELEASE" a 28 || true; reads_it "$RELEASE" b || true', release="old", previous="new",
                         more=f"PREPARE_AFTER=no; python3() {{ echo \"python3 $*\" >> '{self.log}'; }}")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("prepared_state.py --within-hours 28 a\n", self._calls())
        self.assertIn("prepared_state.py b\n", self._calls())

    def test_what_is_kept_and_cannot_be_read_changes_nothing(self) -> None:
        for kept in ("older", ""):
            with self.subTest(kept):
                self._put("old")
                if kept:
                    self._put(kept, kept=True)
                done = self._run(self.step, release="new", previous="old")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("systemctl start picwise-prepare.service", self._calls())
                self.assertEqual(self._held(), {"old"})
                self.log.unlink()

    def test_it_is_prepared_again_once_the_site_answers_and_only_then(self) -> None:
        for after, started in (("yes", True), ("no", False)):
            with self.subTest(after):
                done = self._run(self.after, release="old", previous="new", more=f"PREPARE_AFTER={after}")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual("systemctl start picwise-prepare.service" in self._calls(), started)
                self.log.unlink(missing_ok=True)
        text = DEPLOY.read_text(encoding="utf-8")
        self.assertLess(text.index('curl -fsS -m 5 "$HEALTH_URL"\necho\n'), text.index('if [ "$PREPARE_AFTER" = yes ]; then\n  echo'))
        self.assertLess(text.index('if [ "$PREPARE_AFTER" = yes ]; then\n  echo'), text.index("for clone in $BOTS_ON; do"))

    def test_a_release_that_does_not_answer_leaves_the_one_before_with_its_catalogue(self) -> None:
        self._put("new")
        self._put("old", kept=True)
        os.symlink("releases/new", self.app / "current")
        done = self._run(self.functions, self.unanswered, release="new", previous="old", more="healthy=no")
        self.assertEqual(done.returncode, 1)
        self.assertIn("the new release did not answer; back to releases/old", done.stderr)
        self.assertEqual(os.readlink(self.app / "current"), "releases/old")
        self.assertEqual(self._held(), {"old"})
        self.assertIn("systemctl restart picwise-web.service", self._calls())


class BotsSwitchTests(unittest.TestCase):
    """The checks' eight bots (the checks' rules 23): which units the deployment enables, stops
    and starts for the bots switched on in data/checks_clones.json, run in bash with `systemctl`
    stubbed and the real python3 reading the switch."""

    def setUp(self) -> None:
        text = DEPLOY.read_text(encoding="utf-8")
        read = text[text.index("read -r CLONES BOTS ALL"):text.index("\n", text.index('echo "the checks\' bots:'))]
        enable = text[text.index("for clone in $(seq 1 64); do"):]
        enable = enable[:enable.index("\nfi\n") + 4]
        start = text[text.index("for clone in $BOTS_ON; do"):]
        start = start[:start.index("\nfi\n") + 4]
        self.steps = "\n".join((read, enable, start))
        self.release = Path(tempfile.mkdtemp())
        (self.release / "data").mkdir()
        self.log = self.release / "calls.log"

    def _run(self, words) -> list[str]:
        (self.release / "data" / "checks_clones.json").write_text(json.dumps(words) if words is not None else "{")
        script = "\n".join([
            "set -euo pipefail",
            f"RELEASE='{self.release}'",
            f"systemctl() {{ echo \"systemctl $*\" >> '{self.log}'; }}",
            self.steps,
        ])
        done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        calls = self.log.read_text().splitlines() if self.log.exists() else []
        self.log.unlink(missing_ok=True)
        return calls

    def test_none_on_the_bot_alone_as_before(self) -> None:
        for words in ({"clones": 8, "bots": []}, None, {"on": False}):
            calls = self._run(words)
            self.assertIn("systemctl enable --now picwise-checks.timer", calls)
            self.assertIn("systemctl disable --now picwise-checks-record.timer", calls)
            self.assertIn("systemctl start --no-block picwise-checks.service", calls)
            for number in range(1, 9):
                self.assertIn(f"systemctl disable --now picwise-checks@{number}.timer", calls)
            self.assertFalse([call for call in calls if call.startswith("systemctl enable --now picwise-checks@")])
            self.assertFalse([call for call in calls if "start --no-block picwise-checks@" in call])

    def test_some_on_their_timers_and_the_bot_alone_beside_them(self) -> None:
        calls = self._run({"clones": 8, "bots": [2, 1]})
        self.assertEqual([call for call in calls if call.startswith("systemctl enable --now picwise-checks@")],
                         ["systemctl enable --now picwise-checks@1.timer", "systemctl enable --now picwise-checks@2.timer"])
        for number in range(3, 9):
            self.assertIn(f"systemctl disable --now picwise-checks@{number}.timer", calls)
            self.assertIn(f"systemctl stop picwise-checks@{number}.service", calls)
        self.assertIn("systemctl enable --now picwise-checks.timer", calls)
        self.assertIn("systemctl disable --now picwise-checks-record.timer", calls)
        self.assertEqual([call for call in calls if "start --no-block" in call],
                         ["systemctl start --no-block picwise-checks@1.service",
                          "systemctl start --no-block picwise-checks@2.service",
                          "systemctl start --no-block picwise-checks.service"])

    def test_all_on_the_recording_and_never_the_bot_alone(self) -> None:
        calls = self._run({"clones": 8, "bots": list(range(1, 9))})
        self.assertEqual(len([call for call in calls if call.startswith("systemctl enable --now picwise-checks@")]), 8)
        self.assertIn("systemctl disable --now picwise-checks.timer", calls)
        self.assertIn("systemctl stop picwise-checks.service", calls)
        self.assertIn("systemctl enable --now picwise-checks-record.timer", calls)
        self.assertNotIn("systemctl enable --now picwise-checks.timer", calls)
        self.assertNotIn("systemctl start --no-block picwise-checks.service", calls)
        self.assertEqual(len([call for call in calls if "start --no-block picwise-checks@" in call]), 8)

    def test_the_units_name_the_bots_slice_and_their_limits(self) -> None:
        server = ROOT / "deployment" / "server"
        clone = (server / "picwise-checks@.service").read_text(encoding="utf-8")
        for line in ("ExecStart=/usr/bin/python3 deployment/bot/shop_checks_bot.py --clone %i --processes 1",
                     "Slice=picwisebots.slice", "MemoryMax=1843M", "MemoryHigh=1536M", "OOMScoreAdjust=500",
                     "Restart=on-failure", "StartLimitBurst=5"):
            self.assertIn(line, clone)
        for name in ("picwise-checks.service", "picwise-checks-record.service"):
            self.assertIn("Slice=picwisebots.slice", (server / name).read_text(encoding="utf-8"))
        self.assertIn("--record 8", (server / "picwise-checks-record.service").read_text(encoding="utf-8"))
        bots = (server / "picwisebots.slice").read_text(encoding="utf-8")
        for line in ("MemoryMax=11G", "MemoryHigh=10G", "CPUQuota=400%", "CPUWeight=50"):
            self.assertIn(line, bots)
        site = (server / "picwise-web.service").read_text(encoding="utf-8")
        self.assertIn("MemoryMin=6G", site)
        self.assertIn("OOMScoreAdjust=-500", site)
        self.assertIn("MemoryMin=6G", (server / "system.slice.d" / "picwise-site-reserve.conf").read_text(encoding="utf-8"))
        self.assertIn("picwise-checks-record.service", (server / "picwise-prepare.service").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
