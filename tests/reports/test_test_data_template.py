import pytest

from helpers import read_xlsx

from ddf_ra_tools.config import (
    TEST_DATA_TEMPLATE_PRIMITIVE_DATA_TYPES,
    TEST_DATA_TEMPLATE_SYSTEM_PROPERTIES,
)
from ddf_ra_tools.model.api_class import APIClass
from ddf_ra_tools.model.api_class_property import APIClassProperty
from ddf_ra_tools.model.model_class import ModelClass
from ddf_ra_tools.model.model_class_property import ModelClassProperty
from ddf_ra_tools.model.uml_class_property import UMLClassProperty
from ddf_ra_tools.reports.test_data_template import (
    TestDataTemplateClassRecord as ClassRecord,
    TestDataTemplateReport as TemplateReport,
)

SYSTEM_NAMES = [p["name"] for p in TEST_DATA_TEMPLATE_SYSTEM_PROPERTIES]


def attrs(report, cls):
    return {
        a.name: a
        for a in report.report[cls].attributes
        if a.name not in SYSTEM_NAMES
    }


@pytest.fixture
def report(model):
    return TemplateReport(model)


def test_one_dataset_per_concrete_class(report):
    assert list(report.report) == [
        "ExtensionAttribute",
        "ScheduleTimeline",
        "ScheduledActivityInstance",
        "ScheduledDecisionInstance",
        "Study",
        "StudyVersion",
    ]
    assert report.mdlVersion == "9.9.9"


def test_dataset_label_and_file_name(report):
    rec = report.report["ScheduleTimeline"]
    assert rec.datasetName == "ScheduleTimeline"
    assert rec.datasetLabel == "Schedule Timeline"
    assert rec.fileName == "ScheduleTimeline.xpt"
    # No CT entry: the class name is used as the label.
    assert report.report["ExtensionAttribute"].datasetLabel == (
        "ExtensionAttribute"
    )


def test_long_class_names_are_truncated(model):
    name = "AVeryLongClassNameThatExceedsTheLimit"
    model.classes[name] = ModelClass(
        obj_name=name,
        apiClass=APIClass(
            obj_name=name,
            properties={
                "id": APIClassProperty(
                    obj_name="id", types={"string"}, cardinality="1"
                )
            },
        ),
    )
    rec = TemplateReport(model).report[name]
    assert rec.fileName == name[:27] + ".xpt"


def test_system_columns_come_first(report):
    names = [a.name for a in report.report["Study"].attributes]
    assert names[: len(SYSTEM_NAMES)] == SYSTEM_NAMES


def test_columns(report):
    assert {
        n: (a.label, a.dtype, a.card)
        for n, a in attrs(report, "ScheduleTimeline").items()
    } == {
        "id": ("(Schedule Timeline Id)", "String", "[1]"),
        "name": ("Schedule Timeline Name", "String", "[1]"),
        "instances": (
            "Schedule Timeline Instances [Any Exist]",
            "Boolean",
            "ScheduledActivityInstance[0..*] / "
            "ScheduledDecisionInstance[0..*]",
        ),
        "entryId": (
            "Schedule Timeline Entry [Identifier]",
            "String",
            "[1] (ScheduledActivityInstance.id / "
            "ScheduledDecisionInstance.id)",
        ),
        "instanceType": ("(Schedule Timeline Instance Type)", "String", "[1]"),
    }


def test_type_map(report):
    weight = attrs(report, "ScheduledActivityInstance")["weight"]
    assert (weight.dtype, weight.card) == ("Float", "[0..1]")


def test_many_references(report):
    cat = attrs(report, "ScheduledDecisionInstance")["categoryIds"]
    assert cat.label == "Decision Categories [Identifiers] [Any Exist]"
    assert cat.dtype == "Boolean"
    assert cat.card == "string[0..*] (ScheduledActivityInstance.id)"


def test_excluded_properties(report, capsys):
    assert "extensionAttributes" not in attrs(report, "Study")


