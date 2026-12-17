"""Tests for AlignmentReport.

The miniature UML, API and CT agree, so its alignment report is empty.
Each test changes one source before merging and checks that exactly the
expected mismatch is reported.
"""

import csv

import pytest

from ddf_ra_tools.config import ALIGNMENT_COLUMN_MAP
from ddf_ra_tools.model.api_class_property import APIClassProperty
from ddf_ra_tools.model.ct_class_property import CTClassProperty
from ddf_ra_tools.model.model_class import ModelClassDict
from ddf_ra_tools.reports.alignment import AlignmentRecord, AlignmentReport


@pytest.fixture
def align(uml_dict, ct_dict, api_dict):
    """Return the alignment records after applying ``change`` to the
    source dicts (uml, ct, api)."""

    def run(change=None):
        if change:
            change(uml_dict, ct_dict, api_dict)
        model = ModelClassDict(
            umlDict=uml_dict, ctDict=ct_dict, apiDict=api_dict
        )
        return [r.__dict__ for r in AlignmentReport(model).records]

    return run


def record(cls, attr=None, char=None, api=None, ct=None, uml=None):
    return dict(cls=cls, attr=attr, char=char, api=api, ct=ct, uml=uml)


def test_aligned_sources_give_no_records(align):
    assert align() == []


class TestMissingClasses:
    def test_missing_from_ct(self, align):
        def change(uml, ct, api):
            del ct.classes["StudyVersion"]

        assert align(change) == [
            record("StudyVersion", api="StudyVersion", uml="StudyVersion")
        ]

    def test_missing_from_api(self, align):
        def change(uml, ct, api):
            del api.classes["Study"]

        assert align(change) == [record("Study", ct="Study", uml="Study")]

    def test_abstract_class_may_be_missing_from_api(self, align, api_dict):
        # ScheduledInstance is abstract and has no API schema.
        assert "ScheduledInstance" not in api_dict.classes
        assert align() == []

    def test_concrete_class_missing_from_api_is_reported(self, align):
        def change(uml, ct, api):
            uml.classes["ScheduledInstance"].isAbstract = False

        records = align(change)
        assert (
            record(
                "ScheduledInstance",
                ct="ScheduledInstance",
                uml="ScheduledInstance",
            )
            in records
        )
        # Relationships to it are no longer expanded to its sub classes.
        assert (
            record(
                "ScheduleTimeline",
                "instances",
                char="Datatype(s)",
                api="ScheduledActivityInstance, ScheduledDecisionInstance",
                uml="ScheduledInstance",
            )
            in records
        )

    def test_api_only_class_is_not_reported(self, align, api_dict):
        # ExtensionAttribute is listed in API_ONLY_CLASSES.
        assert "ExtensionAttribute" in api_dict.classes
        assert align() == []


class TestMissingProperties:
    def test_missing_from_api(self, align):
        def change(uml, ct, api):
            del api.classes["Study"].properties["description"]

        assert align(change) == [
            record("Study", "description", ct="description", uml="description")
        ]

    def test_missing_from_uml(self, align):
        def change(uml, ct, api):
            del uml.classes["Study"].properties["description"]

        assert align(change) == [
            record("Study", "description", api="description", ct="description")
        ]

    def test_id_needs_no_ct_row(self, align, ct_dict):
        # "id" is in NON_CT_PROPERTIES.
        assert "id" not in ct_dict.classes["Study"].properties
        assert align() == []

    def test_id_with_a_ct_row_is_reported(self, align):
        def change(uml, ct, api):
            ct.classes["Study"].properties["id"] = CTClassProperty(
                obj_name="id", role="Attribute"
            )

        assert align(change) == [
            record("Study", "id", api="id", ct="id", uml="id")
        ]

    def test_api_only_property_is_not_reported(self, align, api_dict):
        # instanceType and extensionAttributes are API_ONLY_PROPERTIES.
        assert "instanceType" in api_dict.classes["Study"].properties
        assert align() == []

    def test_api_only_class_property(self, align):
        # ("StudyVersion", "conditions") is in API_ONLY_CLASS_PROPERTIES.
        def change(uml, ct, api):
            api.classes["StudyVersion"].properties["conditions"] = (
                APIClassProperty(
                    obj_name="conditions", types={"string"}, cardinality="0..*"
                )
            )

        assert align(change) == []

    def test_unlisted_api_only_property_is_reported(self, align):
        def change(uml, ct, api):
            api.classes["Study"].properties["extra"] = APIClassProperty(
                obj_name="extra", types={"string"}, cardinality="0..1"
            )

        assert align(change) == [record("Study", "extra", api="extra")]


