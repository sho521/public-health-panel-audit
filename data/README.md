# Public Data Documentation

These files contain derived structural keys, status metadata, and source descriptions. They contain no substantive outcome, exposure, covariate, coefficient, or individual-level values.

| File | Rows | Grain / primary key | Source type | Values included | Completeness definition | Redistribution status |
|---|---:|---|---|---|---|---|
| `canonical_jurisdictions.csv` | 51 | one row per jurisdiction; `jurisdiction` | reference metadata | state or federal-district labels | not applicable | public-safe derived reference list |
| `panel_definitions_public.csv` | 5 | one row per branch; `branch` | derived configuration metadata | periods, grain, rules, source breaks | stores the verified rule text and status | public-safe derived metadata |
| `panel_keys_public.csv` | 18,819 | state-year or state-year-subgroup; branch-specific composite key | derived key and status metadata | keys, grain, completeness status, reliability status, source regime | key-level result of each documented required-field rule | public-safe derived metadata; no raw outcome values |
| `subgroup_key_universe_public.csv` | 14 | one row per subgroup key; `branch + subgroup_key` | derived reference metadata | subgroup labels only | not applicable | public-safe derived metadata |
| `source_inventory_public.csv` | 12 | one row per source family; `source_name` | derived source metadata | source windows, retrieval class, risks, limitations | source-specific narrative only | public-safe metadata; upstream source terms still apply |

## File-Level Claim Boundaries

`canonical_jurisdictions.csv` supports the expected 50-state-plus-DC universe. It cannot support claims about whether an outcome is observed or usable.

`panel_definitions_public.csv` supports declared periods, grains, expected-grid rules, required-field rules, and source-break descriptions. It cannot prove that the observed key table conforms; the audit code performs that comparison.

`panel_keys_public.csv` supports unique-key counts, duplicate checks, observed periods, actual jurisdictions, completeness counts, reliability-flag counts, and source-regime checks. It cannot support outcome levels, trends, associations, model estimates, or effects because those values are excluded.

`subgroup_key_universe_public.csv` supports the verified 14-key full-index construction. It cannot establish that every subgroup cell is observed, complete, or reliable.

`source_inventory_public.csv` supports source-family, window, continuity-risk, and limitation descriptions. It does not redistribute source data or independently prove every agency value.

## Status Encoding

`completeness_status` is `complete` or `incomplete` under the branch's verified required-field rule. The audit code also supports `unresolved` when no verified rule exists; no included branch is unresolved.

`reliability_status` is `not_assessed` outside the CDC subgroup branch. CDC subgroup rows distinguish `not_observed_full_index_placeholder`, `unreliable_component_present`, and `no_unreliable_component_flag`.

The word `complete` must not be read as a universal fitness-for-use judgment. In particular, the CDC subgroup completeness rule is nonmissing derived crude rate, while reliability remains a separate flag.

## Provenance and Transformations

The public key table was derived from upstream panel keys and documented required-field null checks. Substantive values were discarded after producing key-level statuses. Branch definitions were transcribed from the upstream validation code, data dictionary, source inventory, and panel-construction documentation. Exact local path mapping and discrepancy logs are intentionally excluded from the public repository.

## Redistribution

No raw source files are included. The derived metadata are packaged for technical review, but no open-source reuse license is granted here; see `LICENSE_STATUS.md`. Anyone obtaining upstream agency data separately remains responsible for the applicable source terms.

