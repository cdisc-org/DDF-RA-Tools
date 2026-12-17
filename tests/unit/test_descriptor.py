"""Tests for Descriptor and the per-source model dataclasses."""

import pytest

from ddf_ra_tools.model.api_class import APIClass
from ddf_ra_tools.model.api_class_property import APIClassProperty
from ddf_ra_tools.model.ct_class import CTClass
from ddf_ra_tools.model.ct_class_property import CTClassProperty
from ddf_ra_tools.model.descriptor import Descriptor
from ddf_ra_tools.model.uml_class import UMLClass
from ddf_ra_tools.model.uml_class_property import UMLClassProperty


class TestDescriptor:
    def test_repr_is_the_field_dict(self):
        assert repr(Descriptor(obj_name="Study")) == "{'obj_name': 'Study'}"

    def test_hash_is_based_on_name_only(self):
        a = UMLClass(obj_name="Study", isAbstract=True)
        b = UMLClass(obj_name="Study", isAbstract=False)
        assert hash(a) == hash(b) == hash("Study")

    def test_equal_when_every_field_matches(self):
        assert UMLClass(obj_name="Study", isAbstract=False) == UMLClass(
            obj_name="Study", isAbstract=False
        )

    def test_not_equal_when_a_field_differs(self):
        assert UMLClass(obj_name="Study", isAbstract=False) != UMLClass(
            obj_name="Study", isAbstract=True
        )

    def test_different_types_compare_shared_fields_only(self):
        # UMLClass and APIClass share obj_name, isAbstract and properties.
        uml = UMLClass(obj_name="Study", isAbstract=False, properties={})
        api = APIClass(obj_name="Study", isAbstract=False, properties={})
        assert uml == api
        api.isAbstract = True
        assert uml != api

    @pytest.mark.parametrize("cls", [UMLClass, APIClass])
    def test_classes_are_usable_as_set_members(self, cls):
        assert len({cls(obj_name="A"), cls(obj_name="A")}) == 1


class TestAPIClassPropertySynonyms:
    @pytest.mark.parametrize(
        ("name", "synonyms"),
        [
            ("name", set()),
            ("id", set()),
            ("entryId", {"entry"}),
            ("defaultConditionId", {"defaultCondition"}),
            (
                "relativeToScheduledInstanceId",
                {"relativeToScheduledInstance"},
            ),
            ("studyIds", {"study", "studies"}),
            ("categoryIds", {"category", "categories"}),
            ("bcCategoryIds", {"bcCategory", "bcCategories"}),
        ],
    )
    def test_id_suffix_synonyms(self, name, synonyms):
        assert APIClassProperty(obj_name=name).synonyms == synonyms

    @pytest.mark.parametrize(
        ("name", "synonyms"),
        [
            # Nouns overridden in config with inflect_engine.defnoun().
            ("contextIds", {"context"}),
            ("previousIds", {"previous"}),
            ("appliesToIds", {"appliesTo"}),
            ("subsetOfIds", {"subsetOf"}),
        ],
    )
    def test_configured_plural_overrides(self, name, synonyms):
        assert APIClassProperty(obj_name=name).synonyms == synonyms

    def test_surrounding_whitespace_is_ignored(self):
        assert APIClassProperty(obj_name=" entryId ").synonyms == {"entry"}

    def test_defaults(self):
        prop = APIClassProperty(obj_name="name")
        assert prop.types == set()
        assert prop.cardinality is None


class TestCTClassProperty:
    @pytest.mark.parametrize(
        ("role", "representation"),
        [
            ("Attribute", "Attribute"),
            ("Relationship", "Relationship"),
            ("Complex Datatype Relationship", "Attribute"),
            (None, None),
        ],
    )
    def test_model_representation_from_role(self, role, representation):
        prop = CTClassProperty(obj_name="x", role=role)
        assert prop.modelRepresentation == representation

    def test_equality_includes_ct_fields(self):
        a = CTClassProperty(obj_name="x", role="Attribute", defNciCode="C1")
        b = CTClassProperty(obj_name="x", role="Attribute", defNciCode="C2")
        assert a != b


class TestDefaults:
    def test_uml_class(self):
        cls = UMLClass(obj_name="X")
        assert cls.isAbstract is None
        assert cls.properties == {}
        assert cls.superClasses == []
        assert cls.subClasses == []

    def test_uml_class_property(self):
        prop = UMLClassProperty(obj_name="x")
        assert prop.types == set()
        assert prop.inheritedFrom is None

    def test_api_class(self):
        cls = APIClass(obj_name="X")
        assert cls.isAbstract is False
        assert cls.properties == {}

    def test_mutable_defaults_are_not_shared(self):
        a, b = UMLClass(obj_name="A"), UMLClass(obj_name="B")
        a.subClasses.append("C")
        assert b.subClasses == []
