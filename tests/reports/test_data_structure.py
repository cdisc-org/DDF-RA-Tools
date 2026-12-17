import pytest
import yaml

from ddf_ra_tools.reports.data_structure import (
    DataStructureReport,
    DataStructureTypeRef,
)


@pytest.fixture
def report(model):
    return DataStructureReport(model).report


def refs(value):
    return [r["$ref"] for r in value]


def test_one_entry_per_merged_class(report, model):
    assert list(report) == list(model.classes)


def test_type_ref():
    assert DataStructureTypeRef(ref="Study").mapped() == {"$ref": "#/Study"}


class TestClassEntries:
    def test_concrete_class(self, report):
        assert {
            k: v for k, v in report["Study"].items() if k != "Attributes"
        } == {
            "NCI C-Code": "C15206",
            "Preferred Term": "Study",
            "Definition": "A clinical study.",
            "Modifier": "Concrete",
        }

    def test_abstract_class(self, report):
        entry = report["ScheduledInstance"]
        assert entry["Modifier"] == "Abstract"
        assert refs(entry["Sub Classes"]) == [
            "#/ScheduledActivityInstance",
            "#/ScheduledDecisionInstance",
        ]
        assert "Super Classes" not in entry

    def test_sub_class(self, report):
        entry = report["ScheduledActivityInstance"]
        assert refs(entry["Super Classes"]) == ["#/ScheduledInstance"]

    def test_api_only_class_has_no_ct_fields(self, report):
        entry = report["ExtensionAttribute"]
        assert entry["Modifier"] == "Concrete"
        assert "NCI C-Code" not in entry
        assert "Preferred Term" not in entry


class TestAttributes:
    def test_keyed_by_api_name(self, report):
        assert list(report["ScheduleTimeline"]["Attributes"]) == [
            "id",
            "name",
            "instances",
            "entryId",
            "extensionAttributes",
            "instanceType",
        ]

    def test_attribute(self, report):
        assert report["ScheduledActivityInstance"]["Attributes"]["weight"] == {
            "Type": [{"$ref": "#/float"}],
            "NCI C-Code": "C25208",
            "Preferred Term": "Weight",
            "Definition": "The relative weight.",
            "Cardinality": "0..1",
            "Relationship Type": "Value",
            "Model Name": "weight",
            "Model Representation": "Attribute",
        }

    def test_primitive_types_are_lower_case(self, report):
        attrs = report["Study"]["Attributes"]
        assert refs(attrs["name"]["Type"]) == ["#/string"]

    def test_reference(self, report):
        entry = report["ScheduleTimeline"]["Attributes"]["entryId"]
        assert refs(entry["Type"]) == ["#/ScheduledInstance"]
        assert entry["Relationship Type"] == "Ref"
        assert entry["Model Name"] == "entry"
        assert entry["Model Representation"] == "Relationship"

    def test_inherited_from(self, report):
        attrs = report["ScheduledActivityInstance"]["Attributes"]
        assert refs(attrs["name"]["Inherited From"]) == ["#/ScheduledInstance"]
        assert "Inherited From" not in attrs["weight"]

    def test_api_only_property(self, report):
        assert report["Study"]["Attributes"]["instanceType"] == {
            "Type": [{"$ref": "#/string"}],
            "Cardinality": "1",
            "Relationship Type": "Value",
        }

    def test_properties_without_api_are_left_out(self, model):
        model.classes["Study"].properties["versions"].apiProperty = None
        attrs = DataStructureReport(model).report["Study"]["Attributes"]
        assert "versions" not in attrs

    def test_multiple_types_are_sorted(self, model):
        # Issue #5: types are a set, so they must be sorted when written.
        prop = model.classes["Study"].properties["versions"]
        prop.types = {"Zeta", "Alpha", "Mu"}
        attrs = DataStructureReport(model).report["Study"]["Attributes"]
        assert refs(attrs["versions"]["Type"]) == [
            "#/alpha",
            "#/mu",
            "#/zeta",
        ]


class TestAbstractClassAttributes:
    def test_taken_from_first_sub_class(self, report):
        # Only the attributes the sub class inherits from this class.
        assert list(report["ScheduledInstance"]["Attributes"]) == [
            "id",
            "name",
            "defaultConditionId",
        ]

    def test_api_only_properties_left_out(self, report):
        attrs = report["ScheduledInstance"]["Attributes"]
        assert "instanceType" not in attrs
        assert "extensionAttributes" not in attrs

    def test_no_inherited_from(self, report):
        for attr in report["ScheduledInstance"]["Attributes"].values():
            assert "Inherited From" not in attr


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Issue #1: relationships to an abstract class are written as the "
        "abstract class instead of the API's concrete types."
    ),
)
def test_abstract_relationship_lists_concrete_types(report):
    entry = report["ScheduleTimeline"]["Attributes"]["instances"]
    assert refs(entry["Type"]) == [
        "#/ScheduledActivityInstance",
        "#/ScheduledDecisionInstance",
    ]


def test_write(model, tmp_path):
    path = tmp_path / "dataStructure.yml"
    report = DataStructureReport(model)
    report.write(str(path))
    assert yaml.safe_load(path.read_text()) == report.report
    # Class order is kept (sort_keys=False).
    assert list(yaml.safe_load(path.read_text())) == list(report.report)
