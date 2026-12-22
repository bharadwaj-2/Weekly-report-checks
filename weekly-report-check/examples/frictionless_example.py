"""Runnable example for frictionless-py issue #1742, using trusted formulas."""
from pathlib import Path
from frictionless import checks, validate


def check_file(name):
    path = str(Path(__file__).with_name(name))
    rules = [
        checks.row_constraint(formula="country_code != 'IN' or country_description == 'India'"),
        checks.row_constraint(formula="not invoice_id or invoice_date != None"),
    ]
    return validate(path, checks=rules)


if __name__ == "__main__":
    good = check_file("weekly.csv")
    broken = check_file("broken.csv")
    assert good.valid, good
    errors = broken.tasks[0].errors
    assert [(e.type, e.row_number) for e in errors] == [("row-constraint", 2)] * 2, broken
    print(broken.flatten(["rowNumber", "type", "message"]))