def test_abstract_mismatch(align):
    def change(uml, ct, api):
        api.classes["Study"].isAbstract = True

    assert align(change) == [
        record("Study", char="Abstract", api="True", uml="False")
    ]


class TestCTRole:
    def test_representation_mismatch(self, align):
        def change(uml, ct, api):
            prop = ct.classes["Study"].properties["name"]
            prop.role = prop.modelRepresentation = "Relationship"

        assert align(change) == [
            record(
                "Study",
                "name",
                char="CT Role/UML Representation",
                ct="Relationship",
                uml="Attribute",
            )
        ]

    def test_complex_datatype_role_on_primitive_attribute(self, align):
        def change(uml, ct, api):
            ct.classes["Study"].properties["name"] = CTClassProperty(
                obj_name="name", role="Complex Datatype Relationship"
            )

        assert align(change) == [
            record(
                "Study",
                "name",
                char="CT Role/UML Datatype",
                ct="Complex Datatype Relationship",
                uml="String",
            )
        ]

    def test_complex_datatype_role_on_class_typed_attribute(self, align):
        def change(uml, ct, api):
            uml.classes["Study"].properties[
                "versions"
            ].modelRepresentation = "Attribute"
            ct.classes["Study"].properties["versions"] = CTClassProperty(
                obj_name="versions", role="Complex Datatype Relationship"
            )

        assert align(change) == []


def test_inherited_from_mismatch(align):
    def change(uml, ct, api):
        prop = ct.classes["ScheduledActivityInstance"].properties["name"]
        prop.inheritedFrom = None

    assert align(change) == [
        record(
            "ScheduledActivityInstance",
            "name",
            char="Inherited From",
            uml="ScheduledInstance",
        )
    ]


class TestDatatypes:
    def test_valid_api_uml_pairs(self, align):
        # number/Float, string/Date, boolean/Boolean and string/String are
        # all used by the mini model and all accepted.
        assert align() == []

    def test_mismatch(self, align):
        def change(uml, ct, api):
            prop = api.classes["ScheduledActivityInstance"].properties
            prop["isOptional"].types = {"string"}

        assert align(change) == [
            record(
                "ScheduledActivityInstance",
                "isOptional",
                char="Datatype(s)",
                api="string",
                uml="Boolean",
            )
        ]

    def test_abstract_type_is_expanded_to_sub_classes(self, align):
        def change(uml, ct, api):
            prop = api.classes["ScheduleTimeline"].properties["instances"]
            prop.types = {"ScheduledActivityInstance", "Study"}

        assert align(change) == [
            record(
                "ScheduleTimeline",
                "instances",
                char="Datatype(s)",
                api="ScheduledActivityInstance, Study",
                uml="ScheduledInstance",
            )
        ]

    def test_reference_must_be_a_string_id(self, align):
        def change(uml, ct, api):
            prop = api.classes["ScheduleTimeline"].properties["entryId"]
            prop.types = {"integer"}

        assert align(change) == [
            record(
                "ScheduleTimeline",
                "entry",
                char="Datatype(s)",
                api="integer",
                uml="ScheduledInstance",
            )
        ]


def test_cardinality_mismatch(align):
    def change(uml, ct, api):
        api.classes["Study"].properties["description"].cardinality = "1"

    assert align(change) == [
        record("Study", "description", char="Cardinality", api="1", uml="0..1")
    ]


def test_several_mismatches_on_one_property(align):
    def change(uml, ct, api):
        prop = api.classes["Study"].properties["name"]
        prop.types = {"boolean"}
        prop.cardinality = "0..1"

    assert align(change) == [
        record(
            "Study", "name", char="Datatype(s)", api="boolean", uml="String"
        ),
        record("Study", "name", char="Cardinality", api="0..1", uml="1"),
    ]


def test_write_sorts_by_class(align, uml_dict, ct_dict, api_dict, tmp_path):
    del ct_dict.classes["StudyVersion"]
    api_dict.classes["Study"].isAbstract = True
    model = ModelClassDict(umlDict=uml_dict, ctDict=ct_dict, apiDict=api_dict)
    path = tmp_path / "alignment.csv"
    AlignmentReport(model).write(str(path))
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    assert rows[0] == list(ALIGNMENT_COLUMN_MAP.values())
    assert [r[0] for r in rows[1:]] == ["Study", "StudyVersion"]
    assert rows[1] == ["Study", "", "Abstract", "True", "", "False"]


def test_record_repr():
    rec = AlignmentRecord(cls="Study", attr="id", char="Cardinality")
    assert repr(rec) == str(
        {
            "Class": "Study",
            "Attribute": "id",
            "Characteristic": "Cardinality",
            "API": None,
            "CT": None,
            "UML / DD": None,
        }
    )


def test_report_repr(model):
    assert repr(AlignmentReport(model)) == "[]"
