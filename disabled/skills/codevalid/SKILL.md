---
name: codevalid
description: Start a task with CodeValid's spec-driven loop (record the spec, implement, check, open the pull request, fix real failures). Runs when the user types /codevalid followed by what to build or change.
argument-hint: "<what to build or change>"
disable-model-invocation: true
---

# /codevalid

The user wants this done with CodeValid's spec-driven loop:

$ARGUMENTS

1. If no task is written above, ask the user what they want to build or change, and stop there.
2. Load the `codevalid:spec-driven-development` skill and follow it from its first step for this task: record or
   update the feature's spec before implementing, implement, check the change against the feature's scenarios, open
   the pull request with `run_checks`, wait for the result with `get_checks`, and fix only real app failures.
3. Keep the user's wording as the intent. Where the request leaves a decision open (a name, a limit, a message, where
   something goes), make the choice, write it into the spec, and say what you chose.
