import copy
import csv

import pytest
import yaml

from ddf_ra_tools.config import DELTA_COLUMN_MAP
from ddf_ra_tools.model.uml_class import UMLClass
from ddf_ra_tools.model.uml_class_property import UMLClassProperty
from ddf_ra_tools.reports.delta import DeltaReport


@pytest.fixture
def prev_uml(uml_dict):
    """A "previous release" made by changing a copy of the mini UML."""
    prev = copy.deepcopy(uml_dict)
    # ScheduledDecisionInstance is new in the current release.
    del prev.classes["ScheduledDecisionInstance"]
    # Removed only exists in the previous release.
    prev.classes["Removed"] = UMLClass(
        obj_name="Removed",
        isAbstract=False,
        properties={
            "x": UMLClassProperty(
                obj_name="x", types={"String"}, cardinality="1"
            )
        },
    )
    study = prev.classes["Study"]
    study.properties["description"].cardinality = "1"
    study.properties["oldAttr"] = UMLClassProperty(
        obj_name="oldAttr", types={"String"}, cardinality="1"
    )
    del study.properties["name"]
    prev.classes["StudyVersion"].isAbstract = True
    return prev


@pytest.fixture
def delta_rows(tmp_path, uml_dict, prev_uml):
    path = tmp_path / "UML_DELTA.csv"
    DeltaReport(currDict=uml_dict, prevDict=prev_uml).to_csv(str(path))
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def rows_for(rows, cls, attr=""):
    return [
        r
        for r in rows
        if r["Class Name"] == cls and r["Attribute/Relationship Name"] == attr
    ]


def test_identical_dicts_have_no_differences(uml_dict):
    same = copy.deepcopy(uml_dict)
    assert DeltaReport(currDict=uml_dict, prevDict=same).clsDiffs == []


def test_csv_header(tmp_path, uml_dict):
    path = tmp_path / "delta.csv"
    DeltaReport(currDict=uml_dict, prevDict=uml_dict).to_csv(str(path))
    with open(path, newline="") as f:
        assert next(csv.reader(f)) == list(DELTA_COLUMN_MAP.values())


class TestClassChanges:
    def test_added_class(self, delta_rows):
        rows = [
            r
            for r in delta_rows
            if r["Class Name"] == "ScheduledDecisionInstance"
        ]
        assert {r["Class Status"] for r in rows} == {"Added"}
        super_row = rows_for(rows, "ScheduledDecisionInstance")
        assert {
            (r["Class Characteristic"], r["New Value"]) for r in super_row
        } == {("Abstract", "False"), ("Super Classes", "ScheduledInstance")}
        # Each new property is listed with its characteristics.
        added = {
            r["Attribute/Relationship Name"]
            for r in rows
            if r["Attribute/Relationship Status"] == "Added"
        }
        assert added == {
            "id",
            "name",
            "defaultCondition",
            "decisionDate",
            "categories",
        }

    def test_deleted_class(self, delta_rows):
        rows = [r for r in delta_rows if r["Class Name"] == "Removed"]
        assert {r["Class Status"] for r in rows} == {"Deleted"}
        assert {
            (
                r["Attribute/Relationship Characteristic"],
                r["Old Value"],
                r["New Value"],
            )
            for r in rows_for(rows, "Removed", "x")
        } == {("Data Type", "String", ""), ("Cardinality", "1", "")}

    def test_modified_class_characteristic(self, delta_rows):
        (row,) = rows_for(delta_rows, "StudyVersion")
        assert row["Class Status"] == "Modified"
        assert row["Class Characteristic"] == "Abstract"
        assert (row["Old Value"], row["New Value"]) == ("True", "False")


