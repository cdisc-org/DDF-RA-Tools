import pytest

from helpers import (
    CT_HEADER,
    MINI_CT_ROWS,
    WEIGHT_CODELIST_URL,
    write_ct_workbook,
)

from ddf_ra_tools.parsers.ct_parser import CTParser


def parse(path, version="9.9.9"):
    return CTParser(ctFile=str(path), version=version).get_model()


def test_source_and_version_come_from_arguments(ct_dict, mini_ct_path):
    assert ct_dict.source == str(mini_ct_path)
    # The CT has no version of its own; main.py passes the API's.
    assert ct_dict.version == "9.9.9"
    assert parse(mini_ct_path, version="1.2.3").version == "1.2.3"


def test_entity_rows_become_classes(ct_dict):
    assert list(ct_dict.classes) == [
        "Study",
        "StudyVersion",
        "ScheduleTimeline",
        "ScheduledInstance",
        "ScheduledActivityInstance",
        "ScheduledDecisionInstance",
    ]


def test_class_fields(ct_dict):
    cls = ct_dict.classes["ScheduleTimeline"]
    assert cls.defNciCode == "C201348"
    assert cls.preferredTerm == "Schedule Timeline"
    assert cls.definition == "A schedule timeline."


def test_other_rows_become_properties_of_their_entity(ct_dict):
    assert list(ct_dict.classes["ScheduleTimeline"].properties) == [
        "name",
        "instances",
        "entry",
    ]


def test_property_fields(ct_dict):
    prop = ct_dict.classes["ScheduleTimeline"].properties["instances"]
    assert prop.role == "Relationship"
    assert prop.modelRepresentation == "Relationship"
    assert prop.defNciCode == "C201350"
    assert prop.preferredTerm == "Schedule Timeline Instances"
    assert prop.definition == "The scheduled instances."
    assert prop.inheritedFrom is None


class TestInheritance:
    def test_super_classes_from_entity_and_property_rows(self, ct_dict):
        sai = ct_dict.classes["ScheduledActivityInstance"]
        assert sai.superClasses == ["ScheduledInstance"]

    def test_sub_classes_are_filled_in(self, ct_dict):
        assert ct_dict.classes["ScheduledInstance"].subClasses == [
            "ScheduledActivityInstance",
            "ScheduledDecisionInstance",
        ]

    def test_inherited_property_rows(self, ct_dict):
        props = ct_dict.classes["ScheduledActivityInstance"].properties
        assert props["name"].inheritedFrom == "ScheduledInstance"
        assert props["weight"].inheritedFrom is None

    def test_property_row_adds_missing_super_class(self, tmp_path):
        rows = [
            ["Base", "Entity", "Base", None, "C1", "Base", "d", None, None],
            ["Sub", "Entity", "Sub", None, "C2", "Sub", "d", None, None],
            ["Sub", "Attribute", "x", "Base", "C3", "X", "d", "N", None],
        ]
        mdl = parse(write_ct_workbook(tmp_path / "ct.xlsx", rows=rows))
        assert mdl.classes["Sub"].superClasses == ["Base"]
        assert mdl.classes["Base"].subClasses == ["Sub"]


class TestValueLists:
    def test_codelist_reference_is_extracted(self, ct_dict):
        prop = ct_dict.classes["ScheduledActivityInstance"].properties[
            "weight"
        ]
        assert prop.hasValueList == "Y (C71620)"
        assert prop.codelistReference == "C71620"
        assert prop.codelistUrl == WEIGHT_CODELIST_URL

    def test_no_value_list(self, ct_dict):
        prop = ct_dict.classes["Study"].properties["name"]
        assert prop.hasValueList == "N"
        assert prop.codelistReference is None
        assert prop.codelistUrl is None

    @pytest.mark.parametrize(
        ("cell", "has_value_list", "ref"),
        [
            ("Y (C66737)", "Y (C66737)", "C66737"),
            (" Y (C66737) ", "Y (C66737)", "C66737"),
            ("Y", "Y", None),
            ("Y C66737", "Y C66737", None),
            (None, None, None),
        ],
    )
    def test_cell_formats(self, tmp_path, cell, has_value_list, ref):
        rows = [
            ["E", "Entity", "E", None, "C1", "E", "d", None, None],
            ["E", "Attribute", "a", None, "C2", "A", "d", cell, None],
        ]
        mdl = parse(write_ct_workbook(tmp_path / "ct.xlsx", rows=rows))
        prop = mdl.classes["E"].properties["a"]
        assert prop.hasValueList == has_value_list
        assert prop.codelistReference == ref


def test_columns_are_found_by_header_not_position(tmp_path, ct_dict):
    shuffled = list(reversed(CT_HEADER))
    path = write_ct_workbook(tmp_path / "ct.xlsx", column_order=shuffled)
    mdl = parse(path)
    assert mdl.classes.keys() == ct_dict.classes.keys()
    for name, cls in ct_dict.classes.items():
        assert mdl.classes[name] == cls
        assert mdl.classes[name].properties == cls.properties


def test_entity_name_mismatch_is_reported(tmp_path, capsys):
    rows = [["Study", "Entity", "StudyX", None, "C1", "S", "d", None, None]]
    mdl = parse(write_ct_workbook(tmp_path / "ct.xlsx", rows=rows))
    assert "Study" in mdl.classes
    assert (
        "Entity Name 'Study' does not match Logical Data Model Name for "
        "Entity 'StudyX'" in capsys.readouterr().out
    )


def test_mini_rows_have_one_entity_row_per_class():
    entities = [r[0] for r in MINI_CT_ROWS if r[1] == "Entity"]
    assert len(entities) == len(set(entities)) == 6
