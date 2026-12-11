"""Shared pytest fixtures for the DDF-RA-Tools test suite."""

import pytest

from helpers import MINI_DIR, write_ct_workbook

from ddf_ra_tools.model.model_class import ModelClassDict
from ddf_ra_tools.parsers.api_parser import APIParser
from ddf_ra_tools.parsers.ct_parser import CTParser
from ddf_ra_tools.parsers.xmi_parser import XMIParser


def pytest_addoption(parser):
    parser.addoption(
        "--update-golden",
        action="store_true",
        default=False,
        help=(
            "Regenerate the expected outputs in tests/fixtures/expected "
            "from the release test data instead of comparing against them."
        ),
    )


@pytest.fixture(scope="session")
def update_golden(request) -> bool:
    return request.config.getoption("--update-golden")


@pytest.fixture(scope="session")
def mini_xmi_path():
    return MINI_DIR / "USDM_UML.xmi"


@pytest.fixture(scope="session")
def mini_api_path():
    return MINI_DIR / "USDM_API.json"


@pytest.fixture(scope="session")
def mini_ct_path(tmp_path_factory):
    return write_ct_workbook(
        tmp_path_factory.mktemp("mini_ct") / "USDM_CT.xlsx"
    )


@pytest.fixture
def uml_dict(mini_xmi_path):
    return XMIParser(str(mini_xmi_path)).get_model()


@pytest.fixture
def api_dict(mini_api_path):
    return APIParser(str(mini_api_path)).get_model()


@pytest.fixture
def ct_dict(mini_ct_path, api_dict):
    return CTParser(
        ctFile=str(mini_ct_path), version=api_dict.version
    ).get_model()


@pytest.fixture
def model(uml_dict, ct_dict, api_dict):
    return ModelClassDict(umlDict=uml_dict, ctDict=ct_dict, apiDict=api_dict)
