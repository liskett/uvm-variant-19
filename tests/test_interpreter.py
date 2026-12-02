"""Test decoding, memory operations and XML output of variant 19."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as element_tree

from src.assembler import assemble, encode_program
from src.interpreter import (
    MEMORY_SIZE,
    REGISTER_COUNT,
    VirtualMachine,
    decode_instruction,
    validate_range,
    write_dump,
)


SOURCE = Path(__file__).with_name("copy_array.yaml")
COMPARISON_SOURCE = Path(__file__).with_name("comparison.yaml")
COMPARISON_START = 300
COMPARISON_END = 302
COMPARISON_RESULTS = [1, 0, 0]
COMPARISON_CASES = ((5, 9, 1), (9, 5, 0), (5, 5, 0))
SOURCE_START = 100
DESTINATION_START = 200
DESTINATION_END = 202
VALUES = [12, 34, 56]
ZERO = 0
REFERENCE_COMMANDS = (
    ("72 41 01 00 00 0B", {"A": 114, "B": 321, "C": 22}),
    ("6A 3F B9 01 00 00", {"A": 106, "B": 63, "C": 882}),
    ("9B 81 10 00 00 00", {"A": 155, "B": 1, "C": 33}),
    ("8F 79 20 00 00 00", {"A": 143, "B": 121, "C": 64}),
)


def read_dump(path):
    """Read the addresses and integer values in an XML dump."""
    root = element_tree.parse(path).getroot()
    return {int(cell.attrib["address"]): int(cell.text) for cell in root}


def expected_dump():
    """Return the expected destination array indexed by memory address."""
    return dict(enumerate(VALUES, DESTINATION_START))


class InterpreterTests(unittest.TestCase):
    """Check machine state, instruction decoding and interpreter CLI."""

    def test_decoding(self):
        """Decode the four specification examples independently."""
        for text, fields in REFERENCE_COMMANDS:
            with self.subTest(fields=fields):
                self.assertEqual(decode_instruction(bytes.fromhex(text)),
                                 fields)

    def test_invalid_binary(self):
        """Reject truncated words, unknown opcodes and nonzero padding."""
        examples = ("72", "00 00 00 00 00 00", "72 00 00 00 00 80")
        for text in examples:
            with self.subTest(data=text):
                with self.assertRaises(ValueError):
                    decode_instruction(bytes.fromhex(text))

    def test_initial_state(self):
        """Keep code separate from zero-filled data and registers."""
        program = bytes.fromhex(REFERENCE_COMMANDS[0][0])
        machine = VirtualMachine(program)
        self.assertEqual(machine.program, program)
        self.assertEqual(len(machine.memory), MEMORY_SIZE)
        self.assertEqual(len(machine.registers), REGISTER_COUNT)
        self.assertFalse(any(machine.memory))
        self.assertFalse(any(machine.registers))

    def test_load_const(self):
        """Decode and execute a constant load from machine code."""
        text, fields = REFERENCE_COMMANDS[0]
        machine = VirtualMachine(bytes.fromhex(text))
        machine.run()
        self.assertEqual(machine.registers[fields["C"]], fields["B"])

    def test_copy_array(self):
        """Copy an initialized array without changing the source values."""
        program = encode_program(assemble(SOURCE))
        machine = VirtualMachine(program)
        machine.run()
        source_end = SOURCE_START + len(VALUES)
        dest_end = DESTINATION_END + 1
        self.assertEqual(machine.memory[SOURCE_START:source_end], VALUES)
        self.assertEqual(machine.memory[DESTINATION_START:dest_end], VALUES)
        self.assertEqual(machine.memory[DESTINATION_START - 1], ZERO)
        self.assertEqual(machine.memory[dest_end], ZERO)

    def test_invalid_write(self):
        """Reject an indirect address outside the data memory range."""
        machine = VirtualMachine(b"")
        address_register = 0
        value_register = 1
        machine.registers[address_register] = MEMORY_SIZE
        with self.assertRaises(ValueError):
            machine.write_mem(address_register, value_register)

    def test_less_than(self):
        """Execute comparison from reference bytes and preserve register C."""
        text, fields = REFERENCE_COMMANDS[-1]
        for left, right, expected in COMPARISON_CASES:
            with self.subTest(left=left, right=right):
                machine = VirtualMachine(bytes.fromhex(text))
                machine.registers[fields["B"]] = left
                machine.registers[fields["C"]] = right
                machine.run()
                self.assertEqual(machine.registers[fields["B"]], expected)
                self.assertEqual(machine.registers[fields["C"]], right)

    def test_less_than_same_register(self):
        """Compare a register with itself and store false as an integer."""
        machine = VirtualMachine(b"")
        register = 7
        machine.registers[register] = 15
        machine.less_than(register, register)
        self.assertEqual(machine.registers[register], ZERO)
        self.assertIs(type(machine.registers[register]), int)

    def test_comparison_program(self):
        """Run the assembly example and verify results in the XML dump."""
        program = encode_program(assemble(COMPARISON_SOURCE))
        machine = VirtualMachine(program)
        machine.run()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "comparison.xml"
            write_dump(machine.memory, path, COMPARISON_START,
                       COMPARISON_END)
            expected = dict(enumerate(COMPARISON_RESULTS, COMPARISON_START))
            self.assertEqual(read_dump(path), expected)

    def test_invalid_range(self):
        """Reject reversed ranges and endpoints outside data memory."""
        ranges = ((-1, ZERO), (ZERO, MEMORY_SIZE), (1, ZERO))
        for start, end in ranges:
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    validate_range(start, end)

    def test_dump(self):
        """Write the inclusive destination range as XML."""
        machine = VirtualMachine(encode_program(assemble(SOURCE)))
        machine.run()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dump.xml"
            write_dump(machine.memory, path, DESTINATION_START,
                       DESTINATION_END)
            self.assertEqual(read_dump(path), expected_dump())

    def test_cli(self):
        """Run the interpreter from a binary file and verify its XML dump."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "copy.bin"
            output = Path(directory) / "output" / "dump.xml"
            source.write_bytes(encode_program(assemble(SOURCE)))
            command = [
                sys.executable, "-B", "-m", "src.interpreter",
                str(source), str(output), str(DESTINATION_START),
                str(DESTINATION_END),
            ]
            subprocess.run(command, capture_output=True, check=True)
            self.assertEqual(read_dump(output), expected_dump())


if __name__ == "__main__":
    unittest.main()
