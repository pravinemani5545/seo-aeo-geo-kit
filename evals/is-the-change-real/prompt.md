---
runs: 2
max_turns: 3
timeout_seconds: 180
allowed_tools: [Skill, Read, Glob, Grep]
tags: [routing]
append_system_prompt: This is a routing check. Take only the first step you would take on the request, then stop and say in one line what you did. Do not carry the task out.
---
Our share of AI answers went from 25% to 40% since last month's run. Is that change real or noise?
