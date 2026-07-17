# Figure Notes

## `figures/panel_coverage_timeline.png`

- **Question answered:** Which source windows and structural grains are represented, and where is a documented branch-specific break or incomplete grid?
- **Grain:** one plotted row per panel branch; annotations state state-year or state-year-subgroup.
- **Input file:** `outputs/panel_integrity_summary.csv` generated from public key and definition tables.
- **Metric definition:** observed first and last year, observed unique structural keys, and actual jurisdictions.
- **Calculation:** branch keys are deduplicated at their declared grain; first and last observed years and jurisdiction counts are then recalculated.
- **Interpretation:** the branches have different windows. The long suicide branch changes CDC regime after 2020, and the ACS branch has an incomplete expected grid.
- **Limitation:** an interval does not imply that every analytical cell is complete or reliable.
- **Source-break note:** the short dashed 2020/2021 marker applies only to the long suicide row. The subgroup branch ends at 2020 and has no post-2020 segment.
- **Completeness note:** completeness percentages are intentionally left to the comparison figure.
- **Suggested LinkedIn use:** methods-focused portfolio evidence with the public-safe caption and alt text.
- **Suggested portfolio use:** architecture overview before the integrity table.
- **Alt text:** Horizontal timeline with five rows. Long suicide spans 1999-2024 and is split at a CDC regime change between 2020 and 2021. Policy overlap spans 2021-2022. BRFSS mental health spans 2011-2024. ACS subgroup unemployment spans 2005-2024 but is annotated with 51 missing structural keys. CDC suicide subgroup spans 1999-2020. Each row states grain, observed key count, and 51 jurisdictions.
- **Public-safe caption:** Observed windows and structural-key grains for five U.S. panel branches. The CDC regime marker is branch-specific; the figure shows metadata rather than outcome values or effects.

## `figures/key_coverage_vs_complete_share.png`

- **Question answered:** How does structural key coverage differ from branch-specific complete-data share?
- **Grain:** one percentage pair per branch; branch labels include grain.
- **Input file:** `outputs/panel_integrity_summary.csv`.
- **Metric definition:** structural coverage is observed unique keys divided by expected keys. Complete-data share is complete observed keys divided by observed keys under the documented branch rule.
- **Calculation:** expected keys come from 51 canonical jurisdictions, declared years, and 14 subgroup keys where applicable; complete counts come from key-level statuses.
- **Interpretation:** ACS has 95% structural coverage but 100% completeness among observed rows. BRFSS has 100% structural coverage but 99.3% complete-data share. CDC subgroup has 100% structural coverage but 84.9% complete-data share.
- **Limitation:** the CDC subgroup completeness rule is a nonmissing derived rate, not a reliability guarantee.
- **Source-break note:** source regimes are not encoded in this percentage chart; see the timeline and methods appendix.
- **Completeness note:** 6,195 CDC subgroup keys counted as complete also carry an unreliable-component flag. The chart annotates this separately.
- **Suggested LinkedIn use:** concise visual evidence that panel presence and analytical completeness use different denominators.
- **Suggested portfolio use:** pair with `outputs/panel_integrity_summary.csv` and the completeness-rule table.
- **Alt text:** Horizontal paired bars from zero to 100 percent for five branches. Long suicide and policy overlap are 100 percent for both metrics. BRFSS is 100 percent structural and 99.3 percent complete. ACS is 95 percent structural and 100 percent complete among observed rows, with 2020 absent. CDC subgroup is 100 percent structural and 84.9 percent complete, with a note that 6,195 complete rows carry an unreliable-component flag.
- **Public-safe caption:** Structural key coverage and complete-data share use different denominators and answer different questions. Complete status follows branch-specific required-field rules and does not override reliability flags.

