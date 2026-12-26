# Open questions

These points were not clear in the Phase 0 specification. Each one gives the reading that the repository uses now. The owner decides.

## 1. Who does a Code of Conduct report go to?

The Contributor Covenant needs a contact. **Now:** `CODE_OF_CONDUCT.md` points to the owner's GitHub profile. A private address is better before the repository gets outside contributors.

## 2. Who signs off commits that an AI tool makes?

A DCO sign-off is a statement by a person. **Now:** the commits of the first Phase 0 change have the sign-off of the tool's git identity. This passes the CI check, but it is not a statement by a person. The owner can add their own sign-off when they merge.

## 3. Must a reported value have a location?

The specification requires `location` only for digitized values. **Now:** the checker follows this. A reported value without a table, figure, or page is hard to check, so a stricter rule makes sense for Phase 1.

## 4. Which OPEN items block Phase 1?

The specification asks for the list but does not give it. **Answer, 2026-12-26:** the owner fixed the three items that block the v0.1 preview. `docs/spec/process_spec.md` has the values and the reasons.

## 5. Must CI use the strict mode of the provenance checker?

The specification runs the checker in CI without `--strict`, but check G0.5 needs `--strict` on the seed data. **Now:** the `provenance` job runs without it, and a unit test runs the seed data with it.

## 6. Which extra files are allowed?

The layout in the specification does not list some files that the tools need. **Now:** the repository also has `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, the settings files of the linters, `.gitignore`, `container.yml`, two helper scripts in `docker/`, and `tests/test_new_gate_record.py`.