def test_excluded_properties_are_reported(model, capsys):
    TemplateReport(model)
    assert (
        "Ignoring excluded Study attribute: extensionAttributes"
        in capsys.readouterr().out
    )


def test_single_valued_relationship_is_flattened(model):
    model.classes["Study"].properties["versions"].cardinality = "0..1"
    study = attrs(TemplateReport(model), "Study")
    assert study["versions"].label == "Study Versions [Exists]"
    assert study["versions"].card == "StudyVersion[0..1]"
    flat = study["versions.versionIdentifier"]
    assert flat.label == "Study Versions / Study Version Identifier"
    assert flat.dtype == "String"
    assert flat.card == "StudyVersion[0..1]>versionIdentifier[1]"


def test_circular_relationship_is_cut(model, capsys):
    model.classes["Study"].properties["parent"] = ModelClassProperty(
        obj_name="parent",
        umlProperty=UMLClassProperty(
            obj_name="parent", types={"Study"}, cardinality="0..1"
        ),
        apiProperty=APIClassProperty(
            obj_name="parent", types={"Study"}, cardinality="0..1"
        ),
    )
    study = attrs(TemplateReport(model), "Study")
    # One level of the self-reference is expanded, then it stops.
    assert study["parent"].label.endswith("[Exists]")
    assert "parent.name" in study
    assert not [n for n in study if n.startswith("parent.parent")]
    assert (
        "Circular relationship in Study: parent contains parent"
        in capsys.readouterr().out
    )


class TestClassRecordHelpers:
    @pytest.mark.parametrize(
        ("name", "desc"),
        [
            ("defaultConditionId", "Default Condition Id"),
            ("Study", "Study"),
            ("ScheduleTimeline", "Schedule Timeline"),
        ],
    )
    def test_name_to_desc(self, name, desc):
        assert ClassRecord.name_to_desc(name) == desc

    def test_abstract_types_are_expanded(self, report, model):
        rec = report.report["ScheduleTimeline"]
        prop = model.classes["ScheduleTimeline"].properties["instances"]
        assert rec.get_types(prop) == [
            "ScheduledActivityInstance",
            "ScheduledDecisionInstance",
        ]

    def test_is_complex_datatype(self, report):
        rec = report.report["Study"]
        assert rec.is_complex_datatype(["StudyVersion"])
        assert not rec.is_complex_datatype(["string"])


class TestWrite:
    @pytest.fixture
    def sheets(self, report, tmp_path):
        path = tmp_path / "template.xlsx"
        report.write(str(path))
        return read_xlsx(path)

    def test_sheet_names(self, sheets, report):
        assert list(sheets) == (
            ["Datasets"]
            + [r.fileName for r in report.report.values()]
            + [f"{t}.xpt" for t in TEST_DATA_TEMPLATE_PRIMITIVE_DATA_TYPES]
        )

    def test_datasets_index(self, sheets):
        rows = sheets["Datasets"]
        assert rows[0] == ["Filename", "Dataset Name", "Label"]
        assert ["Study.xpt", "Study", "Study"] in rows
        assert ["string.xpt", "string", "String Values"] in rows

    def test_class_sheet(self, sheets, report):
        rows = sheets["Study.xpt"]
        attributes = report.report["Study"].attributes
        assert rows[0] == [a.name for a in attributes]
        assert rows[1] == [a.label for a in attributes]
        assert rows[2] == [a.dtype for a in attributes]
        assert rows[3] == [a.card for a in attributes]

    def test_primitive_sheets(self, sheets):
        assert sheets["null.xpt"][0] == SYSTEM_NAMES + ["value"]
        assert sheets["null.xpt"][3][-1] == "[0]"
        assert sheets["boolean.xpt"][3][-1] == "[1]"

    def test_version_property(self, report, tmp_path):
        import openpyxl

        path = tmp_path / "template.xlsx"
        report.write(str(path))
        props = openpyxl.load_workbook(path).custom_doc_props
        assert props["USDM Version"].value == "9.9.9"
