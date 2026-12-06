---
name: read-feature
description: Read what a CodeValid feature must do, whether its scenarios pass, and why a check failed. Use when the user asks about a feature's requirements, acceptance criteria, test results or a failing check, and at the start of implementing or changing a feature.
---

# Read a feature and its results

1. **`search_features`** with the capability in plain words. Take the best match; if two are close, read
   both before choosing.
2. **`get_feature`** returns the name, description, acceptance criteria (each with an id), technical
   details, the feature's `rev`, and its scenarios. Each scenario has a name, a description of what it
   sets up, does and expects, the criteria it checks, and its latest result (`passed`, `failed` or
   `not_run`, and the run it came from). Pass `branch` to see results on a pull request's branch.
3. For a failing scenario, **`get_test_result`** (`run_id: "latest"` or a specific run) gives what was
   checked (Given / When / Then), what happened, the failure message, a log excerpt, the run, branch and
   commit. Its `text` field is the same result ready to paste into a ticket, a PR or a message.
4. **`list_test_results`** gives the scenario's history, newest first: use it to say when it last passed and
   which run or commit it started failing on.

## Reporting

- Report a result as CodeValid recorded it. Do not re-judge it; if you think the check itself is wrong,
  say so separately and why.
- Tie a failure to the acceptance criterion it checks (scenarios carry `criterion_ids`).
- When implementing a feature, read its criteria, technical details and scenario descriptions first and
  treat them as the requirements: the scenarios are what CodeValid will check. Read failing results before
  changing code.
