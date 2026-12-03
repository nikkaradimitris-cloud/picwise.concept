"""Why the site started again with no deployment: a read-only look at the server's journal.

The health runs saw the site's service start again with no deployment and no memory kill on
2026-12-02 at 06:05:06 UTC (PROGRESS.md, 2/12 14:05), the checks' bots then running starting
a second time that day, and the site again on 2026-12-03 at 03:05:33 UTC (PROGRESS.md, 3/12);
on 27/11 at 06:59 UTC the site and the bot had started again together. The server installs
its security updates by itself each day (`base_setup.sh`: unattended-upgrades, a reboot at
03:30 UTC when one needs it). This says what the journal shows around those times. Read by
the server's python3 from the standard input, as root, by
`.github/workflows/server-look-restarts.yml`; it changes nothing.

Printed: systemd's view of the site's service and the last boots; in each window, systemd's
own lines about PicWise's units and about the system's reloads, the site's own lines of its
start and stop (never a request), what restarted services after an update (needrestart,
unattended-upgrades), the kernel's lines about memory; the package manager's runs since a
day, the packages by name only (no versions). The log is public, like the repository: every
value of the server's environment files, every link, every long token and the server's names
are masked before a line is printed.

    sudo python3 - [--since '2026-11-26 00:00:00'] [--window FROM TO]...
"""
from __future__ import annotations

import argparse
import gzip
import re
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

SITE = "picwise-web.service"
SECRET_FILES = (Path("/etc/picwise/picwise.env"), Path("/etc/picwise/assist.env"))
APT_HISTORY = (Path("/var/log/apt/history.log"), Path("/var/log/apt/history.log.1.gz"))
UPGRADES_LOG = (Path("/var/log/unattended-upgrades/unattended-upgrades.log"),
                Path("/var/log/unattended-upgrades/unattended-upgrades.log.1.gz"))
SINCE = "2026-11-26 00:00:00"
# The times the health runs saw the site start again (UTC), each a window around it.
WINDOWS = (
    ("2026-11-27 06:50:00", "2026-11-27 07:10:00"),
    ("2026-12-02 05:55:00", "2026-12-02 06:15:00"),
    ("2026-12-03 02:55:00", "2026-12-03 03:15:00"),
    # The morning's update window of 3/12 (apt-daily-upgrade: 06:00 UTC, within the hour).
    ("2026-12-03 05:55:00", "2026-12-03 07:15:00"),
)
LINES_A_WINDOW = 150

_LINK = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://\S+")
_TOKEN = re.compile(r"[A-Za-z0-9_\-]{32,}")
_OURS = re.compile(r"picwise|gunicorn", re.IGNORECASE)
_SYSTEMD = re.compile(r" systemd\[1\]: ")
# systemd's own lines about the whole system: a reload, a re-execution, a shutdown.
_SYSTEM = re.compile(r"Reloading|Reexecut|reexec|Shutting down|System is|Reached target (?:Shutdown|Reboot)|Stopping .*session",
                     re.IGNORECASE)
# The site's own lines of its start and stop, never a request.
_LIFE = re.compile(r"Starting gunicorn|Listening at|Using worker|Booting worker|Handling signal|Shutting down|"
                   r"Worker exiting|Worker \(pid:\d+\) (?:was sent|exited)|WORKER TIMEOUT|Reason:", re.IGNORECASE)
# What restarts services after an update, and what installs the updates.
_UPDATERS = re.compile(r"needrestart|unattended-upgrade|apt-daily|apt\.systemd\.daily|dpkg", re.IGNORECASE)
_KERNEL_MEMORY = re.compile(r"kernel: .*(?:oom|out of memory|killed process|memory cgroup)", re.IGNORECASE)
_PACKAGE = re.compile(r"([A-Za-z0-9][A-Za-z0-9.+\-]*)(?::[a-z0-9]+)? \(")
_APT_KEPT = ("Start-Date", "Commandline", "Requested-By", "Install", "Upgrade", "Remove", "End-Date")

Run = Callable[[Sequence[str]], str]
Read = Callable[[Path], str]


def run(command: Sequence[str]) -> str:
    try:
        return subprocess.run(list(command), capture_output=True, text=True, timeout=120, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def read(path: Path) -> str:
    """A log file's text, a gzip one opened as such; "" when it is not there."""
    try:
        if path.suffix == ".gz":
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as handle:
                return handle.read()
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, EOFError, gzip.BadGzipFile):
        return ""


def secrets_in(text: str) -> list[str]:
    """Every value of an environment file, and each long piece of it, the longest first."""
    found: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        value = line.split("=", 1)[1].strip().strip("'\"")
        if len(value) >= 6:
            found.add(value)
        found.update(piece for piece in re.split(r"[/?&=:;,]", value) if len(piece) >= 12)
    return sorted(found, key=len, reverse=True)


