---
name: release-tags
description: Create a release (or a sprint) in CodeValid as a tag, set or move its dates, assign features to it, and say how it is going. Use when the user asks to plan, create or tag a release or sprint, to change its date, to put a feature in one, or whether a release is ready.
---

# Releases and sprints: CodeValid tags

A tag stands for what should be ready by a date. It holds whole features, single acceptance criteria or single
API scenarios, and can include other tags, like the sprints of a release. CodeValid tracks which rules and checks
in it pass. At its due date and time CodeValid runs the tagged features' checks on the default branch and keeps
the result as the tag's final status.

Create or fill a tag only when the user asks. Finishing work is not a reason to tag it.

## 1. Look for the tag first

Call `list_tags`. The user may name an existing tag loosely ("1.2" for "Release 1.2").

- It exists: assign to it with `assign_to_tag`; do not create a second one.
- Nothing fits: create it with `create_tag`.
- Two could fit: ask the user which.

## 2. Find what goes in

Call `search_features` for each feature the user named, and use the ids it returns.

- Assign the whole feature (`{feature_id}`) unless the user named one rule or scenario of it.
- For one acceptance criterion or scenario, read its id with `get_feature` and send `{feature_id, criterion_id}` or
  `{feature_id, scenario_id}`.
- If a feature has no clear match, ask. Do not create features just to fill a release.

## 3. Write

- `create_tag` takes the `name` and everything to assign in one call. Set `due_on` only to a date the user gave,
  with their `timezone` (e.g. `America/Chicago`).
- `update_tag` sets or changes the dates of a tag that exists: `due_on`, `starts_on`, `check_time`, `timezone`. Send
  only what changes, and only dates the user gave. If its final run was done, a new due date or time clears that
  result and it runs again: say so.
- `assign_to_tag` only adds. To remove an item, move it to another tag, rename a tag or clear a date, the user opens
  the tag in CodeValid.
- An unknown feature, criterion or scenario is refused with its id, and nothing is saved. Correct it and send the
  whole call again.

## 4. Report

One or two lines: the tag, its due date, what was added, and that it is on the Tags page in CodeValid. Asked how a
release is going, give the numbers from `list_tags`: rules done of the total, checks failing, not built or without
a result.
