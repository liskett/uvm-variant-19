"""Test variant 19 instruction fields and input validation."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.assembler import assemble, parse_instruction


SOURCE = Path(__file__).with_name("specification.yaml")
EXPECTED = [
    {"A": 114, "B": 321, "C": 22},
    {"A": 106, "B": 63, "C": 882},
    {"A": 155, "B": 1, "C": 33},
    {"A": 143, "B": 121, "C": 64},
]
EXPECTED_OUTPUT = (
    "A=114, B=321, C=22\n"
    "A=106, B=63, C=882\n"
    "A=155, B=1, C=33\n"
    "A=143, B=121, C=64\n"
)


class AssemblerTests(unittest.TestCase):
    """Check the translation and command-line interface."""

    def test_specification(self):
        """Match every reference field from the specification."""
        self.assertEqual(assemble(SOURCE), EXPECTED)

    def test_invalid_commands(self):
        """Reject invalid mnemonics, operands and instruction shapes."""
        commands = [
            None,
            {"op": "unknown"},
            {"op": "load_const", "constant": 321},
            {"op": "load_const", "constant": -1, "register": 22},
            {"op": "load_const", "constant": True, "register": 22},
            {"op": "load_const", "constant": 321, "register": 128},
            {"op": "read_mem", "register": 63, "address": 524288},
        ]
        for command in commands:
            with self.subTest(command=command):
                with self.assertRaises(ValueError):
                    parse_instruction(command)

    def test_cli(self):
        """Print specification fields without producing a binary yet."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "program.bin"
            command = [
                sys.executable, "-B", "-m", "src.assembler",
                str(SOURCE), str(output), "--test",
            ]
            result = subprocess.run(command, capture_output=True, check=True,
                                    text=True)
            self.assertEqual(result.stdout, EXPECTED_OUTPUT)
            self.assertFalse(output.exists())

    def test_invalid_program(self):
        """Reject a YAML document that is not a list of instructions."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "invalid.yaml"
            source.write_text("op: read_mem", encoding="utf-8")
            with self.assertRaises(ValueError):
                assemble(source)


if __name__ == "__main__":
    unittest.main()
