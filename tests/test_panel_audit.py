from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import matplotlib.image as mpimg
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "notebooks" / "01_panel_architecture_audit.py"
SPEC = importlib.util.spec_from_file_location("panel_audit_tested", MODULE_PATH)
panel_audit = importlib.util.module_from_spec(SPEC)
sys.modules["panel_audit_tested"] = panel_audit
SPEC.loader.exec_module(panel_audit)


@pytest.fixture(scope="module")
def audit_inputs():
    paths = panel_audit.get_paths(ROOT)
    return panel_audit.load_inputs(paths)


@pytest.fixture(scope="module")
def audit_results(audit_inputs):
    return panel_audit.calculate_audit(audit_inputs)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_required_public_csv_schemas(audit_inputs) -> None:
    assert panel_audit.DEFINITION_COLUMNS.issubset(audit_inputs.definitions.columns)
    assert panel_audit.KEY_COLUMNS.issubset(audit_inputs.keys.columns)
    assert panel_audit.JURISDICTION_COLUMNS.issubset(audit_inputs.jurisdictions.columns)
    assert panel_audit.SUBGROUP_COLUMNS.issubset(audit_inputs.subgroup_universe.columns)
    assert panel_audit.SOURCE_COLUMNS.issubset(audit_inputs.sources.columns)


def test_controlled_branch_names_and_grains(audit_inputs) -> None:
    assert tuple(audit_inputs.definitions["branch"]) == panel_audit.BRANCHES
    assert set(audit_inputs.keys["branch"]) == set(panel_audit.BRANCHES)
    assert set(audit_inputs.definitions["grain"]) <= panel_audit.GRAINS
    assert set(audit_inputs.keys["grain"]) <= panel_audit.GRAINS


def test_year_fields_are_integers(audit_inputs) -> None:
    assert pd.api.types.is_integer_dtype(audit_inputs.keys["year"])
    assert pd.api.types.is_integer_dtype(audit_inputs.definitions["declared_first_year"])
    assert pd.api.types.is_integer_dtype(audit_inputs.definitions["declared_last_year"])


def test_no_duplicate_structural_keys(audit_inputs) -> None:
    definitions = audit_inputs.definitions.set_index("branch", drop=False)
    for branch in panel_audit.BRANCHES:
        branch_keys = audit_inputs.keys[audit_inputs.keys["branch"] == branch]
        grain = definitions.loc[branch, "grain"]
        assert panel_audit.duplicate_structural_keys(branch_keys, grain).empty


def test_duplicate_detector_finds_injected_key(audit_inputs) -> None:
    branch = "Long suicide branch"
    keys = audit_inputs.keys[audit_inputs.keys["branch"] == branch].copy()
    duplicated = pd.concat([keys, keys.iloc[[0]]], ignore_index=True)
    assert len(panel_audit.duplicate_structural_keys(duplicated, "state-year")) == 2


def test_canonical_jurisdiction_universe(audit_inputs) -> None:
    observed = set(audit_inputs.jurisdictions["jurisdiction"])
    assert len(observed) == 51
    assert observed == set(panel_audit.CANONICAL_JURISDICTIONS)
    assert "District of Columbia" in observed


def test_no_unexpected_territories(audit_inputs) -> None:
    territories = {"Puerto Rico", "Guam", "American Samoa", "U.S. Virgin Islands", "Northern Mariana Islands"}
    assert set(audit_inputs.keys["state"]).isdisjoint(territories)


def test_actual_jurisdictions_are_independently_counted(audit_inputs, audit_results) -> None:
    integrity, _ = audit_results
    for row in integrity.itertuples():
        actual = audit_inputs.keys.loc[
            audit_inputs.keys["branch"] == row.branch, "state"
        ].nunique()
        assert row.actual_jurisdictions == actual


def test_entire_missing_jurisdiction_is_detectable(audit_inputs) -> None:
    branch = "Policy-overlap branch"
    modified_keys = audit_inputs.keys[
        ~((audit_inputs.keys["branch"] == branch) & (audit_inputs.keys["state"] == "Alabama"))
    ].copy()
    modified = panel_audit.AuditInputs(
        audit_inputs.definitions,
        modified_keys,
        audit_inputs.jurisdictions,
        audit_inputs.subgroup_universe,
        audit_inputs.sources,
    )
    _, missing = panel_audit.calculate_audit(modified)
    row = missing[missing["branch"] == branch].iloc[0]
    assert int(row["missing_key_count"]) == 2
    assert row["missing_entire_jurisdictions"] == "Alabama"


