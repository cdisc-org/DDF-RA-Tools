import pytest

from ddf_ra_tools.model.uml_class import UMLClass, UMLClassDict
from ddf_ra_tools.model.ct_class import CTClass, CTClassDict
from ddf_ra_tools.utils import add_sub_classes, format_value, get_card


class TestGetCard:
    @pytest.mark.parametrize(
        ("low", "high", "expected"),
        [
            ("1", "1", "1"),
            ("0", "0", "0"),
            ("0", "1", "0..1"),
            ("0", "*", "0..*"),
            ("1", "*", "1..*"),
            ("1", None, "1"),
            ("1", "", "1"),
        ],
    )
    def test_from_bounds(self, low, high, expected):
        assert get_card(cardLow=low, cardHigh=high) == expected

    def test_cardinality_passthrough_without_bounds(self):
        assert get_card(cardinality="0..*") == "0..*"

    def test_bounds_take_precedence_over_cardinality(self):
        assert get_card(cardinality="0..*", cardLow="1", cardHigh="1") == "1"

    def test_nothing_given(self):
        assert get_card() is None


class TestFormatValue:
    def test_set_is_sorted_and_joined(self):
        assert format_value({"b", "c", "a"}) == "a, b, c"

    def test_list_keeps_its_order(self):
        assert format_value(["b", "c", "a"]) == "b, c, a"

    @pytest.mark.parametrize("value", ["text", None, 1])
    def test_scalars_pass_through(self, value):
        assert format_value(value) == value

    def test_empty_collections(self):
        assert format_value(set()) == ""
        assert format_value([]) == ""


class TestAddSubClasses:
    def test_uml_dict(self):
        mdl = UMLClassDict(
            source="test",
            version="1",
            classes={
                "Base": UMLClass(obj_name="Base"),
                "A": UMLClass(obj_name="A", superClasses=["Base"]),
                "B": UMLClass(obj_name="B", superClasses=["Base"]),
                "Other": UMLClass(obj_name="Other"),
            },
        )
        add_sub_classes(mdl)
        assert mdl.classes["Base"].subClasses == ["A", "B"]
        assert mdl.classes["A"].subClasses == []
        assert mdl.classes["Other"].subClasses == []

    def test_ct_dict_with_multiple_super_classes(self):
        mdl = CTClassDict(
            source="test",
            version="1",
            classes={
                "X": CTClass(obj_name="X"),
                "Y": CTClass(obj_name="Y"),
                "Z": CTClass(obj_name="Z", superClasses=["X", "Y"]),
            },
        )
        add_sub_classes(mdl)
        assert mdl.classes["X"].subClasses == ["Z"]
        assert mdl.classes["Y"].subClasses == ["Z"]
