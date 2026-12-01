# AGENTS.md — RSI lab companion

## Single Source of Truth (HARD)

- **Text SoT — Live Google Docs:** Live Google Docs listed in [`docs/GDOC_IDS.json`](docs/GDOC_IDS.json) are the single source of truth for all chapter prose, headings, tables, and figures. Ken reviews Docs only.
- **Code SoT — GitHub (`kenhuangus/rsi-agent-lab`):** GitHub `main` is the single source of truth for all runnable code, schemas, tests, and CLI commands. Whenever code is fixed or changed on GitHub and that code appears in a chapter, reflect the exact change in the corresponding live Google Doc before claiming done (verify with `python scripts/verify_chapter_code_vs_github.py`).
- `manuscript/*.md` is **local staging** (gitignored). Markdown edits are not shipped until published.
- After any chapter prose/outline/figure/table/heading change, publish before claiming done:
  `python scripts/publish_chapter_to_gdoc.py --ch N`
  If H2s changed: `python scripts/build_master_toc.py`
- Never create replacement chapter Docs. Never commit chapter prose to GitHub.

## Packt citation rules

Chapter prose for this title follows [`docs/CITATION_RULES.md`](docs/CITATION_RULES.md):

- No end-of-chapter References/Sources section.
- First citation of a work in a chapter: canonical URL inline once.
- Same URL must not repeat in that chapter; later mentions use prose back-reference.
- Quantitative claims must exist in [`docs/VERIFIED_FACTS.md`](docs/VERIFIED_FACTS.md).

## Contracts lock

[`CONTRACTS.md`](CONTRACTS.md) defines the locked interfaces for this running lab.

- Do **not** change schemas under `schemas/` or the glossary/surface enum without Lead approval.
- Implementations live under `rsi_core/` and lab packages that import those schemas.
- Writes to ownership-manifest `locked` paths must raise `LockedPathError`.

## Lab conventions

- Python 3.11+, type hints, stub ML only (no real GPU/LoRA training).
- Prefer envelopes, gates, and hash-chained ledgers over invented benchmark numbers.
- Run tests with `pip install -e ".[dev]"` then `pytest -q`.