class TestPropertyChanges:
    def test_added_property(self, delta_rows):
        rows = rows_for(delta_rows, "Study", "name")
        assert {r["Attribute/Relationship Status"] for r in rows} == {"Added"}
        assert {
            (r["Attribute/Relationship Characteristic"], r["New Value"])
            for r in rows
        } == {
            ("Data Type", "String"),
            ("Cardinality", "1"),
            ("Model Representation", "Attribute"),
        }

    def test_deleted_property(self, delta_rows):
        rows = rows_for(delta_rows, "Study", "oldAttr")
        assert {r["Attribute/Relationship Status"] for r in rows} == {
            "Deleted"
        }

    def test_modified_property(self, delta_rows):
        (row,) = rows_for(delta_rows, "Study", "description")
        assert row["Class Status"] == "Modified"
        assert row["Class Characteristic"] == "Attributes/Relationships"
        assert row["Attribute/Relationship Status"] == "Modified"
        assert row["Attribute/Relationship Characteristic"] == "Cardinality"
        assert (row["Old Value"], row["New Value"]) == ("1", "0..1")

    def test_unchanged_classes_are_not_listed(self, delta_rows):
        assert not [
            r for r in delta_rows if r["Class Name"] == "ScheduleTimeline"
        ]

    def test_set_order_is_ignored(self, uml_dict):
        prev = copy.deepcopy(uml_dict)
        prop = prev.classes["ScheduleTimeline"].properties["instances"]
        prop.types = {"B", "A"}
        uml_dict.classes["ScheduleTimeline"].properties["instances"].types = {
            "A",
            "B",
        }
        assert DeltaReport(currDict=uml_dict, prevDict=prev).clsDiffs == []

    def test_type_change_lists_sorted_values(self, uml_dict, tmp_path):
        prev = copy.deepcopy(uml_dict)
        prev.classes["Study"].properties["versions"].types = {"Z", "A"}
        path = tmp_path / "d.csv"
        DeltaReport(currDict=uml_dict, prevDict=prev).to_csv(str(path))
        with open(path, newline="") as f:
            (row,) = list(csv.DictReader(f))
        assert row["Attribute/Relationship Characteristic"] == "Data Type"
        assert row["Old Value"] == "A, Z"
        assert row["New Value"] == "StudyVersion"


def test_classes_and_properties_are_listed_by_name(uml_dict):
    # Keys are iterated in sorted order, not in (hash-seed dependent) set
    # order, so the rows come out in the same order on every run.
    prev = copy.deepcopy(uml_dict)
    for name in ("Zulu", "Alpha", "Mike"):
        uml_dict.classes[name] = UMLClass(obj_name=name, isAbstract=False)
    for name in ("zeta", "alpha"):
        prev.classes["Study"].properties[name] = UMLClassProperty(
            obj_name=name
        )
    diffs = DeltaReport(currDict=uml_dict, prevDict=prev).clsDiffs
    assert [d["Class Name"] for d in diffs] == [
        "Alpha",
        "Mike",
        "Zulu",
        "Study",
    ]
    (props,) = diffs[-1]["Diffs"]
    assert [p["ClassProperty Name"] for p in props["Diffs"]] == [
        "alpha",
        "zeta",
    ]


def test_characteristics_keep_field_order(uml_dict):
    prev = copy.deepcopy(uml_dict)
    prop = prev.classes["Study"].properties["description"]
    prop.types, prop.cardinality = {"Other"}, "1"
    (diff,) = DeltaReport(currDict=uml_dict, prevDict=prev).clsDiffs
    (props,) = diff["Diffs"]
    (desc,) = props["Diffs"]
    assert [c["ClassProperty Property"] for c in desc["Diffs"]] == [
        "Data Type",
        "Cardinality",
    ]


def test_works_for_api_and_ct_dicts(api_dict, ct_dict):
    prev_api = copy.deepcopy(api_dict)
    del prev_api.classes["Study"].properties["description"]
    diffs = DeltaReport(currDict=api_dict, prevDict=prev_api).clsDiffs
    assert [d["Class Name"] for d in diffs] == ["Study"]

    prev_ct = copy.deepcopy(ct_dict)
    prev_ct.classes["Study"].preferredTerm = "Old Term"
    (diff,) = DeltaReport(currDict=ct_dict, prevDict=prev_ct).clsDiffs
    (change,) = diff["Diffs"]
    assert change["Class Property"] == "Preferred Term"
    assert change["Diffs"] == {
        "Old Value": "Old Term",
        "New Value": "Study",
    }


def test_new_dataclass_fields_appear_automatically(uml_dict):
    # DeltaReport diffs objects through __dict__, so any field shows up.
    prev = copy.deepcopy(uml_dict)
    uml_dict.classes["Study"].newField = "new"
    prev.classes["Study"].newField = "old"
    (diff,) = DeltaReport(currDict=uml_dict, prevDict=prev).clsDiffs
    (change,) = diff["Diffs"]
    assert change["Class Property"] == "newField"


def test_to_yaml(tmp_path, uml_dict, prev_uml):
    report = DeltaReport(currDict=uml_dict, prevDict=prev_uml)
    path = tmp_path / "delta.yml"
    report.to_yaml(str(path))
    assert yaml.safe_load(path.read_text()) == report.clsDiffs


@pytest.mark.parametrize(
    ("name", "expected"),
    [("UMLClass", "Class"), ("APIClass", "Class"), ("CTClass", "Class")],
)
def test_strip_prefix(name, expected):
    assert DeltaReport.strip_prefix(name) == expected


def test_strip_prefix_without_known_prefix():
    assert DeltaReport.strip_prefix("ModelClass") == "ModelClass"
