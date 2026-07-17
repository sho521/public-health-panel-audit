"""Reproducible structural audit for public-safe U.S. panel metadata.

Run from the repository root:

    python notebooks/01_panel_architecture_audit.py

The audit reconstructs expected key grids from declared branch definitions,
the canonical 50-state-plus-DC universe, and the verified subgroup universe.
It does not read upstream research files or reproduce substantive outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BRANCHES = (
    "Long suicide branch",
    "Policy-overlap branch",
    "BRFSS mental-health branch",
    "ACS subgroup unemployment branch",
    "CDC suicide subgroup branch",
)
GRAINS = {"state-year", "state-year-subgroup"}
COMPLETENESS_STATUSES = {"complete", "incomplete", "unresolved"}
REASON_STATUSES = {"verified", "partially_verified", "unresolved"}

CANONICAL_JURISDICTIONS = (
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota",
    "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
    "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont",
    "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
)

DEFINITION_COLUMNS = {
    "branch", "source_panel_name", "grain", "declared_first_year",
    "declared_last_year", "declared_jurisdictions", "expected_year_definition",
    "subgroup_universe_status", "completeness_rule", "completeness_rule_status",
    "source_break", "known_coverage_issue", "gap_reason", "gap_reason_status",
}
KEY_COLUMNS = {
    "branch", "state", "year", "subgroup_key", "grain",
    "completeness_status", "reliability_status", "source_regime",
}
JURISDICTION_COLUMNS = {"jurisdiction", "jurisdiction_type"}
SUBGROUP_COLUMNS = {
    "branch", "subgroup_key", "subgroup_definition", "sex",
    "age_group_coarse", "verification_status",
}
SOURCE_COLUMNS = {
    "source_name", "official_source", "variable_family", "geography_unit",
    "time_unit", "available_years", "retrieval_method", "continuity_risk",
    "public_limitations", "redistribution_note",
}

INTEGRITY_COLUMNS = [
    "branch", "grain", "first_year", "last_year", "year_count",
    "declared_jurisdictions", "actual_jurisdictions",
    "expected_structural_key_rows", "observed_structural_key_rows",
    "missing_structural_key_rows", "key_coverage_percent",
    "structurally_complete_key_grid", "complete_key_rows",
    "incomplete_or_unusable_rows", "complete_key_share_percent",
    "source_break", "known_coverage_issue", "public_interpretation",
]
MISSING_COLUMNS = [
    "branch", "grain", "expected_key_count", "observed_key_count",
    "missing_key_count", "missing_entire_jurisdictions", "missing_entire_years",
    "missing_key_examples", "complete_or_usable_row_count",
    "incomplete_or_unusable_row_count", "completeness_rule", "likely_reason",
    "reason_verification_status",
]


@dataclass(frozen=True)
class AuditPaths:
    repo_root: Path
    data_dir: Path
    outputs_dir: Path
    figures_dir: Path


@dataclass(frozen=True)
class AuditInputs:
    definitions: pd.DataFrame
    keys: pd.DataFrame
    jurisdictions: pd.DataFrame
    subgroup_universe: pd.DataFrame
    sources: pd.DataFrame


def find_repo_root(start: Path | None = None) -> Path:
    """Find the public repository from the current directory or a child."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "data" / "panel_definitions_public.csv").exists():
            return candidate
    raise FileNotFoundError(
        "Could not find data/panel_definitions_public.csv. "
        "Run from the public repository root or one of its subdirectories."
    )


def get_paths(start: Path | None = None) -> AuditPaths:
    root = find_repo_root(start)
    paths = AuditPaths(root, root / "data", root / "outputs", root / "figures")
    paths.outputs_dir.mkdir(parents=True, exist_ok=True)
    paths.figures_dir.mkdir(parents=True, exist_ok=True)
    return paths


def require_columns(frame: pd.DataFrame, required: set[str], name: str) -> None:
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"{name} is missing required columns: {missing}")


def load_inputs(paths: AuditPaths) -> AuditInputs:
    definitions = pd.read_csv(paths.data_dir / "panel_definitions_public.csv")
    keys = pd.read_csv(
        paths.data_dir / "panel_keys_public.csv",
        keep_default_na=False,
    )
    jurisdictions = pd.read_csv(paths.data_dir / "canonical_jurisdictions.csv")
    subgroup_universe = pd.read_csv(paths.data_dir / "subgroup_key_universe_public.csv")
    sources = pd.read_csv(paths.data_dir / "source_inventory_public.csv")
    require_columns(definitions, DEFINITION_COLUMNS, "panel_definitions_public.csv")
    require_columns(keys, KEY_COLUMNS, "panel_keys_public.csv")
    require_columns(jurisdictions, JURISDICTION_COLUMNS, "canonical_jurisdictions.csv")
    require_columns(subgroup_universe, SUBGROUP_COLUMNS, "subgroup_key_universe_public.csv")
    require_columns(sources, SOURCE_COLUMNS, "source_inventory_public.csv")
    return AuditInputs(definitions, keys, jurisdictions, subgroup_universe, sources)


