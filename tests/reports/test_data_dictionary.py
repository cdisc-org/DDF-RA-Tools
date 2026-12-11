import pytest

from ddf_ra_tools.config import DATA_DICTIONARY_COLUMN_MAP
from ddf_ra_tools.reports.data_dictionary import (
    DataDictionaryRecord,
    DataDictionaryReport,
)


@pytest.fixture
def lines(model, tmp_path):
    path = tmp_path / "dataDictionary.MD"
    DataDictionaryReport(model).write(str(path))
    return path.read_text().splitlines()


def cells(line):
    assert line.startswith("|") and line.endswith("|")
    return line[1:-1].split("|")


def rows_by_attr(lines, cls):
    """Return {attribute: cells} for one class's block of rows."""
    start = next(i for i, ln in enumerate(lines) if cells(ln)[0] == cls)
    rows = {}
    for ln in lines[start + 1 :]:
        row = cells(ln)
        if row[0]:
            break
        rows[row[1]] = row
    return rows


def test_header_and_separator(lines):
    assert cells(lines[0]) == list(DATA_DICTIONARY_COLUMN_MAP.values())
    assert cells(lines[1]) == ["---"] * len(DATA_DICTIONARY_COLUMN_MAP)


def test_only_uml_classes_are_listed(lines):
    classes = [cells(ln)[0] for ln in lines[2:] if cells(ln)[0]]
    assert classes == [
        "ScheduleTimeline",
        "ScheduledActivityInstance",
        "ScheduledDecisionInstance",
        "ScheduledInstance",
        "Study",
        "StudyVersion",
    ]
    assert "ExtensionAttribute" not in classes


def test_class_row(lines):
    row = next(cells(ln) for ln in lines if cells(ln)[0] == "Study")
    assert row == [
        "Study",
        "",
        "",
        "C15206",
        "",
        "Study",
        "A clinical study.",
        "",
        "",
    ]


def test_only_uml_properties_are_listed(lines):
    assert list(rows_by_attr(lines, "Study")) == [
        "id",
        "name",
        "description",
        "versions",
    ]


def test_property_row(lines):
    row = rows_by_attr(lines, "ScheduledActivityInstance")["weight"]
    assert row == [
        "",
        "weight",
        "Float",
        "C25208",
        "0..1",
        "Weight",
        "The relative weight.",
        "C71620",
        "",
    ]


def test_relationship_uses_uml_name_and_type(lines):
    row = rows_by_attr(lines, "ScheduleTimeline")["entry"]
    assert row[2] == "ScheduledInstance"
    assert row[4] == "1"


def test_inherited_from(lines):
    row = rows_by_attr(lines, "ScheduledActivityInstance")["name"]
    assert row[8] == "ScheduledInstance"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Inherited From is blank for inherited properties without a CT row "
        "(such as id): in DataDictionaryReport, 'uml or ct if ct else None' "
        "evaluates as '(uml or ct) if ct else None'."
    ),
)
def test_inherited_from_without_ct_row(lines):
    row = rows_by_attr(lines, "ScheduledActivityInstance")["id"]
    assert row[8] == "ScheduledInstance"


def test_multiple_types_are_sorted(model, tmp_path):
    prop = model.classes["Study"].properties["versions"]
    prop.types = {"Zeta", "Alpha", "Mu"}
    path = tmp_path / "dd.MD"
    DataDictionaryReport(model).write(str(path))
    row = rows_by_attr(path.read_text().splitlines(), "Study")["versions"]
    assert row[2] == "Alpha, Mu, Zeta"


def test_record_repr_blanks_empty_values():
    record = DataDictionaryRecord(cls="X", attr="y")
    assert repr(record) == "|X|y||||||||"
