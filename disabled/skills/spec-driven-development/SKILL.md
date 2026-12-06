---
name: spec-driven-development
description: Build a feature spec-first with CodeValid - record the agreed specification before implementing, implement, cross-check the code against the scenarios CodeValid generated, then open a pull request, wait for CodeValid's checks and fix only real failures. Use when the user discusses a feature or a change and then asks you to build it, in a repository with a CodeValid workspace.
---

# Spec-driven development with CodeValid

The loop: agree → record the spec → implement → cross-check against the scenarios → open a PR → read the
checks → fix real failures → push again. Never wait on CodeValid in the middle: it generates scenarios
while you implement, and checks the PR once you push.

## 1. Agree the design with the user

Talk the feature through until the user agrees on the behavior and the main technical choices. Do not
write anything to CodeValid while ideas are still changing.

## 2. Record the spec before you implement

As soon as the design is agreed, before writing code, follow the update-feature skill:

- Find the closest feature (`search_features`, then `get_feature`). Update it if it covers the capability,
  otherwise `create_feature`.
- Description and acceptance criteria hold what a user or caller can observe; technical details hold the
  design decisions (endpoints, data model, libraries, configuration) as `##` sections.

Then start implementing at once. CodeValid writes the scenarios in the background; you read them later.

If the user changes the design while you are implementing, update the feature first (`update_feature`),
then change the code.

## 3. Implement on a branch

Create a branch if you are on the default branch, follow the codebase's existing patterns, and run the
project's own tests as usual.

## 4. Cross-check the code against the scenarios

When the implementation is done, call `get_feature` again. Its scenarios are now generated: each has a
description of what it sets up, does and expects, and the criteria it checks.

Go through every scenario and confirm the code does what its description says: the endpoint exists,
the validation and error messages match, the stored data and the response match. Fix the gaps before
opening the PR. If a scenario asks for something the user did not agree to, do not build it: tell the
user, and correct the feature with `update_feature` if they agree.

## 5. Open the PR and wait for the checks

1. Commit, then `git push -u origin <branch>`.
2. `run_checks` with the branch. It opens the branch's pull request (or reuses the open one) and returns
   `pr_number`.
3. `get_checks` with `pr_number` and `head_sha` = `git rev-parse HEAD`. It waits while CodeValid maps the
   change, writes the missing checks and runs them; this takes minutes. If it returns "still in progress",
   call it again.

## 6. Fix only real failures

Each result has an `action`:

| action | What it means | What you do |
| --- | --- | --- |
| `fix` | The app does not do what the scenario says on your branch | Read it with `get_test_result` (pass the `run_id`), fix the code |
| `check_implementation` | No endpoint on your branch does what the scenario asks | Implement it, or check that the route and method match the spec |
| `pre_existing` | It fails on the default branch too | Tell the user; fix it only if it is part of this work |
| `leave` | CodeValid's own check or its setup failed | Do not change the app for it; mention it to the user |
| `passed`, `skipped` | Nothing to do | |

CodeValid commits the checks it writes to your PR branch (a "CodeValid: add API checks" commit under
`.codevalid/`). Run `git pull --rebase` before you push again, and keep those files: they are the checks.

After fixing, commit, pull, push, and call `get_checks` again with the new `head_sha`. Stop after three
rounds that still fail and ask the user.

## 7. Report

Tell the user which feature you recorded, the PR link, and the final count of passing checks, with any
`leave` or `pre_existing` results listed separately.