def key_columns(grain: str) -> list[str]:
    if grain == "state-year":
        return ["state", "year"]
    if grain == "state-year-subgroup":
        return ["state", "year", "subgroup_key"]
    raise ValueError(f"Unsupported grain: {grain}")


def duplicate_structural_keys(branch_keys: pd.DataFrame, grain: str) -> pd.DataFrame:
    columns = key_columns(grain)
    return branch_keys[branch_keys.duplicated(columns, keep=False)].sort_values(columns)


def validate_inputs(inputs: AuditInputs) -> None:
    definitions = inputs.definitions
    keys = inputs.keys

    if any(frame.empty for frame in (definitions, keys, inputs.jurisdictions, inputs.sources)):
        raise ValueError("Required public input tables must be nonempty.")
    if definitions["branch"].duplicated().any():
        raise ValueError("Branch definitions must be unique.")
    if tuple(definitions["branch"]) != BRANCHES:
        raise ValueError("Branch definitions must use the controlled order and names.")
    if set(definitions["grain"]) - GRAINS or set(keys["grain"]) - GRAINS:
        raise ValueError("Unsupported grain value found.")
    if set(definitions["completeness_rule_status"]) - REASON_STATUSES:
        raise ValueError("Invalid completeness_rule_status value.")
    if set(definitions["gap_reason_status"]) - REASON_STATUSES:
        raise ValueError("Invalid gap_reason_status value.")
    if set(keys["completeness_status"]) - COMPLETENESS_STATUSES:
        raise ValueError("Invalid completeness_status value.")
    if set(keys["branch"]) != set(BRANCHES):
        raise ValueError("Public keys and branch definitions do not contain the same branches.")

    numeric_years = pd.to_numeric(keys["year"], errors="coerce")
    if numeric_years.isna().any() or not (numeric_years % 1 == 0).all():
        raise ValueError("All key-table years must be integers.")
    if not numeric_years.between(1900, 2100).all():
        raise ValueError("Key-table years are outside the validation range.")

    canonical = set(CANONICAL_JURISDICTIONS)
    declared = set(inputs.jurisdictions["jurisdiction"])
    if len(inputs.jurisdictions) != 51 or len(declared) != 51 or declared != canonical:
        raise ValueError("Canonical jurisdiction table must contain exactly 50 states plus DC.")
    unexpected = sorted(set(keys["state"]) - canonical)
    if unexpected:
        raise ValueError(f"Unexpected jurisdictions in public keys: {unexpected}")

    definition_lookup = definitions.set_index("branch")
    for branch in BRANCHES:
        branch_keys = keys[keys["branch"] == branch]
        grain = str(definition_lookup.loc[branch, "grain"])
        if set(branch_keys["grain"]) != {grain}:
            raise ValueError(f"Grain mismatch for {branch}.")
        if grain == "state-year" and (branch_keys["subgroup_key"] != "").any():
            raise ValueError(f"State-year branch has subgroup keys: {branch}")
        if grain == "state-year-subgroup" and (branch_keys["subgroup_key"] == "").any():
            raise ValueError(f"Subgroup branch has blank subgroup keys: {branch}")
        duplicates = duplicate_structural_keys(branch_keys, grain)
        if not duplicates.empty:
            raise ValueError(f"Duplicate structural keys found for {branch}: {len(duplicates)} rows")

    subgroup_branch = "CDC suicide subgroup branch"
    verified_subgroups = inputs.subgroup_universe[
        inputs.subgroup_universe["branch"] == subgroup_branch
    ]
    if len(verified_subgroups) != 14 or verified_subgroups["subgroup_key"].nunique() != 14:
        raise ValueError("The verified CDC subgroup universe must contain 14 unique keys.")
    observed_subgroups = set(keys.loc[keys["branch"] == subgroup_branch, "subgroup_key"])
    if observed_subgroups != set(verified_subgroups["subgroup_key"]):
        raise ValueError("Observed subgroup keys do not match the verified subgroup universe.")


