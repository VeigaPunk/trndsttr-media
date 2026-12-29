"""Shows how far a scene is as a commit status, so a filming run can be followed while it films.

python tell.py STATE TEXT   STATE is pending, success or failure. Needs GITHUB_TOKEN, FILM_SHA and FILM_NAME.
"""

import json
import os
import sys
import time
import urllib.request

last = 0.0


def tell(text, state="pending", every=45):
    """Sends at most one pending update in so many seconds; it never stops the filming."""
    global last
    if not os.environ.get("GITHUB_TOKEN") or (state == "pending" and time.time() - last < every):
        return
    last = time.time()
    body = {"state": state, "context": f"film / {os.environ['FILM_NAME']}", "description": text[:138],
            "target_url": f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"}
    try:
        urllib.request.urlopen(urllib.request.Request(
            f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/statuses/{os.environ['FILM_SHA']}",
            json.dumps(body).encode(), {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}), timeout=10)
    except OSError as e:
        print("status not sent:", type(e).__name__, flush=True)


if __name__ == "__main__":
    tell(sys.argv[2], sys.argv[1])