def test_expected_and_observed_rows_are_recalculated(audit_inputs, audit_results) -> None:
    integrity, _ = audit_results
    definitions = audit_inputs.definitions.set_index("branch", drop=False)
    for row in integrity.itertuples():
        definition = definitions.loc[row.branch]
        expected = panel_audit.build_expected_keys(
            definition,
            audit_inputs.jurisdictions["jurisdiction"],
            audit_inputs.subgroup_universe,
        )
        branch_keys = audit_inputs.keys[audit_inputs.keys["branch"] == row.branch]
        observed = branch_keys[panel_audit.key_columns(row.grain)].drop_duplicates()
        assert row.expected_structural_key_rows == len(expected)
        assert row.observed_structural_key_rows == len(observed)


def test_coverage_formulas_and_ranges(audit_results) -> None:
    integrity, _ = audit_results
    expected_missing = integrity["expected_structural_key_rows"] - integrity["observed_structural_key_rows"]
    pd.testing.assert_series_equal(
        integrity["missing_structural_key_rows"], expected_missing, check_names=False
    )
    expected_percent = (
        integrity["observed_structural_key_rows"] / integrity["expected_structural_key_rows"] * 100
    ).round(6)
    pd.testing.assert_series_equal(
        integrity["key_coverage_percent"], expected_percent, check_names=False
    )
    assert integrity["key_coverage_percent"].between(0, 100).all()
    assert (
        integrity["structurally_complete_key_grid"]
        == integrity["missing_structural_key_rows"].eq(0)
    ).all()


def test_complete_share_uses_observed_denominator(audit_results) -> None:
    integrity, _ = audit_results
    expected = (
        integrity["complete_key_rows"] / integrity["observed_structural_key_rows"] * 100
    ).round(6)
    pd.testing.assert_series_equal(
        integrity["complete_key_share_percent"], expected, check_names=False
    )
    assert integrity["complete_key_share_percent"].between(0, 100).all()


def test_structural_coverage_is_not_substituted_for_complete_share(audit_results) -> None:
    integrity, _ = audit_results
    brfss = integrity[integrity["branch"] == "BRFSS mental-health branch"].iloc[0]
    subgroup = integrity[integrity["branch"] == "CDC suicide subgroup branch"].iloc[0]
    assert brfss["key_coverage_percent"] == 100
    assert brfss["complete_key_share_percent"] < 100
    assert subgroup["key_coverage_percent"] == 100
    assert subgroup["complete_key_share_percent"] < 100


def test_subgroup_expected_grid_uses_verified_subgroups(audit_results) -> None:
    integrity, _ = audit_results
    row = integrity[integrity["branch"] == "CDC suicide subgroup branch"].iloc[0]
    assert int(row["expected_structural_key_rows"]) == 51 * 22 * 14
    assert row["grain"] == "state-year-subgroup"


def test_acs_missing_year_behavior(audit_results) -> None:
    integrity, missing = audit_results
    row = integrity[integrity["branch"] == "ACS subgroup unemployment branch"].iloc[0]
    missing_row = missing[missing["branch"] == "ACS subgroup unemployment branch"].iloc[0]
    assert int(row["observed_structural_key_rows"]) == 969
    assert int(row["expected_structural_key_rows"]) == 1020
    assert int(row["missing_structural_key_rows"]) == 51
    assert missing_row["missing_entire_years"] == "2020"
    assert missing_row["missing_entire_jurisdictions"] == "none"
    assert missing_row["reason_verification_status"] == "verified"


def test_brfss_completeness_not_assumed_from_grid(audit_results) -> None:
    integrity, _ = audit_results
    row = integrity[integrity["branch"] == "BRFSS mental-health branch"].iloc[0]
    assert int(row["observed_structural_key_rows"]) == 714
    assert int(row["complete_key_rows"]) == 709
    assert int(row["incomplete_or_unusable_rows"]) == 5


def test_subgroup_reliability_limitation_remains_visible(audit_inputs, audit_results) -> None:
    subgroup_keys = audit_inputs.keys[
        audit_inputs.keys["branch"] == "CDC suicide subgroup branch"
    ]
    assert (subgroup_keys["reliability_status"] == "unreliable_component_present").sum() == 6195
    integrity, _ = audit_results
    text = integrity.loc[
        integrity["branch"] == "CDC suicide subgroup branch", "public_interpretation"
    ].iloc[0]
    assert "6,195" in text and "unreliable" in text


def test_source_break_only_changes_within_long_suicide_branch(audit_inputs) -> None:
    regimes = audit_inputs.keys.groupby("branch")["source_regime"].nunique()
    assert regimes["Long suicide branch"] == 2
    assert (regimes.drop("Long suicide branch") == 1).all()
    script = MODULE_PATH.read_text(encoding="utf-8")
    assert "ax.axvline" not in script
    assert 'branch == "Long suicide branch"' in script


def test_output_schemas_and_nonempty(audit_results) -> None:
    integrity, missing = audit_results
    assert list(integrity.columns) == panel_audit.INTEGRITY_COLUMNS
    assert list(missing.columns) == panel_audit.MISSING_COLUMNS
    assert len(integrity) == len(missing) == 5


