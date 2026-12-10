---
runs: 2
max_turns: 3
timeout_seconds: 180
allowed_tools: [Skill, Read, Glob, Grep]
tags: [routing]
append_system_prompt: This is a routing check. Take only the first step you would take on the request, then stop and say in one line what you did. Do not carry the task out.
---
We just got Search Console access for the new client. Draft their buyer questions, the keywords to track and the competitor list so the first audit can run.
