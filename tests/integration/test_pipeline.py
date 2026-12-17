"""End-to-end tests: run main.py against the release test data.

The outputs are compared with the expected ("golden") files in
tests/fixtures/expected. After an intended output change, regenerate them
with ``pytest tests/integration --update-golden`` and review the diff.
"""

import os
import runpy
import shutil
import subprocess
import sys

import pytest

from helpers import EXPECTED_DIR, RELEASE_DIR, REPO_ROOT, read_xlsx

from ddf_ra_tools.config import (
    ALIGNMENT_FILE_NAME,
    API_DELTA_FILE_ROOT,
    CT_DELTA_FILE_ROOT,
    DATA_DICTIONARY_FILE_NAME,
    DATA_STRUCTURE_FILE_NAME,
    TEST_DATA_TEMPLATE_FILE_NAME,
    UML_DELTA_FILE_ROOT,
)

TEXT_OUTPUTS = [
    f"{UML_DELTA_FILE_ROOT}.csv",
    f"{API_DELTA_FILE_ROOT}.csv",
    f"{CT_DELTA_FILE_ROOT}.csv",
    DATA_STRUCTURE_FILE_NAME,
    DATA_DICTIONARY_FILE_NAME,
    ALIGNMENT_FILE_NAME,
]
XLSX_OUTPUTS = [TEST_DATA_TEMPLATE_FILE_NAME]
ALL_OUTPUTS = TEXT_OUTPUTS + XLSX_OUTPUTS

pytestmark = pytest.mark.slow


def make_workdir(path):
    """Lay out the release test data the way main.py expects it."""
    for src, dest in (("curr", "currRelease"), ("prev", "prevRelease")):
        target = path / "resources" / dest
        target.mkdir(parents=True)
        for f in (RELEASE_DIR / src).glob("USDM_*"):
            shutil.copy(f, target / f.name)
    return path


def assert_matches_expected(workdir):
    for name in TEXT_OUTPUTS:
        actual = (workdir / name).read_bytes()
        expected = (EXPECTED_DIR / name).read_bytes()
        assert actual == expected, f"{name} differs from the expected output"
    for name in XLSX_OUTPUTS:
        # Compare cell values: the file bytes include a timestamp.
        assert read_xlsx(workdir / name) == read_xlsx(
            EXPECTED_DIR / name
        ), f"{name} differs from the expected output"


@pytest.fixture(scope="module")
def pipeline_run(tmp_path_factory):
    """Run main.py once, in-process (so it counts towards coverage)."""
    workdir = make_workdir(tmp_path_factory.mktemp("pipeline"))
    cwd = os.getcwd()
    os.chdir(workdir)
    try:
        runpy.run_path(str(REPO_ROOT / "main.py"), run_name="__main__")
    finally:
        os.chdir(cwd)
    return workdir


def test_writes_all_outputs(pipeline_run):
    for name in ALL_OUTPUTS:
        assert (pipeline_run / name).stat().st_size > 0, name


def test_outputs_match_expected(pipeline_run, update_golden):
    if update_golden:
        EXPECTED_DIR.mkdir(parents=True, exist_ok=True)
        for name in ALL_OUTPUTS:
            shutil.copy(pipeline_run / name, EXPECTED_DIR / name)
        pytest.skip("expected outputs regenerated")
    assert_matches_expected(pipeline_run)


@pytest.mark.parametrize("seed", ["1", "2"])
def test_outputs_do_not_depend_on_hash_seed(tmp_path, seed, update_golden):
    # Issue #5: set ordering once made outputs vary between runs.
    if update_golden:
        pytest.skip("expected outputs are being regenerated")
    workdir = make_workdir(tmp_path)
    env = {**os.environ, "PYTHONHASHSEED": seed}
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "main.py")],
        cwd=workdir,
        env=env,
        check=True,
        capture_output=True,
    )
    assert_matches_expected(workdir)


class TestReleaseContent:
    """Spot checks that the expected outputs reflect the release data."""

    def test_delta_reports_cover_added_modified_and_deleted(
        self, pipeline_run
    ):
        import csv

        for root in (
            UML_DELTA_FILE_ROOT,
            API_DELTA_FILE_ROOT,
            CT_DELTA_FILE_ROOT,
        ):
            with open(pipeline_run / f"{root}.csv", newline="") as f:
                statuses = {
                    r["Attribute/Relationship Status"]
                    for r in csv.DictReader(f)
                }
            assert {"Added", "Modified", "Deleted"} <= statuses, root

    def test_alignment_reports_known_study_id_mismatch(self, pipeline_run):
        # cdisc-org/DDF-RA#724: Study.id is 0..1 in the API but 1 in the UML.
        lines = (pipeline_run / ALIGNMENT_FILE_NAME).read_text().splitlines()
        assert lines[1:] == ["Study,id,Cardinality,0..1,,1"]

    def test_template_has_a_sheet_per_concrete_class(self, pipeline_run):
        sheets = read_xlsx(pipeline_run / TEST_DATA_TEMPLATE_FILE_NAME)
        assert "Datasets" in sheets
        assert "ScheduleTimeline.xpt" in sheets
        assert "ScheduledInstance.xpt" not in sheets  # abstract
