"""What keeps a phone busy while a page of the live site opens: Google's Lighthouse, several times over, its long tasks and what each is made of.

One run of two gave the home page 360 ms of "blocking" on 2 January 2027 and 31 December 2026, the other none: is it the page or the machine?
Prints figures and the audits' own words only.
"""
import sys

from look_speed import run


def main() -> None:
    times = int(sys.argv[1])
    number = 100
    for path in sys.argv[2:]:
        print(f"\n===== {path}")
        for _ in range(times):
            number += 1
            try:
                report = run(path, number)
            except Exception as error:  # noqa: BLE001
                print("  did not run:", type(error).__name__)
                continue
            audits = report["audits"]
            value = lambda name: audits.get(name, {}).get("numericValue") or 0  # noqa: E731
            print(f"  score {round(100 * (report['categories']['performance']['score'] or 0)):3d} | blocking {value('total-blocking-time'):6.0f} ms | first paint "
                  f"{value('first-contentful-paint'):6.0f} | largest {value('largest-contentful-paint'):6.0f} | machine {report['environment'].get('benchmarkIndex')}")
            groups = (audits.get("mainthread-work-breakdown", {}).get("details") or {}).get("items") or []
            print("      " + ", ".join(f"{item.get('groupLabel')} {item.get('duration', 0):.0f}" for item in groups))
            for item in ((audits.get("long-tasks", {}).get("details") or {}).get("items") or [])[:5]:
                print(f"      a task of {item.get('duration', 0):.0f} ms at {item.get('startTime', 0):.0f} ms: {str(item.get('url', '')).split('?')[0][-60:]}")
            for item in ((audits.get("bootup-time", {}).get("details") or {}).get("items") or [])[:3]:
                print(f"      scripts {item.get('scripting', 0):.0f} ms of {item.get('total', 0):.0f}: {str(item.get('url', '')).split('?')[0][-60:]}")


if __name__ == "__main__":
    main()
