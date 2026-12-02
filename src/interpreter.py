"""Decode and execute variant 19 machine instructions."""

import argparse
from pathlib import Path
from xml.etree import ElementTree as element_tree

from src.assembler import (
    BYTE_ORDER,
    INSTRUCTION_SIZE,
    INSTRUCTION_SPECS,
    MIN_OPERAND,
    OPCODE_WIDTH,
    OPCODE_WIDTHS,
)


REGISTER_WIDTH = 7
ADDRESS_WIDTH = 19
REGISTER_COUNT = 2 ** REGISTER_WIDTH
MEMORY_SIZE = 2 ** ADDRESS_WIDTH
INITIAL_VALUE = 0
LOAD_OPCODE = INSTRUCTION_SPECS["load_const"][0]
READ_OPCODE = INSTRUCTION_SPECS["read_mem"][0]
WRITE_OPCODE = INSTRUCTION_SPECS["write_mem"][0]
LESS_THAN_OPCODE = INSTRUCTION_SPECS["less_than"][0]


def extract_field(word, offset, width):
    """Extract an unsigned bit field from a machine word."""
    mask = (2 ** width) - 1
    return (word >> offset) & mask


def decode_instruction(data):
    """Decode one complete machine instruction into fields A, B and C."""
    if len(data) != INSTRUCTION_SIZE:
        raise ValueError("Incomplete instruction")
    word = int.from_bytes(data, BYTE_ORDER)
    opcode = extract_field(word, MIN_OPERAND, OPCODE_WIDTH)
    if opcode not in OPCODE_WIDTHS:
        raise ValueError(f"Unknown opcode: {opcode}")
    width_b, width_c = OPCODE_WIDTHS[opcode]
    shift_c = OPCODE_WIDTH + width_b
    if word >> (shift_c + width_c):
        raise ValueError("Nonzero unused instruction bits")
    return {
        "A": opcode,
        "B": extract_field(word, OPCODE_WIDTH, width_b),
        "C": extract_field(word, shift_c, width_c),
    }


def validate_address(address):
    """Reject addresses outside data memory."""
    if not MIN_OPERAND <= address < MEMORY_SIZE:
        raise ValueError(f"Invalid memory address: {address}")


class VirtualMachine:
    """Hold separate instruction memory, data memory and registers."""

    def __init__(self, program):
        """Initialize machine state with zero-filled data and registers."""
        self.program = program
        self.memory = [INITIAL_VALUE] * MEMORY_SIZE
        self.registers = [INITIAL_VALUE] * REGISTER_COUNT
        self.handlers = {
            LOAD_OPCODE: self.load_const,
            READ_OPCODE: self.read_mem,
            WRITE_OPCODE: self.write_mem,
            LESS_THAN_OPCODE: self.less_than,
        }

    def load_const(self, operand_b, operand_c):
        """Load a constant into the destination register."""
        self.registers[operand_c] = operand_b

    def read_mem(self, operand_b, operand_c):
        """Read an addressed memory cell into a register."""
        self.registers[operand_b] = self.memory[operand_c]

    def write_mem(self, operand_b, operand_c):
        """Write a register value to the address in another register."""
        address = self.registers[operand_b]
        validate_address(address)
        self.memory[address] = self.registers[operand_c]

    def less_than(self, operand_b, operand_c):
        """Store the integer result of a strict comparison in register B."""
        left = self.registers[operand_b]
        right = self.registers[operand_c]
        self.registers[operand_b] = int(left < right)

    def execute(self, fields):
        """Dispatch one decoded instruction to its operation handler."""
        opcode = fields["A"]
        if opcode not in self.handlers:
            raise ValueError(f"Unsupported opcode: {opcode}")
        self.handlers[opcode](fields["B"], fields["C"])

    def run(self):
        """Fetch, decode and execute instructions in program order."""
        for offset in range(0, len(self.program), INSTRUCTION_SIZE):
            data = self.program[offset:offset + INSTRUCTION_SIZE]
            self.execute(decode_instruction(data))


def validate_range(start, end):
    """Validate both endpoints of an inclusive memory dump range."""
    validate_address(start)
    validate_address(end)
    if start > end:
        raise ValueError("Start address exceeds end address")


def write_dump(memory, destination, start, end):
    """Save the selected memory cells in an XML document."""
    validate_range(start, end)
    root = element_tree.Element("memory")
    for address in range(start, end + 1):
        cell = element_tree.SubElement(root, "cell", address=str(address))
        cell.text = str(memory[address])
    tree = element_tree.ElementTree(root)
    element_tree.indent(tree)
    destination.parent.mkdir(parents=True, exist_ok=True)
    tree.write(destination, encoding="utf-8", xml_declaration=True)


def create_parser():
    """Configure binary input, XML output and inclusive address bounds."""
    parser = argparse.ArgumentParser(description="UVM interpreter, variant 19")
    parser.add_argument("source", type=Path, help="Binary program file")
    parser.add_argument("output", type=Path, help="XML memory dump")
    parser.add_argument("start", type=int, help="First memory address")
    parser.add_argument("end", type=int, help="Last memory address")
    return parser


def main():
    """Execute a binary program and save the selected memory range."""
    parser = create_parser()
    args = parser.parse_args()
    try:
        validate_range(args.start, args.end)
        machine = VirtualMachine(args.source.read_bytes())
        machine.run()
        write_dump(machine.memory, args.output, args.start, args.end)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
