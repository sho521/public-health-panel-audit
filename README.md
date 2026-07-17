# Public-Health Panel Structure and Completeness Audit

## Purpose

This repository is a self-contained technical audit of public-safe metadata from five U.S. public-health panel branches. It tests panel structure, expected-key construction, completeness metadata, source windows, and reproducibility. It does not audit substantive epidemiological results.

## What the Repository Demonstrates

- Relative-path loading with no upstream project dependency.
- Schema, controlled-vocabulary, jurisdiction, grain, and duplicate-key validation.
- Independent expected-grid construction using 50 states plus the District of Columbia.
- State-year and state-year-subgroup missing-key detection.
- Separate calculation of structural key coverage and complete-data share.
- Deterministic tables and Matplotlib figures from both a script and notebook.
- Automated tests and fresh-copy portability.

## Public Data Included

The `data/` directory contains only derived keys, branch definitions, source metadata, and completeness or reliability statuses. It contains no raw suicide, mental-health, unemployment, housing, policy, or demographic values; no model coefficients; and no credentials.

See `data/README.md` for row counts, grain, keys, provenance class, completeness rules, and claim boundaries.

## Panel Branches

| Branch | Grain | Observed period | Observed keys | Expected keys | Main caution |
|---|---|---:|---:|---:|---|
| Long suicide | state-year | 1999-2024 | 1,326 | 1,326 | CDC source regime changes after 2020 |
| Policy overlap | state-year | 2021-2022 | 102 | 102 | only two annual periods |
| BRFSS mental health | state-year | 2011-2024 | 714 | 714 | 709 meet the verified completeness rule |
| ACS subgroup unemployment | state-year | 2005-2024 | 969 | 1,020 | 2020 absent across all 51 jurisdictions |
| CDC suicide subgroup | state-year-subgroup | 1999-2020 | 15,708 | 15,708 | 13,338 have a nonmissing derived rate; reliability remains separate |

## Structural Key Coverage Versus Complete-Data Share

Structural key coverage is the share of expected state-year or state-year-subgroup keys that are present. Complete-data share is the share of observed keys meeting a branch-specific required-field rule verified in the upstream validation code.

A structural key can be present even when the associated analytical cell is incomplete, suppressed, unreliable, or otherwise not suitable for a particular model.

The CDC subgroup rule counts a key as complete when its derived crude rate is nonmissing. That rule does not certify reliability: 6,195 complete keys carry an unreliable-component flag. The audit preserves that distinction.

## Reproduction Instructions

Python 3.11 is the validated major/minor version.

```bash
python -m pip install -r requirements.txt
python notebooks/01_panel_architecture_audit.py
python -m jupyter nbconvert --execute --to notebook --inplace notebooks/01_panel_architecture_audit.ipynb
PYTHONDONTWRITEBYTECODE=1 pytest -q
```

Each command may be run from the repository root. The script also resolves the repository when launched from a child directory.

## Repository Structure

```text
data/                 public-safe definitions, keys, status metadata, and sources
figures/              generated structural and completeness figures
notebooks/            executable notebook and Python audit module
outputs/              independently reconstructed audit tables
tests/                schema, coverage, branch, hygiene, and portability tests
figure_notes.md       metric definitions, captions, limitations, and alt text
methods_appendix.md   expected-grid and completeness methodology
technical_claim_manifest.csv
```

## Main Outputs

- `outputs/panel_integrity_summary.csv` separates structural key metrics from complete-data metrics.
- `outputs/missing_key_summary.csv` reports missing keys, entire missing years or jurisdictions, rules, and verified reasons.
- `technical_claim_manifest.csv` maps each public claim to an output, source, calculation, status, and caveat.

## Figures

- `figures/panel_coverage_timeline.png` shows branch windows, grains, key counts, and the branch-specific CDC regime break.
- `figures/key_coverage_vs_complete_share.png` compares percentage-based structural coverage with complete-data share.

The former observed-versus-balanced row-count figure is intentionally excluded because branches have different grains and absolute row counts are not directly comparable.

## Methods Summary

The audit creates expected keys from a canonical 51-jurisdiction list, each branch's declared year range, and, for the CDC subgroup branch, a verified 14-key subgroup universe. It compares this grid with unique public keys, detects duplicates and missing combinations, then counts key-level completeness statuses produced from documented upstream required-field rules.

## Known Limitations

- Public inputs are derived metadata, not an independent re-ingestion of agency source files.
- Completeness rules are branch-specific and do not imply fitness for every model.
- The CDC subgroup completeness rule does not override unreliable-component flags.
- The long suicide branch changes CDC source regime after 2020.
- The ACS expected grid exposes 2020 as a documented structural gap.
- The repository does not reproduce regressions, coefficients, uncertainty estimates, or causal effects.
- Raw-data redistribution rights are outside this package; no raw outcomes are included.

## Authorship and AI-Assistance Disclosure

This technical demonstration was assembled under project-owner direction with AI-assisted coding and documentation support. The project owner is responsible for reviewing the source choices, interpretations, and release boundaries. Task-level provenance is maintained outside the public repository.

## Release Status

This repository is a technical research-workflow demonstration. It is not a peer-reviewed publication and does not reproduce causal estimates. The packaged files pass the documented script, notebook, test, path-safety, and fresh-copy checks. License status is stated separately in `LICENSE_STATUS.md`.

