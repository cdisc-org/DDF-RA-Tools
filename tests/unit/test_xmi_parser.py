import pytest

from ddf_ra_tools.parsers.xmi_parser import XMIParser


@pytest.fixture
def xmi_variant(tmp_path, mini_xmi_path):
    """Write a copy of the miniature XMI with text replacements applied."""

    def make(*replacements):
        text = mini_xmi_path.read_text(encoding="utf-8")
        for old, new in replacements:
            assert old in text, f"fixture text not found: {old}"
            text = text.replace(old, new, 1)
        path = tmp_path / "USDM_UML.xmi"
        path.write_text(text, encoding="utf-8")
        return XMIParser(str(path)).get_model()

    return make


def test_source_and_version(uml_dict, mini_xmi_path):
    assert uml_dict.source == str(mini_xmi_path)
    # Read from the "USDM" Logical diagram, not the first diagram.
    assert uml_dict.version == "9.9.9"


def test_finds_classes_in_nested_packages(uml_dict):
    assert list(uml_dict.classes) == [
        "Study",
        "StudyVersion",
        "ScheduleTimeline",
        "ScheduledInstance",
        "ScheduledActivityInstance",
        "ScheduledDecisionInstance",
    ]


class TestIsAbstract:
    def test_true(self, uml_dict):
        assert uml_dict.classes["ScheduledInstance"].isAbstract is True

    def test_missing_attribute_is_concrete(self, uml_dict):
        assert uml_dict.classes["Study"].isAbstract is False

    @pytest.mark.parametrize(
        ("value", "expected"),
        [("true", True), ("TRUE", True), ("false", False), ("False", False)],
    )
    def test_explicit_values(self, xmi_variant, value, expected):
        # Issue #10: isAbstract="false" used to be read as abstract.
        mdl = xmi_variant(
            ('name="Study">', f'name="Study" isAbstract="{value}">')
        )
        assert mdl.classes["Study"].isAbstract is expected


class TestGeneralization:
    def test_super_and_sub_classes(self, uml_dict):
        assert uml_dict.classes["ScheduledActivityInstance"].superClasses == [
            "ScheduledInstance"
        ]
        assert uml_dict.classes["ScheduledInstance"].subClasses == [
            "ScheduledActivityInstance",
            "ScheduledDecisionInstance",
        ]
        assert uml_dict.classes["Study"].superClasses == []

    def test_inherited_properties_are_copied_with_origin(self, uml_dict):
        props = uml_dict.classes["ScheduledDecisionInstance"].properties
        assert list(props) == [
            "id",
            "name",
            "defaultCondition",
            "decisionDate",
            "categories",
        ]
        for name in ("id", "name", "defaultCondition"):
            assert props[name].inheritedFrom == "ScheduledInstance"
        for name in ("decisionDate", "categories"):
            assert props[name].inheritedFrom is None

    def test_super_class_keeps_its_own_properties(self, uml_dict):
        props = uml_dict.classes["ScheduledInstance"].properties
        assert {p.inheritedFrom for p in props.values()} == {None}


class TestAttributes:
    @pytest.mark.parametrize(
        ("cls", "attr", "dtype", "card"),
        [
            ("Study", "id", "String", "1"),
            ("Study", "description", "String", "0..1"),
            ("ScheduledActivityInstance", "weight", "Float", "0..1"),
            ("ScheduledActivityInstance", "isOptional", "Boolean", "1"),
            ("ScheduledDecisionInstance", "decisionDate", "Date", "0..1"),
        ],
    )
    def test_type_and_cardinality(self, uml_dict, cls, attr, dtype, card):
        prop = uml_dict.classes[cls].properties[attr]
        assert prop.types == {dtype}
        assert prop.cardinality == card
        assert prop.modelRepresentation == "Attribute"

    def test_unnamed_owned_attributes_are_ignored(self, xmi_variant):
        mdl = xmi_variant(
            (
                '<ownedAttribute xmi:type="uml:Property" '
                'xmi:id="A_Study_name" name="name"/>',
                '<ownedAttribute xmi:type="uml:Property" '
                'xmi:id="A_Study_name" name="name"/>'
                '<ownedAttribute xmi:type="uml:Property" xmi:id="A_anon"/>',
            )
        )
        assert list(mdl.classes["Study"].properties) == [
            "id",
            "name",
            "description",
            "versions",
        ]


class TestRelationships:
    @pytest.mark.parametrize(
        ("cls", "rel", "target", "card"),
        [
            ("Study", "versions", "StudyVersion", "0..*"),
            ("ScheduleTimeline", "instances", "ScheduledInstance", "0..*"),
            ("ScheduleTimeline", "entry", "ScheduledInstance", "1"),
            (
                "ScheduledDecisionInstance",
                "categories",
                "ScheduledActivityInstance",
                "0..*",
            ),
        ],
    )
    def test_target_and_cardinality(self, uml_dict, cls, rel, target, card):
        prop = uml_dict.classes[cls].properties[rel]
        assert prop.types == {target}
        assert prop.cardinality == card
        assert prop.modelRepresentation == "Relationship"

    def test_unnamed_connectors_are_ignored(self, uml_dict):
        # The generalization connector from ScheduledActivityInstance has no
        # name, so it must not become a property.
        props = uml_dict.classes["ScheduledActivityInstance"].properties
        assert set(props) == {
            "id",
            "name",
            "defaultCondition",
            "weight",
            "isOptional",
        }

    def test_same_name_connectors_combine_targets(self, xmi_variant):
        extra = (
            '<connector xmi:idref="R_categories2" name="categories">'
            '<source xmi:idref="C_ScheduledDecisionInstance">'
            '<type multiplicity="0..*"/></source>'
            '<target xmi:idref="C_ScheduleTimeline">'
            '<type multiplicity="0..*"/></target></connector>'
        )
        mdl = xmi_variant(("<connectors>", "<connectors>" + extra))
        prop = mdl.classes["ScheduledDecisionInstance"].properties[
            "categories"
        ]
        assert prop.types == {"ScheduledActivityInstance", "ScheduleTimeline"}
