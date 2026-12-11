# Release test data

These are published USDM release artefacts. The end-to-end tests in
`tests/integration/test_pipeline.py` run `main.py` against them and compare
the outputs with `tests/fixtures/expected/`.

| Folder | Used as | USDM release |
|---|---|---|
| `curr/` | `resources/currRelease` | **v4.0.0** |
| `prev/` | `resources/prevRelease` | **v3.12.0** (public review release) |

v3.12.0 was chosen as "previous" because the delta reports then contain
added, modified and deleted entries in all three artefacts (225 UML, 99 API
and 509 CT rows). v3.13.0 has no model differences from v4.0.0.

## Source

The files are unmodified copies of the `Deliverables/` folder of
[cdisc-org/DDF-RA](https://github.com/cdisc-org/DDF-RA) at each release tag:

| File | Path at the tag | SHA-256 (v4.0.0) | SHA-256 (v3.12.0) |
|---|---|---|---|
| `USDM_UML.xmi` | `Deliverables/UML/USDM_UML.xmi` | `7ee0a12f92f164022a4ce53d4de900b506fd86089ccf7d1e1b0a7c7ea90e3117` | `f05d036680aee99ad1369c1f5a344951e6925ee7d6a2bdcff99c84de81ba002a` |
| `USDM_CT.xlsx` | `Deliverables/CT/USDM_CT.xlsx` | `a9efa740abc41299efa83607a0880012ac8dcc8df7db60259c2a7e96f42cd94f` | `2ea5e3836ad6594d2676e91af5dbdd9beb26d1e07552d08b297a01e8a5cf9c9c` |
| `USDM_API.json` | `Deliverables/API/USDM_API.json` | `dc4303bca26256c56e5cb83222e898a09a5244472f7fd092b425cc2b7568fe19` | `da185e73c38273106221657a4b1f8c8a0a2d77790107d377ea1cf8fa06bc303e` |

## Licence

Content from [cdisc-org/DDF-RA](https://github.com/cdisc-org/DDF-RA), used
under the [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) licence.

## Replacing the test data

1. Replace the three files in `curr/` and/or `prev/`, keeping the file names.
2. Update the tables above.
3. Regenerate the expected outputs and review the diff:

   ```bash
   pytest tests/integration --update-golden
   git diff --stat tests/fixtures/expected
   ```

4. Run `pytest` and commit the new test data and expected outputs together.
