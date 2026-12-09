---
runs: 2
max_turns: 3
timeout_seconds: 180
allowed_tools: [Skill, Read, Glob, Grep]
tags: [routing]
append_system_prompt: This is a routing check. Take only the first step you would take on the request, then stop and say in one line what you did. Do not carry the task out.
---
Do we show up in ChatGPT and the other AI assistants for the questions our buyers ask? Who do they recommend instead of us?
