"""Shared constants and helpers for the DDF-RA-Tools test suite."""

from pathlib import Path
from typing import Dict, List, Optional, Sequence

import openpyxl

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
MINI_DIR = FIXTURES_DIR / "mini"
RELEASE_DIR = FIXTURES_DIR / "release"
EXPECTED_DIR = FIXTURES_DIR / "expected"

CT_SHEET_NAME = "DDF Entities&Attributes"
CT_HEADER = [
    "Entity Name",
    "Role",
    "Logical Data Model Name",
    "Inherited From",
    "NCI C-code",
    "CT Item Preferred Name",
    "Definition",
    "Has Value List",
    "Codelist URL",
]

WEIGHT_CODELIST_URL = "https://evs.nci.nih.gov/ftp1/CDISC/C71620"

# Rows of the miniature CT workbook, in CT_HEADER column order. It matches
# tests/fixtures/mini/USDM_UML.xmi and USDM_API.json, so the three sources
# agree and the alignment report for the miniature model is empty.
# fmt: off
MINI_CT_ROWS = [
    ["Study", "Entity", "Study", None, "C15206", "Study",
     "A clinical study.", None, None],
    ["Study", "Attribute", "name", None, "C68631", "Study Name",
     "The name of the study.", "N", None],
    ["Study", "Attribute", "description", None, "C25365",
     "Study Description", "A description of the study.", "N", None],
    ["Study", "Relationship", "versions", None, "C215491",
     "Study Versions", "The versions of the study.", "N", None],
    ["StudyVersion", "Entity", "StudyVersion", None, "C188816",
     "Study Version", "A version of a study.", None, None],
    ["StudyVersion", "Attribute", "versionIdentifier", None, "C188817",
     "Study Version Identifier", "The version identifier.", "N", None],
    ["StudyVersion", "Relationship", "timelines", None, "C201310",
     "Study Version Timelines", "The schedule timelines.", "N", None],
    ["ScheduleTimeline", "Entity", "ScheduleTimeline", None, "C201348",
     "Schedule Timeline", "A schedule timeline.", None, None],
    ["ScheduleTimeline", "Attribute", "name", None, "C201349",
     "Schedule Timeline Name", "The timeline name.", "N", None],
    ["ScheduleTimeline", "Relationship", "instances", None, "C201350",
     "Schedule Timeline Instances", "The scheduled instances.", "N", None],
    ["ScheduleTimeline", "Relationship", "entry", None, "C201351",
     "Schedule Timeline Entry", "The entry instance.", "N", None],
    ["ScheduledInstance", "Entity", "ScheduledInstance", None, "C201352",
     "Scheduled Instance", "A scheduled instance.", None, None],
    ["ScheduledInstance", "Attribute", "name", None, "C201353",
     "Scheduled Instance Name", "The instance name.", "N", None],
    ["ScheduledInstance", "Relationship", "defaultCondition", None,
     "C201354", "Scheduled Instance Default Condition",
     "The default next instance.", "N", None],
    ["ScheduledActivityInstance", "Entity", "ScheduledActivityInstance",
     "ScheduledInstance", "C201355", "Scheduled Activity Instance",
     "A scheduled activity instance.", None, None],
    ["ScheduledActivityInstance", "Attribute", "name", "ScheduledInstance",
     "C201353", "Scheduled Instance Name", "The instance name.", "N", None],
    ["ScheduledActivityInstance", "Relationship", "defaultCondition",
     "ScheduledInstance", "C201354", "Scheduled Instance Default Condition",
     "The default next instance.", "N", None],
    ["ScheduledActivityInstance", "Attribute", "weight", None, "C25208",
     "Weight", "The relative weight.", "Y (C71620)", WEIGHT_CODELIST_URL],
    ["ScheduledActivityInstance", "Attribute", "isOptional", None,
     "C201356", "Optional Indicator", "Whether the activity is optional.",
     "N", None],
    ["ScheduledDecisionInstance", "Entity", "ScheduledDecisionInstance",
     "ScheduledInstance", "C201357", "Scheduled Decision Instance",
     "A scheduled decision instance.", None, None],
    ["ScheduledDecisionInstance", "Attribute", "name", "ScheduledInstance",
     "C201353", "Scheduled Instance Name", "The instance name.", "N", None],
    ["ScheduledDecisionInstance", "Relationship", "defaultCondition",
     "ScheduledInstance", "C201354", "Scheduled Instance Default Condition",
     "The default next instance.", "N", None],
    ["ScheduledDecisionInstance", "Attribute", "decisionDate", None,
     "C201358", "Decision Date", "The date of the decision.", "N", None],
    ["ScheduledDecisionInstance", "Relationship", "categories", None,
     "C201359", "Decision Categories", "The categories considered.", "N",
     None],
]
# fmt: on


def write_ct_workbook(
    path: Path,
    rows: Sequence[Sequence] = MINI_CT_ROWS,
    header: Sequence[str] = CT_HEADER,
    column_order: Optional[Sequence[str]] = None,
) -> Path:
    """Write a CT workbook in the layout CTParser reads.

    ``column_order`` rearranges the columns (the parser finds them by
    header text, so their order must not matter).
    """
    order = list(column_order or header)
    index = [list(header).index(c) for c in order]
    wb = openpyxl.Workbook()
    wb.active.title = "Read Me"
    ws = wb.create_sheet(CT_SHEET_NAME)
    ws.append(order)
    for row in rows:
        ws.append([row[i] for i in index])
    wb.save(path)
    return path


def read_xlsx(path: Path) -> Dict[str, List[List]]:
    """Return every sheet's cell values, keyed by sheet name."""
    wb = openpyxl.load_workbook(path)
    return {
        ws.title: [[c.value for c in row] for row in ws.iter_rows()]
        for ws in wb.worksheets
    }
