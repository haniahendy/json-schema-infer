"""Command line entry point.

infer:    jsoninfer infer doc1.json doc2.json ...  -> schema JSON
validate: jsoninfer validate --schema s.json doc.json -> violations
"""

from __future__ import annotations

import argparse
import json
import sys

from .infer import infer_schema
from .validate import validate


def _load(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="jsoninfer")
    sub = parser.add_subparsers(dest="command", required=True)
    p_inf = sub.add_parser("infer", help="infer a schema from documents")
    p_inf.add_argument("docs", nargs="+")
    p_val = sub.add_parser("validate", help="validate a document")
    p_val.add_argument("--schema", required=True)
    p_val.add_argument("doc")
    args = parser.parse_args(argv)

    if args.command == "infer":
        docs = [_load(p) for p in args.docs]
        print(json.dumps(infer_schema(docs), indent=2))
        return 0
    schema = _load(args.schema)
    violations = validate(_load(args.doc), schema)
    if violations:
        for v in violations:
            print(v)
        return 1
    print("valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
