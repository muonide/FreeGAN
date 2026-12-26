# Contributing to FreeGaN

Thank you for your help. Read these rules before you open a pull request.

## The no-NDA rule

> FreeGaN contains only public information. Do not contribute material that came from a non-disclosure agreement, a foundry PDK, a confidential document, or an internal company source. This includes numbers, rules, layouts, and model parameters. If you are not sure, ask before you submit.

## Provenance

Every number in the kit must trace back to a public source.

1. Add the source to `provenance/sources.bib`.
2. Add a provenance entry to a file in `provenance/entries/`.
3. Point the parameter in `params/` to the provenance entry.
4. Run `python tools/check_provenance.py`.

[provenance/README.md](provenance/README.md) describes the formats.

## Sign your commits off

FreeGaN uses the [Developer Certificate of Origin](https://developercertificate.org/) (DCO). With a sign-off you state that you have the right to submit the change.

Add the `Signed-off-by:` line with this command:

```bash
git commit -s
```

CI checks every commit.

## AI assistance

You can use AI tools. State in the pull request description where AI tools wrote or changed code, decks, or docs. You are responsible for the whole change. The no-NDA rule and the provenance rule also apply to AI output.

## Style

- Write docs in simplified technical English. Use short sentences, active voice, and one instruction per sentence.
- Keep scripts small and readable. Students read this code.
- Give every script a `--help` option.

Run the lint checks before you push. They need Python and Node.js.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check
ruff format --check
yamllint --strict .
npx markdownlint-cli2@0.25.0
```

## Licenses

You license changes in `docs/` under CC BY 4.0, and all other changes under Apache 2.0.

## Conduct

Follow the [Code of Conduct](CODE_OF_CONDUCT.md).
