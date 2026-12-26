# 0001: Record decisions

## Status

Accepted, 2026-12-25.

## Context

FreeGaN will take many choices over its phases. Students and new contributors must be able to find out why the kit is the way it is.

## Decision

We record each important decision as an architecture decision record (ADR) in `docs/decisions/`. An ADR has a title, a status, a context, a decision, and its consequences. The file name starts with the next free four-digit number.

We do not rewrite an accepted ADR. A new ADR replaces it, and the old one gets the status "Replaced by" with the new number.

`OPEN_QUESTIONS.md` holds the questions that nobody has decided yet.

## Consequences

- A reader can find the reason for a decision without the people who made it.
- A pull request that makes an important choice must include an ADR.
