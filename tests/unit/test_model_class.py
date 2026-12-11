"""Tests for merging the UML, API and CT sources into one model."""

import pytest

from ddf_ra_tools.model.api_class import APIClass, APIClassDict
from ddf_ra_tools.model.api_class_property import APIClassProperty
from ddf_ra_tools.model.ct_class import CTClass, CTClassDict
from ddf_ra_tools.model.ct_class_property import CTClassProperty
from ddf_ra_tools.model.model_class import ModelClass, ModelClassDict
from ddf_ra_tools.model.model_class_property import ModelClassProperty
from ddf_ra_tools.model.uml_class import UMLClass, UMLClassDict
from ddf_ra_tools.model.uml_class_property import UMLClassProperty


class TestModelClassDict:
    def test_source_and_version(self, model):
        assert model.source == "All"
        assert model.version == "9.9.9"

    def test_version_prefers_uml(self):
        mdl = ModelClassDict(
            umlDict=UMLClassDict(source="u", version="1"),
            ctDict=CTClassDict(source="c", version="2"),
            apiDict=APIClassDict(source="a", version="3"),
        )
        assert mdl.version == "1"

    def test_classes_from_any_source_sorted_by_name(self, model):
        assert list(model.classes) == [
            "ExtensionAttribute",
            "ScheduleTimeline",
            "ScheduledActivityInstance",
            "ScheduledDecisionInstance",
            "ScheduledInstance",
            "Study",
            "StudyVersion",
        ]

    def test_class_in_one_source_only(self, model):
        ext = model.classes["ExtensionAttribute"]
        assert ext.apiClass is not None
        assert ext.umlClass is None and ext.ctClass is None

    def test_source_dicts_are_not_modified(self, uml_dict, ct_dict, api_dict):
        before = {n: list(c.properties) for n, c in uml_dict.classes.items()}
        ModelClassDict(umlDict=uml_dict, ctDict=ct_dict, apiDict=api_dict)
        after = {n: list(c.properties) for n, c in uml_dict.classes.items()}
        assert before == after


class TestModelClass:
    def test_modifier(self, model):
        assert model.classes["ScheduledInstance"].modifier == "Abstract"
        assert model.classes["Study"].modifier == "Concrete"
        assert model.classes["ExtensionAttribute"].modifier == "Concrete"

    def test_source_properties_are_popped_into_the_merge(self, model):
        cls = model.classes["Study"]
        assert cls.umlClass.properties == {}
        assert cls.apiClass.properties == {}
        assert cls.ctClass.properties == {}
        assert cls.properties["name"].umlProperty.obj_name == "name"
        assert cls.properties["name"].apiProperty.obj_name == "name"
        assert cls.properties["name"].ctProperty.obj_name == "name"

    def test_property_order_uml_then_api_then_ct(self, model):
        assert list(model.classes["Study"].properties) == [
            "id",
            "name",
            "description",
            "versions",
            "extensionAttributes",
            "instanceType",
        ]

    def test_combined_keys(self):
        cls = ModelClass(obj_name="X")
        assert cls.combined_keys(
            {"a": 1, "b": 1}, {"b": 1, "c": 1}, {"d": 1, "a": 1}
        ) == ["a", "b", "c", "d"]


class TestIdReferences:
    def test_singular_id_is_folded_into_relationship(self, model):
        props = model.classes["ScheduleTimeline"].properties
        assert "entryId" not in props
        entry = props["entry"]
        assert entry.relationshipType == "Ref"
        assert entry.apiProperty.obj_name == "entryId"
        assert entry.apiProperty.types == {"string"}
        assert entry.umlProperty.types == {"ScheduledInstance"}

    def test_plural_ids_are_folded_using_inflect(self, model):
        props = model.classes["ScheduledDecisionInstance"].properties
        assert "categoryIds" not in props
        assert props["categories"].relationshipType == "Ref"
        assert props["categories"].apiProperty.obj_name == "categoryIds"

    def test_embedded_relationships_stay_values(self, model):
        prop = model.classes["ScheduleTimeline"].properties["instances"]
        assert prop.relationshipType == "Value"

    def test_id_without_uml_or_ct_synonym_is_kept(self):
        cls = ModelClass(
            obj_name="X",
            apiClass=APIClass(
                obj_name="X",
                properties={"fooId": APIClassProperty(obj_name="fooId")},
            ),
        )
        assert list(cls.properties) == ["fooId"]
        assert cls.properties["fooId"].relationshipType == "Value"

    def test_existing_api_property_for_synonym_is_reported(self, capsys):
        cls = ModelClass(
            obj_name="X",
            umlClass=UMLClass(
                obj_name="X",
                properties={"foo": UMLClassProperty(obj_name="foo")},
            ),
            apiClass=APIClass(
                obj_name="X",
                properties={
                    "foo": APIClassProperty(obj_name="foo"),
                    "fooId": APIClassProperty(obj_name="fooId"),
                },
            ),
        )
        assert "There is already an API property for X.foo" in (
            capsys.readouterr().out
        )
        assert list(cls.properties) == ["foo"]
        assert cls.properties["foo"].apiProperty.obj_name == "foo"
        assert cls.properties["foo"].relationshipType == "Ref"


class TestModelClassProperty:
    def test_uml_types_and_cardinality_win(self, model):
        # Issue #1: the API's concrete types are lost here.
        prop = model.classes["ScheduleTimeline"].properties["instances"]
        assert prop.types == {"ScheduledInstance"}
        assert prop.apiProperty.types == {
            "ScheduledActivityInstance",
            "ScheduledDecisionInstance",
        }

    def test_api_values_used_without_uml(self, model):
        prop = model.classes["Study"].properties["instanceType"]
        assert prop.types == {"string"}
        assert prop.cardinality == "1"
        assert prop.modelName is None

    def test_model_name_and_representation(self, model):
        prop = model.classes["Study"].properties["versions"]
        assert prop.modelName == "versions"
        assert prop.modelRepresentation == "Relationship"

    @pytest.mark.parametrize(
        ("uml_rep", "ct_role", "expected"),
        [
            ("Attribute", "Relationship", "Attribute"),
            (None, "Relationship", "Relationship"),
            (None, "Complex Datatype Relationship", "Attribute"),
            (None, None, None),
        ],
    )
    def test_representation_prefers_uml(self, uml_rep, ct_role, expected):
        prop = ModelClassProperty(
            obj_name="p",
            umlProperty=UMLClassProperty(
                obj_name="p", modelRepresentation=uml_rep
            ),
            ctProperty=CTClassProperty(obj_name="p", role=ct_role),
        )
        assert prop.modelRepresentation == expected

    def test_defaults_without_sources(self):
        prop = ModelClassProperty(obj_name="p")
        assert prop.types == set()
        assert prop.cardinality is None
        assert prop.relationshipType == "Value"
        assert prop.modelName is None


def test_ct_only_class():
    mdl = ModelClassDict(
        umlDict=UMLClassDict(source="u", version="1"),
        ctDict=CTClassDict(
            source="c",
            version="1",
            classes={"OnlyCT": CTClass(obj_name="OnlyCT")},
        ),
        apiDict=APIClassDict(source="a", version="1"),
    )
    cls = mdl.classes["OnlyCT"]
    assert cls.ctClass is not None
    assert cls.umlClass is None and cls.apiClass is None
    assert cls.modifier == "Concrete"
