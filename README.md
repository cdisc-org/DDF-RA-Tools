# DDF-RA Tools 

[![Tests](https://github.com/cdisc-org/DDF-RA-Tools/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/cdisc-org/DDF-RA-Tools/actions/workflows/tests.yml)
![Python 3.11 | 3.12 | 3.13 | 3.14](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)

This repository is used to contain code for tools used to create, manage, check, collate and utilize USDM artefacts for the DDF-RA project. It is meant to allow anyone working with the results and discussions to allow flexible collaboration and follow up projects.

## Description

The main purpose of DDF-RA Tools is to contain code for tools for the management and use of USDM artefacts within the DDF-RA project, including the automated creation of USDM deliverables.

## Outputs

Run `python main.py` from the repository root. It reads the UML model (`USDM_UML.xmi`), the Controlled Terminology workbook (`USDM_CT.xlsx`) and the OpenAPI schema (`USDM_API.json`) from `resources/currRelease/` and `resources/prevRelease/`, then writes the following files to the repository root. File names are set in `ddf_ra_tools/config/__init__.py`.

### Release-to-release comparisons

Produced by `DeltaReport` (`ddf_ra_tools/reports/delta.py`). Each file compares one artefact in the current release with the same artefact in the previous release, listing classes and properties that were added, removed or changed. Changed items show the attribute with its old and new values.

| File | Compares |
|---|---|
| `UML_DELTA.csv` | The UML model |
| `API_DELTA.csv` | The OpenAPI schema |
| `CT_DELTA.csv` | The Controlled Terminology |

### Outputs from the merged model

The UML, API and CT of the current release are merged into one model, and these reports are built from it:

| File | Report | Contents |
|---|---|---|
| `dataStructure.yml` | `DataStructureReport` | A YAML description of every class: NCI C-code, preferred term, definition, abstract/concrete, superclasses and subclasses, and each attribute's types (`$ref`s), cardinality, relationship type and inheritance. |
| `dataDictionary.MD` | `DataDictionaryReport` | A Markdown data dictionary with one table per class, listing each attribute's data type, NCI code, cardinality, preferred term and definition. |
| `alignment.csv` | `AlignmentReport` | Mismatches between the UML, API and CT, such as missing classes or attributes and differences in data type, cardinality, CT role or inheritance. Items configured as API-only are left out. |
| `CORE Test Data Template.xlsx` | `TestDataTemplateReport` | An Excel workbook for writing CORE conformance-rule test data, with a `Datasets` index sheet and one sheet per USDM class. Abstract types are replaced by their concrete subclasses. |

## Running the tests

The test suite needs Python 3.11 or later and no network access:

```bash
pip install -r requirements-dev.txt
pytest
```

`pytest` also measures coverage of `ddf_ra_tools` and fails if it drops below 90%. The tests run on Python 3.11, 3.12, 3.13 and 3.14 in GitHub Actions for every pull request and every push to `main`.

| Folder | Contents |
|---|---|
| `tests/unit/` | Parsers, model classes and utilities, using a small hand-written model in `tests/fixtures/mini/` |
| `tests/reports/` | Each report, using the same small model |
| `tests/integration/` | Runs `main.py` against real USDM releases (v4.0.0 compared with v3.12.0, in `tests/fixtures/release/`) and compares every output with `tests/fixtures/expected/` |

If a change is meant to alter the outputs, regenerate the expected files and review the diff:

```bash
pytest tests/integration --update-golden
git diff tests/fixtures/expected
```

Known open bugs are recorded as tests marked `xfail(strict=True)`. When the bug is fixed, the test starts to pass, which fails the run as a reminder to remove the marker.

## Contribution

Contribution is very welcome. When you contribute to this repository you are doing so under the below licenses. Please checkout [Contribution](CONTRIBUTING.md) for additional information. All contributions must adhere to the following [Code of Conduct](CODE_OF_CONDUCT.md).

## License

![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg) ![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-blue.svg)

### Code & Scripts

This project is using the [MIT](http://www.opensource.org/licenses/MIT "The MIT License | Open Source Initiative") license (see [`LICENSE`](LICENSE)) for code and scripts.

### Content

The content files like documentation and minutes are released under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). This does not include trademark permissions.

## Re-use

When you re-use the source, keep or copy the license information also in the source code files. When you re-use the source in proprietary software or distribute binaries (derived or underived), copy additionally the license text to a third-party-licenses file or similar.

When you want to re-use and refer to the content, please do so like the following:

> Content based on [DDF-RA-Tools (GitHub)](https://github.com/cdisc-org/DDF-RA-Tools) used under the [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) license.