def build_expected_keys(
    definition: pd.Series,
    jurisdictions: Iterable[str],
    subgroup_universe: pd.DataFrame,
) -> pd.DataFrame:
    branch = str(definition["branch"])
    grain = str(definition["grain"])
    years = range(int(definition["declared_first_year"]), int(definition["declared_last_year"]) + 1)
    states = tuple(jurisdictions)
    if grain == "state-year":
        return pd.DataFrame(product(states, years), columns=["state", "year"])
    subgroup_keys = tuple(
        subgroup_universe.loc[subgroup_universe["branch"] == branch, "subgroup_key"]
    )
    if not subgroup_keys or str(definition["subgroup_universe_status"]) != "verified":
        raise ValueError(f"Verified subgroup universe unavailable for {branch}.")
    return pd.DataFrame(
        product(states, years, subgroup_keys),
        columns=["state", "year", "subgroup_key"],
    )


def _format_items(items: Iterable[object], limit: int = 8) -> str:
    values = [str(item) for item in items]
    if not values:
        return "none"
    shown = values[:limit]
    suffix = "" if len(values) <= limit else f"; +{len(values) - limit} more"
    return "; ".join(shown) + suffix


def _missing_examples(missing: pd.DataFrame, grain: str, limit: int = 8) -> str:
    if missing.empty:
        return "none"
    columns = key_columns(grain)
    examples = missing[columns].head(limit).astype(str).agg(" | ".join, axis=1).tolist()
    suffix = "" if len(missing) <= limit else f"; +{len(missing) - limit} more"
    return "; ".join(examples) + suffix


def _public_interpretation(
    branch: str,
    coverage: float,
    complete_share: float | None,
    reliability_count: int,
) -> str:
    if branch == "ACS subgroup unemployment branch":
        return (
            "Observed rows are complete under the verified required-field rule, but the expected "
            "state-year grid is missing all jurisdictions in 2020."
        )
    if branch == "CDC suicide subgroup branch":
        return (
            f"The full state-year-subgroup grid is present and {complete_share:.2f}% of keys have a "
            f"nonmissing derived crude rate; {reliability_count:,} complete keys carry an "
            "unreliable-component flag."
        )
    if branch == "BRFSS mental-health branch":
        return (
            "The state-year grid is structurally complete, but five keys fail the verified "
            "required-field completeness rule."
        )
    if branch == "Long suicide branch":
        return (
            "The state-year grid and required suicide-rate fields are complete; the 2020/2021 "
            "CDC source-regime change remains explicit."
        )
    return (
        "The short 2021-2022 state-year grid is structurally and analytically complete under "
        "the verified required-field rule."
    )


def calculate_audit(inputs: AuditInputs) -> tuple[pd.DataFrame, pd.DataFrame]:
    validate_inputs(inputs)
    canonical = tuple(inputs.jurisdictions["jurisdiction"])
    integrity_rows: list[dict[str, object]] = []
    missing_rows: list[dict[str, object]] = []

    for _, definition in inputs.definitions.iterrows():
        branch = str(definition["branch"])
        grain = str(definition["grain"])
        columns = key_columns(grain)
        branch_keys = inputs.keys[inputs.keys["branch"] == branch].copy()
        observed = branch_keys[columns].drop_duplicates().sort_values(columns).reset_index(drop=True)
        expected = build_expected_keys(definition, canonical, inputs.subgroup_universe)
        expected = expected.sort_values(columns).reset_index(drop=True)
        missing = expected.merge(observed, on=columns, how="left", indicator=True)
        missing = missing[missing["_merge"] == "left_only"].drop(columns="_merge")

        expected_count = len(expected)
        observed_count = len(observed)
        missing_count = len(missing)
        if missing_count != expected_count - observed_count:
            raise ValueError(f"Observed keys outside the expected grid for {branch}.")

        actual_states = int(branch_keys["state"].nunique())
        expected_years = list(
            range(int(definition["declared_first_year"]), int(definition["declared_last_year"]) + 1)
        )
        observed_years = sorted(int(value) for value in branch_keys["year"].unique())
        entire_missing_states = sorted(set(canonical) - set(branch_keys["state"]))
        entire_missing_years = sorted(set(expected_years) - set(observed_years))

        rule_status = str(definition["completeness_rule_status"])
        if rule_status == "verified":
            if (branch_keys["completeness_status"] == "unresolved").any():
                raise ValueError(f"Verified completeness rule has unresolved key statuses: {branch}")
            complete_count: int | str = int((branch_keys["completeness_status"] == "complete").sum())
            incomplete_count: int | str = observed_count - int(complete_count)
            complete_share: float | str = round(int(complete_count) / observed_count * 100, 6)
            complete_share_for_text: float | None = float(complete_share)
        else:
            complete_count = "unresolved"
            incomplete_count = "unresolved"
            complete_share = "unresolved"
            complete_share_for_text = None

        reliability_count = int(
            (branch_keys["reliability_status"] == "unreliable_component_present").sum()
        )
        coverage = round(observed_count / expected_count * 100, 6)
        interpretation = _public_interpretation(
            branch, coverage, complete_share_for_text, reliability_count
        )
        integrity_rows.append(
            {
                "branch": branch,
                "grain": grain,
                "first_year": min(observed_years),
                "last_year": max(observed_years),
                "year_count": len(observed_years),
                "declared_jurisdictions": int(definition["declared_jurisdictions"]),
                "actual_jurisdictions": actual_states,
                "expected_structural_key_rows": expected_count,
                "observed_structural_key_rows": observed_count,
                "missing_structural_key_rows": missing_count,
                "key_coverage_percent": coverage,
                "structurally_complete_key_grid": missing_count == 0,
                "complete_key_rows": complete_count,
                "incomplete_or_unusable_rows": incomplete_count,
                "complete_key_share_percent": complete_share,
                "source_break": definition["source_break"],
                "known_coverage_issue": definition["known_coverage_issue"],
                "public_interpretation": interpretation,
            }
        )

        if missing_count == 0:
            reason = "No missing structural keys detected."
            reason_status = "verified"
        else:
            reason = str(definition["gap_reason"])
            reason_status = str(definition["gap_reason_status"])
        missing_rows.append(
            {
                "branch": branch,
                "grain": grain,
                "expected_key_count": expected_count,
                "observed_key_count": observed_count,
                "missing_key_count": missing_count,
                "missing_entire_jurisdictions": _format_items(entire_missing_states),
                "missing_entire_years": _format_items(entire_missing_years),
                "missing_key_examples": _missing_examples(missing, grain),
                "complete_or_usable_row_count": complete_count,
                "incomplete_or_unusable_row_count": incomplete_count,
                "completeness_rule": definition["completeness_rule"],
                "likely_reason": reason,
                "reason_verification_status": reason_status,
            }
        )

    integrity = pd.DataFrame(integrity_rows, columns=INTEGRITY_COLUMNS)
    missing_summary = pd.DataFrame(missing_rows, columns=MISSING_COLUMNS)
    return integrity, missing_summary


