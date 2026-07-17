# Methods Appendix

## Audit Scope

The audit tests public-safe panel metadata for structure, key coverage, complete-data status, source windows, and reproducibility. It does not validate outcome values, estimate models, or assess causal effects.

## Core Terms

**Structural key grid** is the expected Cartesian key set under a documented branch design. For state-year branches it is the canonical jurisdiction universe crossed with expected years. For the CDC subgroup branch it additionally crosses a verified subgroup-key universe.

**Observed structural keys** are unique keys present in `panel_keys_public.csv` at the branch grain.

**Expected structural keys** are keys reconstructed from `panel_definitions_public.csv`, `canonical_jurisdictions.csv`, and, where applicable, `subgroup_key_universe_public.csv`.

**Missing structural keys** are expected keys absent from the observed key set.

**Complete analytical cells** are observed keys meeting the branch-specific required-field rule documented below. This is narrower than structural presence and may be broader than model-specific usability.

**Suppressed or unreliable observations** are tracked separately where verified flags exist. A nonmissing derived value does not erase an upstream reliability flag.

**Source window** is the documented year interval used to construct the branch. **Source break** is a documented change in source branch, design, or continuity that affects interpretation.

## Canonical Geography

The expected universe is fixed at 50 states plus the District of Columbia. It is loaded from a 51-row public table and checked against an internal code constant. Expected grids never derive geography only from observed rows, so a jurisdiction missing in every year remains detectable.

## Branch Definitions

| Branch | Grain | Expected-year rule | Completeness rule |
|---|---|---|---|
| Long suicide | state-year | every year, 1999-2024 | crude and age-adjusted suicide rates both nonmissing |
| Policy overlap | state-year | every year, 2021-2022 | ERA1 expenditures, crude suicide rate, baseline housing burden, and annual unemployment all nonmissing |
| BRFSS mental health | state-year | every year, 2011-2024 | ever-depression prevalence, baseline housing burden, and annual unemployment all nonmissing |
| ACS subgroup unemployment | state-year | every year, 2005-2024 | two specified ACS subgroup unemployment fields and annual unemployment all nonmissing |
| CDC suicide subgroup | state-year-subgroup | every year, 1999-2020, crossed with 14 verified subgroup keys | derived subgroup crude suicide rate nonmissing |

These definitions reproduce the required-field lists in the upstream validation script. The public key table stores only the resulting status, not substantive values.

## Structural Coverage Calculation

For state-year branches:

```text
expected structural keys = 51 jurisdictions x expected year count
```

For the CDC subgroup branch:

```text
expected structural keys = 51 jurisdictions x 22 years x 14 subgroup keys
```

For every branch:

```text
missing structural keys = expected unique keys - observed unique keys
key coverage percent = observed unique keys / expected unique keys x 100
structurally complete key grid = missing structural keys == 0
```

The code uses set-equivalent merges at the declared grain and rejects duplicate structural keys.

## Complete-Data Calculation

For branches with a verified rule:

```text
complete-data share = observed keys meeting the rule / observed structural keys x 100
```

Structural coverage is never substituted for complete-data share. The ACS branch illustrates the reverse-denominator distinction: its observed rows are 100% complete under its required-field rule, while only 95% of the expected 2005-2024 structural grid is present.

The CDC subgroup branch illustrates a second distinction. Its full state-year-subgroup grid is present, 13,338 of 15,708 keys have a nonmissing derived crude rate, and 6,195 of those complete keys also carry an unreliable-component flag. Thus structural completeness, required-field completeness, and reliability are three separate properties.

## Subgroup Expected-Key Construction

The subgroup universe contains 14 verified keys: four age-only cells, two sex-only cells, and eight sex-by-coarse-age cells. Each key is present in the upstream full-index construction for every jurisdiction-year combination from 1999 through 2020. The expected grid therefore uses the documented Cartesian product rather than collapsing to state-year.

## Missingness Detection

The audit reports individual missing key examples, entire missing years, entire missing jurisdictions, and missing subgroup combinations. For the ACS branch, the set difference is exactly 51 state-year keys: every canonical jurisdiction in 2020. The official-source inventory documents the ACS B23001 window as 2005-2019 and 2021-2024 and describes 2020 as a comparability break.

## Source Windows and Breaks

- Long suicide: CDC WONDER overall export for 1999-2020 and a single-race branch for 2021-2024. The figure draws the break only on this row.
- Policy overlap: ERA1 annual data support only 2021-2022.
- BRFSS mental health: indicator-specific usable windows differ within 2011-2024.
- ACS subgroup unemployment: 2020 is absent from the 2005-2024 expected span.
- CDC suicide subgroup: stored subgroup data end in 2020; no post-2020 subgroup branch is represented.

## Reproducibility

The script and notebook read only files included in this repository, use relative-path discovery, overwrite deterministic outputs, and generate the same two CSVs and figures. Tests recompute formulas, inject missing-jurisdiction and duplicate-key cases, execute isolated script and notebook copies, and scan public files for private paths, credential placeholders, caches, and tracebacks.

## What the Audit Does Not Establish

- It does not independently re-ingest or reconcile agency raw files.
- It does not certify that a complete row is suitable for every analysis.
- It does not convert unreliable subgroup cells into reliable cells.
- It does not establish publication, peer-review, authorship, credential, or employment claims.
- It does not reproduce a regression coefficient, uncertainty interval, policy effect, or causal estimate.

