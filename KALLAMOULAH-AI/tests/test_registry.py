import unittest

from kallamoulah_ai.registry import Registry


class RegistryTests(unittest.TestCase):
    def test_registered_factory_can_be_created(self):
        registry = Registry("test component")

        @registry.register("sample")
        def factory(value):
            return {"value": value}

        self.assertEqual(registry.create("sample", 7), {"value": 7})
        self.assertEqual(registry.names(), ("sample",))
        self.assertEqual(registry.create("sample", 8)["value"], 8)

    def test_duplicate_and_unknown_components_are_rejected(self):
        registry = Registry("test component")
        registry.register("sample")(lambda: "first")
        with self.assertRaisesRegex(ValueError, "already registered"):
            registry.register("sample")(lambda: "duplicate")
        with self.assertRaisesRegex(ValueError, "Unknown test component"):
            registry.create("missing")


if __name__ == "__main__":
    unittest.main()
