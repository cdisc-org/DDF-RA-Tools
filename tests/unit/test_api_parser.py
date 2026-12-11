import json

import pytest

from ddf_ra_tools.parsers.api_parser import APIParser


def test_source_and_version(api_dict, mini_api_path):
    assert api_dict.source == str(mini_api_path)
    assert api_dict.version == "9.9.9"


def test_only_schemas_reachable_from_the_root_become_classes(api_dict):
    assert set(api_dict.classes) == {
        "Study",
        "ExtensionAttribute",
        "StudyVersion",
        "ScheduleTimeline",
        "ScheduledActivityInstance",
        "ScheduledDecisionInstance",
    }
    assert "Unreachable" not in api_dict.classes


def test_class_names_come_from_the_schema_title(api_dict):
    # Schema keys carry an "-Output" suffix; the title does not.
    assert all(not name.endswith("-Output") for name in api_dict.classes)


def test_api_classes_are_never_abstract(api_dict):
    assert {c.isAbstract for c in api_dict.classes.values()} == {False}


def test_properties_keep_schema_order(api_dict):
    assert list(api_dict.classes["ScheduleTimeline"].properties) == [
        "id",
        "extensionAttributes",
        "name",
        "instances",
        "entryId",
        "instanceType",
    ]


class TestTypes:
    @pytest.mark.parametrize(
        ("cls", "prop", "types"),
        [
            ("Study", "name", {"string"}),
            ("Study", "instanceType", {"string"}),  # const
            ("Study", "description", {"string"}),  # anyOf with null
            ("Study", "versions", {"StudyVersion"}),  # array of $ref
            ("Study", "extensionAttributes", {"ExtensionAttribute"}),
            (
                "ScheduleTimeline",
                "instances",
                {"ScheduledActivityInstance", "ScheduledDecisionInstance"},
            ),  # array of anyOf $refs
            ("ScheduledActivityInstance", "weight", {"number"}),
            ("ScheduledActivityInstance", "isOptional", {"boolean"}),
            ("ScheduledDecisionInstance", "categoryIds", {"string"}),
        ],
    )
    def test_inferred_types(self, api_dict, cls, prop, types):
        assert api_dict.classes[cls].properties[prop].types == types


class TestCardinality:
    @pytest.mark.parametrize(
        ("cls", "prop", "card"),
        [
            ("Study", "id", "1"),  # required
            ("Study", "instanceType", "1"),  # const
            ("Study", "description", "0..1"),  # nullable anyOf
            ("Study", "versions", "0..*"),  # array, default []
            ("ScheduleTimeline", "entryId", "1"),
            ("ScheduledActivityInstance", "defaultConditionId", "0..1"),
            ("ScheduledActivityInstance", "isOptional", "1"),
        ],
    )
    def test_from_mini_schema(self, api_dict, cls, prop, card):
        assert api_dict.classes[cls].properties[prop].cardinality == card

    @pytest.fixture
    def parser(self, mini_api_path):
        return APIParser(str(mini_api_path))

    @pytest.mark.parametrize(
        ("prop_def", "required", "card"),
        [
            ({"const": "X"}, [], "1"),
            ({"type": "array", "items": {}, "default": []}, [], "0..*"),
            ({"type": "array", "items": {}}, [], "1..*"),
            ({"type": "array", "items": {}, "default": []}, ["p"], "1..*"),
            ({"type": "array", "items": {}, "minItems": 2}, [], "2..*"),
            (
                {"type": "array", "items": {}, "minItems": 0, "maxItems": 3},
                [],
                "0..3",
            ),
            ({"type": "string"}, ["p"], "1"),
            ({"type": "string"}, [], "0..1"),
            # minLength without "required" still counts as mandatory.
            ({"type": "string", "minLength": 1}, [], "1"),
            # A nullable anyOf is optional even when required.
            (
                {"anyOf": [{"type": "string"}, {"type": "null"}]},
                ["p"],
                "0..1",
            ),
        ],
    )
    def test_rules(self, parser, prop_def, required, card):
        context = {"required": required}
        assert parser._get_card("p", prop_def, context) == card


def test_nested_anyof_and_null_only_branches(tmp_path):
    schema = {
        "info": {"version": "1"},
        "components": {
            "schemas": {
                "Study-Output": {
                    "title": "Study",
                    "properties": {
                        "value": {
                            "anyOf": [
                                {"type": "null"},
                                {
                                    "anyOf": [
                                        {"type": "integer"},
                                        {"type": "string"},
                                    ]
                                },
                            ]
                        },
                        "empty": {},
                    },
                    "required": [],
                }
            }
        },
    }
    path = tmp_path / "api.json"
    path.write_text(json.dumps(schema))
    props = APIParser(str(path)).get_model().classes["Study"].properties
    assert props["value"].types == {"integer", "string"}
    assert props["empty"].types == set()


def test_shared_schemas_are_parsed_once(api_dict):
    # ExtensionAttribute is referenced from every class but is one class.
    ext = api_dict.classes["ExtensionAttribute"]
    assert list(ext.properties) == ["id", "url", "instanceType"]