def test_rerun_is_deterministic_and_does_not_append() -> None:
    first = panel_audit.run_audit(ROOT)
    first_hashes = {name: sha256(path) for name, path in first.items() if path.suffix == ".csv"}
    second = panel_audit.run_audit(ROOT)
    second_hashes = {name: sha256(path) for name, path in second.items() if path.suffix == ".csv"}
    assert first_hashes == second_hashes
    assert len(pd.read_csv(ROOT / "outputs" / "panel_integrity_summary.csv")) == 5
    assert len(pd.read_csv(ROOT / "outputs" / "missing_key_summary.csv")) == 5


def test_generated_figures_open_and_have_valid_dimensions() -> None:
    for name in ["panel_coverage_timeline.png", "key_coverage_vs_complete_share.png"]:
        image = mpimg.imread(ROOT / "figures" / name)
        assert image.ndim in {2, 3}
        assert image.shape[0] >= 900
        assert image.shape[1] >= 1500


def test_manifest_has_exact_schema_and_valid_rows() -> None:
    path = ROOT / "technical_claim_manifest.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        raw_rows = list(csv.reader(handle))
    assert all(len(row) == 11 for row in raw_rows)
    manifest = pd.read_csv(path, keep_default_na=False, dtype=str)
    assert list(manifest.columns) == [
        "claim_id", "public_claim", "claim_type", "output_file", "source_file",
        "source_section_or_rows", "calculation", "verification_status", "caveat",
        "safe_for_public_release", "manual_confirmation_required",
    ]
    assert not manifest["claim_id"].eq("").any()
    assert not manifest["claim_id"].duplicated().any()
    assert set(manifest["safe_for_public_release"]) <= {"true", "false"}
    assert set(manifest["manual_confirmation_required"]) <= {"true", "false"}
    assert set(manifest["verification_status"]) <= {"verified", "partially_verified", "unresolved"}
    assert set(manifest["claim_type"]) <= {
        "data_structure", "period", "completeness", "coverage", "missingness",
        "figure", "method", "reproducibility", "release_scope", "limitation",
    }
    assert not ((manifest["claim_type"] == "causal") & (manifest["verification_status"] == "verified")).any()


def test_notebook_has_no_error_or_traceback_outputs() -> None:
    notebook = json.loads((ROOT / "notebooks" / "01_panel_architecture_audit.ipynb").read_text())
    for cell in notebook["cells"]:
        for output in cell.get("outputs", []):
            assert output.get("output_type") != "error"
            output_text = "".join(output.get("text", []))
            assert "Traceback" not in output_text


def test_no_absolute_local_paths_or_credential_placeholders() -> None:
    forbidden = [
        "/" + "Users/", "[" + "MPH STATUS", "MPH " + "Student", "MPH " + "Candidate",
        "student status " + "is not claimed", "university affiliation " + "placeholder",
        "CONTACT " + "METHOD", "USER MUST " + "REPLACE",
    ]
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".md", ".csv", ".py", ".ipynb", ".txt"}:
            text = path.read_text(encoding="utf-8", errors="ignore")
            for term in forbidden:
                assert term not in text, f"Forbidden public text {term!r} in {path.relative_to(ROOT)}"


def test_repository_hygiene_and_gitignore() -> None:
    forbidden_names = {".DS_Store", "__MACOSX", "__pycache__", ".ipynb_checkpoints", ".pytest_cache"}
    offenders = [path for path in ROOT.rglob("*") if path.name in forbidden_names or path.suffix == ".pyc"]
    assert offenders == []
    gitignore = (ROOT / ".gitignore").read_text()
    for pattern in [".DS_Store", "__MACOSX/", "__pycache__/", "*.py[cod]", ".env"]:
        assert pattern in gitignore


def test_script_and_notebook_outputs_match_in_isolated_copies(tmp_path: Path) -> None:
    script_copy = tmp_path / "script_copy"
    notebook_copy = tmp_path / "notebook_copy"
    ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc")
    shutil.copytree(ROOT, script_copy, ignore=ignore)
    shutil.copytree(ROOT, notebook_copy, ignore=ignore)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    subprocess.run(
        [sys.executable, "notebooks/01_panel_architecture_audit.py"],
        cwd=script_copy, env=env, check=True, capture_output=True, text=True,
    )
    subprocess.run(
        [
            sys.executable, "-m", "jupyter", "nbconvert", "--execute", "--to", "notebook",
            "--inplace", "notebooks/01_panel_architecture_audit.ipynb",
        ],
        cwd=notebook_copy, env=env, check=True, capture_output=True, text=True,
    )
    for name in ["panel_integrity_summary.csv", "missing_key_summary.csv"]:
        assert sha256(script_copy / "outputs" / name) == sha256(notebook_copy / "outputs" / name)
