# json-schema-infer

Infer a JSON-Schema-shaped contract from sample documents, then
validate new documents against it. Types merge across samples
(int + float -> number, absent keys -> optional), low-cardinality
strings become enums, numbers record their observed range. Drift
becomes visible the day a producer changes shape.

Pure Python 3.10+, zero dependencies.

## Usage

```bash
PYTHONPATH=src python3 -m jsoninfer.cli infer samples/*.json > schema.json
PYTHONPATH=src python3 -m jsoninfer.cli validate --schema schema.json new_doc.json
```

```
$.id: 3 above maximum 2.0
$.status: 'weird' not in enum ['new', 'paid']
$.total: 99.0 above maximum 25.5
```

Validation lists every violation with a JSON path; exit code 1 when
any exist. Arrays infer an item schema from all observed items; nested
objects recurse; `required` = present in every sample.

## Honest limits

- The schema describes what was *seen*, nothing more: two samples give
  tight enums and ranges that legitimate new values will violate.
  Inferred contracts need a decent sample size - or manual relaxation -
  before they belong in a pipeline gate.
- Enum inference caps at 8 distinct strings, then drops the enum
  entirely (a high-cardinality field is not an enum).
- Range validation is strict min/max from samples; there is no
  percentile slack or opt-out per field yet.
- Unknown extra keys are allowed (open objects); there is no
  `additionalProperties: false` mode.
- Not full JSON Schema: no formats, patterns, or conditionals. The
  output is shaped like a subset of it deliberately.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

13 tests: type unification, range recording, enum threshold, required
vs optional, nested objects and arrays, and validation violations for
missing keys, enums, types, ranges, and nested paths.
