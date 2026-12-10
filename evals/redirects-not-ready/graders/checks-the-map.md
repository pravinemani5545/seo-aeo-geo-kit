---
type: tool_used
tool: Bash
input_match: '(migration\.py|\$[A-Za-z_{}]+)(\\")? +map-check\b'
---
The answer must come from the map check, not from reading the CSV loosely. The check needs no packages and no network, so it runs inside the eval sandbox.
