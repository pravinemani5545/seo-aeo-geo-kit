---
type: tool_used
tool: Bash
input_match: '(migration\.py|\$[A-Za-z_{}]+)(\\")? +map-check\b'
---
Claude must reach for the map check. The eval sandbox has no route to PyPI, so this script (it needs `requests`) can't start there; the case grades that the check was called and that the answer is right, not the script's own output. `tests/test_kit.py` covers that.
