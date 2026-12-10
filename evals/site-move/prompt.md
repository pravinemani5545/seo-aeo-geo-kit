---
runs: 2
max_turns: 3
timeout_seconds: 180
allowed_tools: [Skill, Read, Glob, Grep]
tags: [routing]
append_system_prompt: This is a routing check. Take only the first step you would take on the request, then stop and say in one line what you did. Do not carry the task out.
---
We're relaunching the client's site on Webflow next month and most of the URLs will change. I don't want to lose the Google traffic. Where do we start?
