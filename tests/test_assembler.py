"""Test variant 19 instruction fields and input validation."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.assembler import (
    assemble,
    encode_instruction,
    encode_program,
    parse_instruction,
)


SOURCE = Path(__file__).with_name("specification.yaml")
EXPECTED = [
    {"A": 114, "B": 321, "C": 22},
    {"A": 106, "B": 63, "C": 882},
    {"A": 155, "B": 1, "C": 33},
    {"A": 143, "B": 121, "C": 64},
]
EXPECTED_BYTES = (
    bytes.fromhex("72 41 01 00 00 0B"),
    bytes.fromhex("6A 3F B9 01 00 00"),
    bytes.fromhex("9B 81 10 00 00 00"),
    bytes.fromhex("8F 79 20 00 00 00"),
)
EXPECTED_SIZE_OUTPUT = "Binary size: 24 bytes\n"
EXPECTED_OUTPUT = EXPECTED_SIZE_OUTPUT + (
    "0x72, 0x41, 0x01, 0x00, 0x00, 0x0B\n"
    "0x6A, 0x3F, 0xB9, 0x01, 0x00, 0x00\n"
    "0x9B, 0x81, 0x10, 0x00, 0x00, 0x00\n"
    "0x8F, 0x79, 0x20, 0x00, 0x00, 0x00\n"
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

    def test_encoding(self):
        """Match all four reference machine instructions independently."""
        for fields, expected in zip(EXPECTED, EXPECTED_BYTES):
            with self.subTest(fields=fields):
                self.assertEqual(encode_instruction(fields), expected)

    def test_program_encoding(self):
        """Preserve instruction order in the binary program."""
        self.assertEqual(encode_program(EXPECTED), b"".join(EXPECTED_BYTES))

    def test_empty_program(self):
        """Encode a program without instructions as empty bytes."""
        self.assertEqual(encode_program([]), b"")

    def test_cli(self):
        """Write the binary program and print bytes in test mode."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output" / "program.bin"
            command = [
                sys.executable, "-B", "-m", "src.assembler",
                str(SOURCE), str(output), "--test",
            ]
            result = subprocess.run(command, capture_output=True, check=True,
                                    text=True)
            self.assertEqual(result.stdout, EXPECTED_OUTPUT)
            self.assertEqual(output.read_bytes(), b"".join(EXPECTED_BYTES))

    def test_cli_normal_mode(self):
        """Write the same binary but print only its size without --test."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "program.bin"
            command = [
                sys.executable, "-B", "-m", "src.assembler",
                str(SOURCE), str(output),
            ]
            result = subprocess.run(command, capture_output=True, check=True,
                                    text=True)
            self.assertEqual(result.stdout, EXPECTED_SIZE_OUTPUT)
            self.assertEqual(output.read_bytes(), b"".join(EXPECTED_BYTES))

    def test_invalid_program(self):
        """Reject a YAML document that is not a list of instructions."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "invalid.yaml"
            source.write_text("op: read_mem", encoding="utf-8")
            with self.assertRaises(ValueError):
                assemble(source)


if __name__ == "__main__":
    unittest.main()