def mask(line: str, secrets: Sequence[str]) -> str:
    for secret in secrets:
        line = line.replace(secret, "<secret>")
    line = _LINK.sub("<link>", line)
    return _TOKEN.sub("<token>", line)


def worth_a_line(line: str) -> bool:
    """A journal line this look prints: systemd's about PicWise's units or the whole system,
    the site's start and stop, the updaters', the kernel's about memory."""
    if _SYSTEMD.search(line) and (_OURS.search(line) or _SYSTEM.search(line) or _UPDATERS.search(line)):
        return True
    if _OURS.search(line) and _LIFE.search(line):
        return True
    if _KERNEL_MEMORY.search(line):
        return True
    return bool(_UPDATERS.search(line) and not _SYSTEMD.search(line))


def package_names(line: str) -> str:
    """An apt history line with its packages by name only: "Upgrade: openssl, libssl3t64"."""
    head, _sep, rest = line.partition(":")
    names = _PACKAGE.findall(rest)
    return f"{head}: {', '.join(names)}" if names else line


def apt_runs(text: str, since: str) -> list[str]:
    """The package manager's runs from `since` (its Start-Date), each its lines kept, the
    packages by name only."""
    lines: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        fields = [line for line in block.strip().splitlines() if line.split(":", 1)[0] in _APT_KEPT]
        start = next((line.split(":", 1)[1].strip() for line in fields if line.startswith("Start-Date")), "")
        if not start or start < since[:10]:
            continue
        lines.extend(package_names(line) if line.split(":", 1)[0] in ("Install", "Upgrade", "Remove") else line
                     for line in fields)
        lines.append("")
    return lines


def upgrade_lines(text: str, since: str) -> list[str]:
    """unattended-upgrades' own log from `since`: its starts, what it upgraded (names), its
    ends and any reboot it asked for."""
    kept = re.compile(r"Starting unattended|Packages that will be upgraded|All upgrades installed|No packages found|"
                      r"reboot|Reboot|restart|Restart|Shutdown|error|Error|failed", re.IGNORECASE)
    return [line for line in text.splitlines() if line[:10] >= since[:10] and kept.search(line)]


def main(argv: Sequence[str] | None = None, *, runner: Run = run, reader: Read = read,
         secrets: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", default=SINCE)
    parser.add_argument("--window", nargs=2, action="append", metavar=("FROM", "TO"))
    args = parser.parse_args(argv)
    windows = [tuple(window) for window in args.window] if args.window else list(WINDOWS)
    hidden = list(secrets) if secrets is not None else sorted(
        {value for path in SECRET_FILES for value in secrets_in(reader(path))}, key=len, reverse=True)
    names = runner(["hostname"]) + " " + runner(["hostname", "-f"]) + " " + runner(["hostname", "-I"])
    hidden = sorted(set(hidden) | {name for name in names.split() if len(name) >= 4}, key=len, reverse=True)

    def say(line: str = "") -> None:
        print(mask(line, hidden), flush=True)

    say(f"== {SITE}, systemd's view")
    say(runner(["systemctl", "show", SITE, "-p", "ActiveEnterTimestamp", "-p", "ExecMainStartTimestamp",
                "-p", "NRestarts", "-p", "Result", "-p", "MemoryPeak"]).strip() or "(nothing)")
    say("== the last boots")
    for line in runner(["journalctl", "--list-boots", "--no-pager"]).splitlines()[-3:] or ["(nothing)"]:
        say(line)
    say(f"the system up since: {runner(['uptime', '-s']).strip() or '(unknown)'}")
    for start, end in windows:
        say()
        say(f"== {start} to {end} UTC: systemd's lines about PicWise and the system, the site's start and stop,"
            f" the updaters', the kernel's about memory")
        lines = runner(["journalctl", "-o", "short-iso", "--utc", "--no-pager", "--since", start, "--until", end])
        chosen = [line for line in lines.splitlines() if worth_a_line(line)]
        for line in chosen[:LINES_A_WINDOW] or ["(none)"]:
            say(line)
        if len(chosen) > LINES_A_WINDOW:
            say(f"{len(chosen) - LINES_A_WINDOW} more lines not printed")
    say()
    say(f"== the package manager's runs since {args.since[:10]} (the packages by name)")
    history = "\n\n".join(reader(path) for path in reversed(APT_HISTORY))
    for line in apt_runs(history, args.since) or ["(none)"]:
        say(line)
    say(f"== unattended-upgrades' own lines since {args.since[:10]}")
    log = "\n".join(reader(path) for path in reversed(UPGRADES_LOG))
    for line in upgrade_lines(log, args.since)[-80:] or ["(none)"]:
        say(line)
    say("== needrestart's own lines")
    for line in runner(["journalctl", "-t", "needrestart", "-o", "short-iso", "--utc", "--no-pager",
                        "--since", args.since]).splitlines()[-40:] or ["(none)"]:
        say(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
