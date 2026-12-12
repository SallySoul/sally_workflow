import unittest

from src.greet import greet


class GreetTest(unittest.TestCase):
    def test_greet(self):
        self.assertEqual(greet("world"), "Hello, world.")


if __name__ == "__main__":
    unittest.main()
