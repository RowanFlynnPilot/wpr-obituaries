"""Is the published site still being updated?

`verify_live.py` runs after a deploy, so it says nothing when the deploy never
happens. In December 2026 a faulty pre-deploy check stopped five daily runs in
a row: new notices were collected and saved, none were published, and nothing
asked the live site how old it was. This does, on its own schedule, from
outside the build:

- the site was rebuilt within `MAX_BUILD_AGE` days (`data/digest.json` carries
  the render date; every daily run renders), and
- its newest notice is no older than `MAX_NOTICE_AGE` days (the funeral homes
  post most days, so a longer silence means the sources are not being read).

    PUBLIC_BASE_URL=https://… python scripts/check_fresh.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date

from verify_live import fetch

MAX_BUILD_AGE = 2  # days; the run is daily, and GitHub can start it most of a day late
MAX_NOTICE_AGE = 5


def age(day: str) -> int:
    return (date.today() - date.fromisoformat(day[:10])).days


def main() -> int:
    base = (os.environ.get("PUBLIC_BASE_URL") or "").rstrip("/")
    if not base:
        print("PUBLIC_BASE_URL is unset — nothing to check", file=sys.stderr)
        return 1

    def load(path: str) -> dict:
        status, body = fetch(f"{base}{path}")
        if status != 200:
            raise RuntimeError(f"{base}{path} returned {status or 'no response'}")
        return json.loads(body)

    problems: list[str] = []
    try:
        built = load("/data/digest.json")["generated"]
        newest = max(o["sourceDate"] for o in load("/data/obituaries.json")["obituaries"])
    except Exception as e:
        problems.append(f"could not read the live site: {e}")
    else:
        print(f"site last rebuilt {built} ({age(built)} days ago); newest notice {newest[:10]}")
        if age(built) > MAX_BUILD_AGE:
            problems.append(
                f"the site was last rebuilt {built}, {age(built)} days ago: the daily deploy is "
                "not reaching readers (look at the latest 'Build and deploy obituaries' runs)"
            )
        if age(newest) > MAX_NOTICE_AGE:
            problems.append(
                f"the newest notice is dated {newest[:10]}, {age(newest)} days ago: the sources "
                "are not being read, or nothing new is being published"
            )

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            if problems:
                fh.write("## The published site has gone stale\n\n" + "".join(f"- {p}\n" for p in problems))
            else:
                fh.write(f"## Live site is current\n\nRebuilt {built}; newest notice {newest[:10]}.\n")
    for p in problems:
        print(f"STALE  {p}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
