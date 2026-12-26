# FreeGaN

FreeGaN is an open, predictive process design kit (PDK) for gallium nitride on silicon (GaN-on-Si). It is for education, research, and open-source EDA. FreeGaN is not a real fab process. You cannot manufacture a chip with it.

[![CI](https://github.com/muonide/freegan/actions/workflows/ci.yml/badge.svg)](https://github.com/muonide/freegan/actions/workflows/ci.yml)
**Early development.** The kit has the source of its transistor model, but no fitted model values, design rules, layouts, or cells yet.

## License

| Paths | License |
|---|---|
| `docs/` | Creative Commons Attribution 4.0, see [LICENSE-docs](LICENSE-docs) |
| `models/mvsg/`, except `build.sh`, `make_variants.py` and `README.md` | Educational Community License 2.0, see [models/mvsg/LICENSE](models/mvsg/LICENSE) |
| All other paths | Apache License 2.0, see [LICENSE](LICENSE) |

The tools in the container keep their own licenses.

## The no-NDA rule

> FreeGaN contains only public information. Do not contribute material that came from a non-disclosure agreement, a foundry PDK, a confidential document, or an internal company source. This includes numbers, rules, layouts, and model parameters. If you are not sure, ask before you submit.

[CONTRIBUTING.md](CONTRIBUTING.md) has the other rules.

## Run the checks

You need Python 3.11 or later.

```bash
pip install -r requirements.txt
python tools/check_provenance.py
pytest
```

## Run the container

The container holds every EDA tool at a fixed version. [TOOL_VERSIONS.md](TOOL_VERSIONS.md) lists the versions.

```bash
docker run --rm -it -v "$PWD:/work" "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)"
```

Then run the smoke tests in the container:

```bash
tests/smoke/run_smoke.sh
```

While the image is private, first run `docker login ghcr.io`. You can also build the image yourself. [docker/README.md](docker/README.md) tells you how.

## Plan

- [Development plan](docs/plan/freegan_plan.pdf)
- [Executive summary](docs/plan/freegan_exec_summary.pdf)