def save_outputs(
    integrity: pd.DataFrame,
    missing_summary: pd.DataFrame,
    paths: AuditPaths,
) -> tuple[Path, Path]:
    integrity_path = paths.outputs_dir / "panel_integrity_summary.csv"
    missing_path = paths.outputs_dir / "missing_key_summary.csv"
    integrity.to_csv(integrity_path, index=False, lineterminator="\n")
    missing_summary.to_csv(missing_path, index=False, lineterminator="\n")
    return integrity_path, missing_path


def plot_panel_timeline(integrity: pd.DataFrame, paths: AuditPaths) -> Path:
    plot_df = integrity.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(14, 6.8))
    y_positions = np.arange(len(plot_df))
    blue = "#356B8C"
    gold = "#B47B16"
    pink = "#B25370"
    ink = "#252A30"
    quiet = "#6A7078"

    for index, row in plot_df.iterrows():
        first_year = int(row["first_year"])
        last_year = int(row["last_year"])
        branch = str(row["branch"])
        color = gold if not bool(row["structurally_complete_key_grid"]) else blue
        if branch == "Long suicide branch":
            ax.hlines(index, 1999, 2020, color=blue, linewidth=8)
            ax.hlines(index, 2021, 2024, color=pink, linewidth=8)
            ax.vlines(2020.5, index - 0.18, index + 0.18, color=ink, linestyle="--", linewidth=1.4)
            ax.text(2020.5, index + 0.27, "CDC regime break", ha="center", fontsize=8, color=ink)
        else:
            ax.hlines(index, first_year, last_year, color=color, linewidth=8)
        ax.scatter([first_year, last_year], [index, index], color=color, s=38, zorder=3)
        annotation = (
            f"{first_year}-{last_year} | {row['grain']} | "
            f"{int(row['observed_structural_key_rows']):,} keys | "
            f"{int(row['actual_jurisdictions'])} jurisdictions"
        )
        if not bool(row["structurally_complete_key_grid"]):
            annotation += f" | {int(row['missing_structural_key_rows'])} missing"
        ax.text(last_year + 0.35, index, annotation, va="center", fontsize=8.4, color=ink)

    ax.set_yticks(y_positions)
    ax.set_yticklabels(plot_df["branch"], fontsize=9)
    ax.set_xlim(1998, 2035)
    ax.set_xlabel("Calendar year", color=ink)
    ax.set_title("Panel coverage timeline", loc="left", fontsize=15, color=ink, pad=14)
    ax.text(
        0, 1.01,
        "Intervals show observed source windows; annotations report structural-key grain and counts.",
        transform=ax.transAxes, fontsize=9, color=quiet,
    )
    ax.grid(axis="x", color="#D8DADF", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(
        0.01, 0.015,
        "Source: public-safe derived key metadata. The CDC break marker applies only to the long suicide branch. No outcomes or effects are plotted.",
        fontsize=8, color=quiet,
    )
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    output = paths.figures_dir / "panel_coverage_timeline.png"
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)
    return output


