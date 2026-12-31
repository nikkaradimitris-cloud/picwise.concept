"""The site's own watch, on its server: every minute it asks the site as a visitor would, and starts it again when
it does not answer (owner, 2026-12-28: «Όταν πέσει το site δεν θα με ρωτήσεις να το ανεβάσεις θα λύσεις το πρόβλημα
αμέσως»).

systemd starts a service again when its process ends (`Restart=always`). This is for what it does not see: a site that
runs and does not answer, every worker of it held, and a front door (Caddy) that is stopped or stuck while the site
behind it is well. Both are asked on the server itself, so a fault of the network outside starts nothing again.

- Three looks in a row without an answer, a minute apart, and the one that does not answer is started again: the site
  (`picwise-web.service`) before the door (`caddy.service`), which cannot answer for a site that is down.
- After a start it is left ten minutes to come up, and it is started at most three times an hour: what three starts do
  not mend is for a session to mend (docs/PICWISE_DAILY_WORK.md, «IF THE SITE IS DOWN»).
- Each start, and the moment the site answers again, is a line of `STARTS`, which `print_health.py` reads out every
  morning: the owner reads of it in his message of the day.

It opens /health alone: no page, no product, no shop's link. Run by picwise-watch.timer, as root, for the starts.
The standard library only: the server's own python3 runs it.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

STATE = Path("/run/picwise-watch/state.json")
STARTS = Path("/srv/picwise/shared/watch/starts.jsonl")

# The name the site is known by (`data/site_address.json`), of the release this file is in.
ADDRESS_FILE = Path(__file__).resolve().parents[2] / "data" / "site_address.json"


def site_host(path: Path = ADDRESS_FILE) -> str:
    try:
        return str(json.loads(path.read_text(encoding="utf-8"))["host"])
    except (OSError, ValueError, KeyError, TypeError):
        return "picwise.subby.cloud"


DOMAIN = site_host()
SECONDS = "25"
SITE = ["curl", "-fs", "-m", SECONDS, "-o", "/dev/null", "http://127.0.0.1:8016/health"]
# Through the front door, with its certificate, without leaving the server.
DOOR = ["curl", "-fs", "-m", SECONDS, "-o", "/dev/null", "--resolve", f"{DOMAIN}:443:127.0.0.1", f"https://{DOMAIN}/health"]
SERVICES = {"site": "picwise-web.service", "door": "caddy.service"}

LOOKS = 3
REST_SECONDS = 10 * 60
MOST_AN_HOUR = 3


def decide(state: dict[str, Any], site: bool, door: bool, now: float) -> tuple[dict[str, Any], str | None]:
    """What the watch remembers after this look, and what it starts again: "site", "door" or None."""
    looks = {
        "site": 0 if site else int(state.get("site") or 0) + 1,
        # The door is judged only while the site behind it answers.
        "door": 0 if door else int(state.get("door") or 0) + (1 if site else 0),
    }
    starts = [float(at) for at in state.get("starts") or [] if 0 <= now - float(at) < 3600]
    down_since = None if site and door else state.get("down_since") or now
    missing = next((what for what in ("site", "door") if looks[what] >= LOOKS), None)
    rested = not starts or now - starts[-1] >= REST_SECONDS
    again = missing if missing and rested and len(starts) < MOST_AN_HOUR else None
    if again:
        starts.append(now)
        looks[again] = 0
    return {**looks, "starts": starts, "down_since": down_since, "at": now}, again


def _read(path: Path) -> dict[str, Any]:
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}


def _stamp(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="seconds")


def _run(command: list[str], seconds: int) -> bool:
    try:
        return subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=seconds, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def look(*, state_file: Path = STATE, starts_file: Path = STARTS, run: Callable[[list[str], int], bool] = _run, clock: Callable[[], float] = time.time) -> str | None:
    """One look: asks, remembers, and starts again what three looks in a row found silent."""
    # A site taken down on purpose (its service switched off) is left down.
    if not run(["systemctl", "is-enabled", "--quiet", SERVICES["site"]], 20):
        return None
    site, door = run(SITE, 40), run(DOOR, 40)
    now = clock()
    before = _read(state_file)
    state, again = decide(before, site, door, now)
    lines = []
    if again:
        print(f"{SERVICES[again]} did not answer {LOOKS} times in a row: started again", flush=True)
        started = run(["systemctl", "restart", SERVICES[again]], 150)
        lines.append({"at": _stamp(now), "started": again, "down_since": _stamp(state["down_since"]), "well": started})
    if site and door and before.get("down_since") and max(before.get("starts") or [0]) >= before["down_since"]:
        minutes = round((now - float(before["down_since"])) / 60, 1)
        print(f"the site answers again, after {minutes} minutes", flush=True)
        lines.append({"at": _stamp(now), "up": True, "down_since": _stamp(float(before["down_since"])), "minutes": minutes})
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state), encoding="utf-8")
    if lines:
        starts_file.parent.mkdir(parents=True, exist_ok=True)
        with starts_file.open("a", encoding="utf-8") as handle:
            handle.writelines(json.dumps(line) + "\n" for line in lines)
    return again


if __name__ == "__main__":
    look()
    sys.exit(0)
