import unittest

from jsoninfer import infer_schema, validate


class TestInfer(unittest.TestCase):
    def test_scalar_types(self):
        self.assertEqual(infer_schema([1, 2, 3])["type"], "integer")
        self.assertEqual(infer_schema([1, 2.5])["type"], "number")
        self.assertEqual(infer_schema(["a"])["type"], "string")
        self.assertEqual(infer_schema([True, 1])["type"],
                         ["boolean", "integer"])
        self.assertEqual(infer_schema([None, 1])["type"],
                         ["null", "integer"])

    def test_numeric_range_recorded(self):
        s = infer_schema([3, 1, 7])
        self.assertEqual(s["minimum"], 1.0)
        self.assertEqual(s["maximum"], 7.0)

    def test_string_enum_low_cardinality(self):
        s = infer_schema(["new", "paid", "new", "shipped"])
        self.assertEqual(s["enum"], ["new", "paid", "shipped"])

    def test_string_enum_overflow_dropped(self):
        s = infer_schema([f"value-{i}" for i in range(20)])
        self.assertNotIn("enum", s)

    def test_object_required_vs_optional(self):
        s = infer_schema([
            {"id": 1, "name": "a"},
            {"id": 2, "name": "b", "nick": "x"},
        ])
        self.assertEqual(s["required"], ["id", "name"])
        self.assertIn("nick", s["properties"])
        self.assertNotIn("nick", s["required"])

    def test_nested_and_arrays(self):
        s = infer_schema([{"user": {"id": 1}, "tags": ["a", "b"]}])
        self.assertEqual(s["properties"]["user"]["required"], ["id"])
        self.assertEqual(s["properties"]["tags"]["items"]["type"], "string")

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            infer_schema([])


class TestValidate(unittest.TestCase):
    def setUp(self):
        self.schema = infer_schema([
            {"id": 1, "status": "new", "total": 10.0},
            {"id": 2, "status": "paid", "total": 25.5},
        ])

    def test_valid_doc_passes(self):
        self.assertEqual(
            validate({"id": 1, "status": "paid", "total": 15.0},
                     self.schema), [])

    def test_missing_required(self):
        v = validate({"status": "new"}, self.schema)
        self.assertTrue(any("required" in x.message for x in v))

    def test_enum_violation(self):
        v = validate({"id": 3, "status": "weird", "total": 1.0},
                     self.schema)
        self.assertTrue(any("enum" in x.message for x in v))

    def test_type_violation(self):
        v = validate({"id": "three", "status": "new", "total": 1.0},
                     self.schema)
        self.assertTrue(any("not in" in x.message for x in v))

    def test_range_violation(self):
        schema = infer_schema([10, 20, 30])
        v = validate(99, schema)
        self.assertTrue(any("maximum" in x.message for x in v))

    def test_paths_in_nested_violations(self):
        schema = infer_schema([{"items": [{"sku": "a"}]}])
        v = validate({"items": [{"sku": 1}]}, schema)
        self.assertTrue(v[0].path.startswith("$.items[0]"))


if __name__ == "__main__":
    unittest.main()
