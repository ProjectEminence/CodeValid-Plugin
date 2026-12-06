---
name: update-feature
description: Create one CodeValid feature, or make one exact change to a feature, by writing it directly. Use only when the user explicitly asks to create a feature, or says precisely what a feature should say (its name, a rule, a technical detail). For anything else - bringing CodeValid up to date with the session, recording what was decided, "update CodeValid" - use code-valid-sync, the default.
---

# Create or change one CodeValid feature directly

**Use this only when the user asked for it**: "create a feature for X", "add this rule to the checkout feature",
"rename that feature". If they asked to bring CodeValid up to date with the session, or you were about to record
features after your work, run the code-valid-sync skill instead: it reads the whole conversation, works out who
decided what, and updates or creates every feature it touches.

Both tools write at once: no document upload, no waiting. Every write is recorded in the feature's change
log as made by you on behalf of the user, and the feature's scenarios are updated in the background.

## 1. Look for the closest feature first

Call `search_features` with the change in plain words and read the closest match with `get_feature`.

- It covers the same user-facing capability → **update it**.
- Nothing covers it → **create a feature straight away**.
- Two existing features fit equally well → ask the user which, then update that one.

Prefer updating: one feature per capability, not one per change or per layer (UI, API and database of
one capability are one feature).

## 2. Decide where each fact goes

| Functional: description and acceptance criteria | Technical: technical details |
| --- | --- |
| A user or API caller can observe it without reading code | It can change while the product behaves the same |
| What can be done, by whom, under which rules and limits; what is shown or returned; what is refused and with what message | Endpoints and payload shapes, data model and migrations, libraries and vendors, configuration, internal flows, performance and security measures |

The test: could someone confirm it by using the product? Then it is functional. A statement with both parts
is split: the behavior in the description or a criterion, the mechanism in the technical details.

**Acceptance criteria**: one observable rule each, testable, in plain words ("A wrong password shows
'Email or password is incorrect' and does not say which one was wrong"). No implementation words.

**Technical details** hold the design and technical decisions: what was chosen and why. Send them as
sections, each a `{heading, content}` pair; the heading is a short title without hashes and the content is
the section's markdown body. Use only the sections that have content:

| heading | content |
| --- | --- |
| `Overview` | How the feature is built, in two or three sentences |
| `API` | `` - `POST /auth/magic-link` - body `{email}`; 202 always (no account enumeration) `` |
| `Data model` | `` - `magic_link_tokens(id, user_id, token_hash, expires_at, used_at)`; migration `0042_magic_links` `` |
| `Dependencies` | `` - Email through the existing `mailer` service (template `magic_link`) `` |
| `Configuration` | `` - `MAGIC_LINK_TTL_MINUTES` (default 15) `` |
| `Decisions` | `- 2026-11-19: tokens are single use and stored hashed, so a leaked database cannot sign anyone in.` |

Keep each section short and factual; prefer lists. Put a date on decisions.

## 3. Write

Every part is named explicitly; nothing is parsed out of free text, and anything you do not name stays.

- **Update**: `update_feature` with `base_rev` from your latest `get_feature` and only the parts that change:
  - `title`, `description`: the new text;
  - `add_criteria`: new rules, one string each;
  - `update_criteria`: `[{id, text}]` to reword existing rules (ids from `get_feature`);
  - `remove_criteria`: ids to delete;
  - `set_technical_sections`: `[{heading, content}]`, replacing a section with the same heading or adding it;
  - `remove_technical_sections`: headings to delete.
- **Create**: `create_feature` with a `title` that states the capability ("Sign in with a magic link"), a
  `description` of the behavior, `acceptance_criteria` (one rule each) when known, and `technical_sections`.
  Leave `group` empty unless the user named one; CodeValid places the feature in the closest group.

Both return the criteria with their ids and the section headings as saved, so a follow-up change needs no
re-read. An unknown criterion id or section heading is refused with the ones that exist.

If the write is refused because the feature changed since you read it, call `get_feature` again and
reapply. If someone is editing the feature in CodeValid, tell the user and stop.

## 4. Report

Say in one or two lines which feature you updated or created, what changed, and that its scenarios are
being updated.