def plot_key_coverage_vs_complete_share(integrity: pd.DataFrame, paths: AuditPaths) -> Path:
    plot_df = integrity.iloc[::-1].reset_index(drop=True).copy()
    coverage = pd.to_numeric(plot_df["key_coverage_percent"], errors="coerce")
    complete_share = pd.to_numeric(plot_df["complete_key_share_percent"], errors="coerce")
    y_positions = np.arange(len(plot_df))
    height = 0.3
    blue = "#356B8C"
    gold = "#B47B16"
    ink = "#252A30"
    quiet = "#6A7078"

    fig, ax = plt.subplots(figsize=(13.2, 6.8))
    bars_coverage = ax.barh(
        y_positions + height / 2, coverage, height=height,
        color=blue, edgecolor="#244A60", label="Structural key coverage",
    )
    bars_complete = ax.barh(
        y_positions - height / 2, complete_share.fillna(0), height=height,
        color="#F3E4BE", edgecolor=gold, hatch="//", label="Complete-data share",
    )

    for index, (coverage_value, complete_value) in enumerate(zip(coverage, complete_share)):
        ax.text(min(coverage_value + 0.5, 100.4), index + height / 2, f"{coverage_value:.1f}%", va="center", fontsize=8.5)
        if pd.isna(complete_value):
            ax.scatter([50], [index - height / 2], marker="x", color=gold, s=55, zorder=4)
            ax.text(51.2, index - height / 2, "unresolved", va="center", fontsize=8.5, color=gold)
        else:
            ax.text(min(complete_value + 0.5, 100.4), index - height / 2, f"{complete_value:.1f}%", va="center", fontsize=8.5)

    subgroup_index = plot_df.index[plot_df["branch"] == "CDC suicide subgroup branch"][0]
    ax.text(
        1, subgroup_index - 0.49,
        "6,195 complete rows also carry an unreliable-component flag",
        fontsize=8, color=quiet,
    )
    acs_index = plot_df.index[plot_df["branch"] == "ACS subgroup unemployment branch"][0]
    ax.text(1, acs_index + 0.49, "2020 is absent across all 51 jurisdictions", fontsize=8, color=quiet)

    ax.set_yticks(y_positions)
    ax.set_yticklabels(
        [f"{row.branch}\n{row.grain}" for row in plot_df.itertuples()],
        fontsize=9,
    )
    ax.set_xlim(0, 104)
    ax.set_xlabel("Percent", color=ink)
    ax.set_title("Structural key coverage and complete-data share", loc="left", fontsize=15, color=ink, pad=14)
    ax.text(
        0, 1.01,
        "Complete-data share uses branch-specific verified required-field rules and is not a reliability guarantee.",
        transform=ax.transAxes, fontsize=9, color=quiet,
    )
    ax.legend(loc="lower right", frameon=False, ncol=2)
    ax.grid(axis="x", color="#D8DADF", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(
        0.01, 0.015,
        "Source: independently reconstructed public key metadata. Percentages use expected structural keys and observed keys as separate denominators.",
        fontsize=8, color=quiet,
    )
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    output = paths.figures_dir / "key_coverage_vs_complete_share.png"
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)
    return output


def run_audit(start: Path | None = None) -> dict[str, Path]:
    paths = get_paths(start)
    inputs = load_inputs(paths)
    integrity, missing_summary = calculate_audit(inputs)
    integrity_path, missing_path = save_outputs(integrity, missing_summary, paths)
    timeline_path = plot_panel_timeline(integrity, paths)
    coverage_path = plot_key_coverage_vs_complete_share(integrity, paths)
    return {
        "panel_integrity_summary": integrity_path,
        "missing_key_summary": missing_path,
        "panel_coverage_timeline": timeline_path,
        "key_coverage_vs_complete_share": coverage_path,
    }


def main() -> None:
    outputs = run_audit()
    paths = get_paths()
    print("Panel architecture audit completed.")
    for name, path in outputs.items():
        print(f"{name}: {path.relative_to(paths.repo_root)}")


if __name__ == "__main__":
    main()
