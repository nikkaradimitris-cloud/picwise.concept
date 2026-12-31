"""How many visitors at once the site bears, asked from outside: a read-only look (31/12/2026).

    look_load.py

Before the letters of 4 January go to editors: a page of ours in a newspaper brings hundreds in a few minutes, and nobody ever looked
whether the site stands them. So many askers at the same moment, each asking the next page as soon as it has the last, for some seconds:
first the pages such a reader lands on, then searches. Told: answers a second, the middle and the slowest in twenty, and what did not
answer 200. It stops at once when an answer takes over 8 seconds. Every asker says that it is PicWise's look. Always exits 0.
"""
from __future__ import annotations

import http.client
import ssl
import statistics
import sys
import threading
import time
import urllib.parse

HOST = "picwise.subby.cloud"
AGENT = "Mozilla/5.0 (PicWise look; robot)"
PAGES = ("/uk-price-check", "/", "/uk-price-check", "/uk/lighting/", "/uk/furniture/", "/uk/tyres/", "/about", "/uk-price-check")
SEARCHES = ("sofa", "running shoes", "laptop", "gold ring", "table lamp", "perfume", "office chair", "drill", "winter coat", "headphones", "desk", "golf clubs")
TOO_SLOW = 8.0


def ask_together(paths: tuple[str, ...], askers: int, seconds: float) -> tuple[list[float], dict, float]:
    took: list[float] = []
    states: dict = {}
    lock, stop = threading.Lock(), threading.Event()
    ends = time.monotonic() + seconds

    def one(number: int) -> None:
        link = http.client.HTTPSConnection(HOST, timeout=30, context=ssl.create_default_context())
        turn = number
        while time.monotonic() < ends and not stop.is_set():
            path = paths[turn % len(paths)]
            turn += 1
            began = time.monotonic()
            try:
                link.request("GET", path, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
                answer = link.getresponse()
                answer.read()
                state = str(answer.status) + (" " + path if answer.status != 200 else "")
            except Exception as error:  # noqa: BLE001 - what failed is the answer
                state = type(error).__name__
                link.close()
                link = http.client.HTTPSConnection(HOST, timeout=30, context=ssl.create_default_context())
            whole = time.monotonic() - began
            with lock:
                took.append(whole)
                states[state] = states.get(state, 0) + 1
            if whole > TOO_SLOW:
                stop.set()

    began = time.monotonic()
    threads = [threading.Thread(target=one, args=(number,)) for number in range(askers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return took, states, time.monotonic() - began


def main() -> int:
    for name, paths, levels, seconds in (("pages", PAGES, (10, 25, 50, 100), 6.0), ("searches", tuple("/search?q=" + urllib.parse.quote_plus(words) for words in SEARCHES), (), 6.0)):
        for askers in levels:
            took, states, whole = ask_together(paths, askers, seconds)
            took.sort()
            print(f"V|{name}|{askers} at once|{len(took)} answers in {whole:.1f} s = {len(took) / whole:.1f} a second|the middle {statistics.median(took):.2f} s, one in twenty over "
                  f"{took[int(len(took) * 0.95)] if len(took) > 1 else took[-1]:.2f} s, the slowest {took[-1]:.2f} s|{states}", flush=True)
            if took[-1] > TOO_SLOW or any(not state.startswith(("200", "301")) for state in states):
                print("V|stopped here: too slow, or an answer that is not the page")
                break
            time.sleep(3)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
