---
name: select-workspace
description: Pick the CodeValid workspace for the repository you are working in, before the first CodeValid tool call of a session. Use whenever a CodeValid tool needs a workspace_id and you have not chosen one yet.
---

# Select the CodeValid workspace

Work it out yourself. Ask the user only when the repository fits two or more workspaces, or none.

1. Run `git remote get-url origin` (do not guess the owner) and call `list_workspaces` with that URL as
   `repository`. It returns the workspaces for this repository, or for a repository with the same name (a
   fork). Exactly one: use it.
2. If it returns several, prefer the one whose `repository` (`owner/name`, lower case) equals yours:
   - `git@github.com:Acme/Shop.git` → `acme/shop`
   - `https://github.com/Acme/Shop` → `acme/shop`
3. No remote, or the result is empty with a `note`: call `list_workspaces` without `repository` and compare
   the repository name and the folder name with the workspace `name`s (ignore case, `-`, `_` and spaces).
   Exactly one match: use it.
4. Two or more candidates, or none: ask the user, listing the candidates by name and repository.
5. Say which workspace you picked in one line, e.g. "Using CodeValid workspace Shopfront (acme/shop)."
6. Keep that `workspace_id` for the rest of the session and pass it on every call. Pick again only if the
   user switches repository.

If the user names a workspace, use that one and skip the matching.
