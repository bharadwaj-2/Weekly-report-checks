import csv
from dataclasses import dataclass


class InputError(ValueError):
    """Invalid configuration or unreadable CSV."""


@dataclass(frozen=True)
class Rule:
    source: str
    trigger: str | None
    target: str
    expected: str | None

    def failure(self, row):
        source = row[self.source]
        active = bool(source.strip()) if self.trigger is None else source == self.trigger
        if not active:
            return None
        value = row[self.target]
        if self.expected is None and not value.strip():
            return f"Required when {self.source} is filled" if self.trigger is None else f"Required when {self.source} equals {self.trigger!r}"
        if self.expected is not None and value != self.expected:
            condition = "is filled" if self.trigger is None else f"equals {self.trigger!r}"
            return f"Expected {self.expected!r} when {self.source} {condition}"
        return None


def operand(obj, flag):
    if not isinstance(obj, dict) or not isinstance(obj.get("column"), str) or not obj["column"].strip():
        raise InputError("Each condition needs a column name")
    if set(obj) == {"column", "equals"} and isinstance(obj["equals"], str):
        return obj["column"], obj["equals"]
    if set(obj) == {"column", flag} and obj[flag] is True:
        return obj["column"], None
    raise InputError(f"Use a quoted equals value or {flag}: true")


def compile_rules(config):
    if not isinstance(config, dict) or set(config) != {"rules"} or not isinstance(config["rules"], list) or not config["rules"]:
        raise InputError("Expected a nonempty rules list")
    rules = []
    for entry in config["rules"]:
        if not isinstance(entry, dict) or set(entry) != {"when", "then"}:
            raise InputError("Each rule needs when and then")
        rules.append(Rule(*operand(entry["when"], "filled"), *operand(entry["then"], "required")))
    return rules


def validate(stream, config):
    rules = compile_rules(config)
    reader = csv.reader(stream, strict=True)
    errors = []
    total = rows = 0

    def record(line, column, message):
        nonlocal total
        total += 1
        if len(errors) < 100:
            errors.append(dict(line=line, column=column, message=message))

    try:
        headers = next(reader, [])
        if headers:
            headers[0] = headers[0].removeprefix("\ufeff")
        if not headers or any(not h.strip() for h in headers) or len(set(headers)) != len(headers):
            raise InputError("Expected unique, nonempty CSV headers")
        missing = {name for r in rules for name in (r.source, r.target)} - set(headers)
        if missing:
            raise InputError("Missing columns: " + ", ".join(sorted(missing)))
        while True:
            line = reader.line_num + 1
            fields = next(reader, None)
            if fields is None:
                break
            rows += 1
            if len(fields) != len(headers):
                record(line, None, f"Expected {len(headers)} fields, found {len(fields)}")
                continue
            row = dict(zip(headers, fields))
            for rule in rules:
                message = rule.failure(row)
                if message:
                    record(line, rule.target, message)
    except csv.Error as exc:
        raise InputError(f"Malformed CSV near line {reader.line_num}: {exc}") from exc
    return dict(valid=total == 0, rows=rows, error_count=total, errors=errors)
