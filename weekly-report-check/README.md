# Weekly Report Check

Catch inconsistent values across columns before publishing a recurring CSV report. Each finding tells the analyst the physical line where the record begins, the column to edit, and the failed condition.

## Try it in one minute

Extract the project, open a terminal beside `pyproject.toml`, and use Python 3.11 or newer. The included JSON example runs offline with the standard library.

```sh
python -m reportcheck.cli examples/broken.csv --rules examples/sales.json
```

Expected findings on line 2:

```text
Line 2 [country_description] Expected 'India' when country_code equals 'IN'
Line 2 [invoice_date] Required when invoice_id is filled
```

Run the same command with `examples/weekly.csv` for a passing report. For the installed CLI and YAML support:

```sh
python -m pip install .
csv-check examples/weekly.csv --rules examples/sales.yml
```

Pass `--json` for machine-readable output. Exit 0 means the file passed, 1 means rows failed validation, and 2 means the checker could not read the inputs or apply the rules.

## Write a rule

```yaml
rules:
  - when: {column: country_code, equals: "IN"}
    then: {column: country_description, equals: "India"}
  - when: {column: invoice_id, filled: true}
    then: {column: invoice_date, required: true}
```

Use quoted strings for equality, including dates, numbers and codes with leading zeros. Comparisons are exact and case-sensitive. Presence checks ignore surrounding whitespace. Rules run independently. Use UTF-8 CSV with comma delimiters and a unique header for every column. Quoted commas and multiline cells are supported. A header-only report passes if its columns satisfy the configuration. Invalid row widths count as findings. Results include the total error count and the first 100 findings, in file order.

## Call the local REST API

Start `python -m reportcheck.api` in one terminal. In another, run this Python snippet from the project directory:

```python
import json
from pathlib import Path
from urllib.request import Request, urlopen

payload = json.loads(Path("examples/sales.json").read_text())
payload["csv"] = Path("examples/broken.csv").read_text()
request = Request("http://127.0.0.1:8080/validate",
                  data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
with urlopen(request) as response:
    print(json.load(response))
```

A completed check returns HTTP 200 and a `valid` boolean, including when rows fail. Malformed inputs return 400. The service listens on loopback and accepts JSON bodies up to 2 MiB. It processes the supplied text in memory.

## Run in GitHub Actions

CI checks pushes and pull requests, runs the tests on Python 3.11–3.13 and validates the example weekly report. In your own copy, change the CSV and rules paths in the `weekly-report` job in `.github/workflows/ci.yml`. Each run includes a readable job summary. To enforce it on pull requests, select its validation job as a required status check in your repository rules.

The `validate.yml` reusable workflow accepts paths relative to the calling repository. Its `use_checkout: true` option installs the checker from that checkout. After publication, another repository can call `OWNER/REPO/.github/workflows/validate.yml@v0.1.0` with its own `csv` and `rules` paths and omit `use_checkout`. Replace OWNER/REPO with the actual repository.

## Release

The proposed PyPI distribution name is `weekly-report-check`. Before initial publication, confirm name availability and configure PyPI Trusted Publishing for your GitHub owner, repository, workflow `release.yml`, and environment `pypi`. If you choose another name, update the package metadata and reusable workflow install command together.

Pushing a version tag such as `v0.1.0` runs CI, checks the tag against the package version, builds a wheel and source distribution, verifies the artifacts, installs the wheel in a fresh environment, and publishes via the protected release job. For subsequent releases, update the version in the package metadata and workflow install pin.

## Frictionless contribution

The standalone checker uses the Python CSV parser. The optional example demonstrates the same two business rules with Frictionless's built-in row constraints. It addresses the conditional equality and conditional presence cases in [frictionless-py issue 1742](https://github.com/frictionlessdata/frictionless-py/issues/1742).

```sh
python -m pip install ".[frictionless]"
python examples/frictionless_example.py
python -m unittest discover -s tests -v
```

For an upstream proposal, the example and two short CSV fixtures can be reviewed independently of the CLI. The example asserts that the clean fixture passes and both rules flag line 2 in the broken fixture.

## Pilot with a reporting team

Choose one report owner and one recurring export. Ask for an anonymized past mistake, encode it as a rule, and run it against last week's file before enabling a required check. Across two reporting cycles, tally distinct people who used the checker or corrected a finding, and separately record incorrect warnings. The adoption target is 10–15 repeat users.

## License

BSD 3-Clause. See LICENSE.
