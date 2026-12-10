# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Entry point for the scheduled monitoring job.

`monitor.py schedule install` copies this file to ~/.config/seo-aeo-geo-kit/monitor-job.py and
points the schedule at that copy. The copy finds the kit's current monitor.py each time it runs,
so the schedule keeps working when the kit moves: a plugin update installs every version in a
new folder, and a reinstall can replace the skills folder.

Usage: monitor-job.py <last known monitor.py> <monitor.py arguments...>
"""

from __future__ import annotations

import json
import os
import runpy
import sys
from pathlib import Path

SCRIPT = Path("skills") / "search-monitoring" / "scripts" / "monitor.py"


def find_monitor(last_known: str = "") -> Path | None:
    """The kit's monitor.py: a personal skill first, then the newest installed plugin that
    ships it, then the path the schedule was installed from."""
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    candidates = [claude / SCRIPT]
    try:
        data = json.loads((claude / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
        entries = [e for v in (data.get("plugins") or {}).values() for e in (v if isinstance(v, list) else [v])
                   if isinstance(e, dict) and e.get("installPath")]
        entries.sort(key=lambda e: str(e.get("lastUpdated") or ""), reverse=True)
        candidates += [Path(e["installPath"]) / SCRIPT for e in entries]
    except (OSError, ValueError, AttributeError):
        pass
    if last_known:
        candidates.append(Path(last_known))
    return next((path for path in candidates if path.is_file()), None)


if __name__ == "__main__":
    script = find_monitor(sys.argv[1] if len(sys.argv) > 1 else "")
    if not script:
        sys.exit("seo-aeo-geo-kit: the search-monitoring skill is no longer installed. "
                 "Reinstall the kit, or remove the schedule (launchctl bootout, or delete the crontab line).")
    sys.argv = [str(script)] + sys.argv[2:]
    runpy.run_path(str(script), run_name="__main__")
