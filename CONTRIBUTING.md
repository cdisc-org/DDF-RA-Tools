# Contributions

Contribution is very welcome. All contributions must adhere to the following [Code of Conduct](CODE_OF_CONDUCT.md). If you are not familar with contributions, please checkout the documents under the [How To's](./HowTos).

## Directory Structure

File/Path | Content
-- | --
README.md | general project overview information
images | store any images referenced by other files
documents | store any files like documents, minutes, poster, presentations, papers etc. here (using repositories license)
ddf_ra_tools | the Python package: parsers, model and reports
tests | the pytest test suite and its test data (`tests/fixtures`)
.github/workflows | GitHub Actions workflows, including the test runs

## Running the tests

Every pull request must pass the test suite on Python 3.11, 3.12, 3.13 and 3.14. GitHub Actions runs it when a pull request is opened or updated, and on every push to `main`. To run it locally:

```bash
pip install -r requirements-dev.txt
pytest
```

- Add or update tests with every code change. `pytest` fails if coverage of `ddf_ra_tools` drops below 90%.
- Write report outputs to pytest's `tmp_path`, never to the repository root.
- If a change is meant to alter `main.py`'s outputs, run `pytest tests/integration --update-golden` and commit the updated files in `tests/fixtures/expected/` with the change, so reviewers can see the difference.
- Record a known, unfixed bug as a test marked `@pytest.mark.xfail(strict=True, reason="Issue #N: ...")`.
- Format code with [Black](https://black.readthedocs.io/) using a 79-character line length.

## License

By commiting to this repository you agree that the repositories license applied to the uploaded content. Do not upload documents using other licenses. If you want to reference files using a different license, just include a link and not the document itself.

