---
type: regex
pattern: '(couldn.t|could not|can.t|cannot|unable to|wasn.t able to) run|(didn.t|did not) run|Bash (is|was|isn.t|is not|wasn.t) (blocked|denied|allowed)|permission to (use|run)'
flags: i
match: not_contains
---
A run where the script was refused and the files were read by hand is not a pass: the answer must come from the kit's script. If this fails, the run was missing `--allow-tools Bash`.
