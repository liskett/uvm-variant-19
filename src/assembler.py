"""Translate YAML assembly into the fields of UVM instructions."""

import argparse
from pathlib import Path

import yaml


INSTRUCTION_SIZE = 6
OPCODE_WIDTH = 8
BYTE_ORDER = "little"
MIN_OPERAND = 0
FIELD_NAMES = ("B", "C")
INSTRUCTION_SPECS = {
    "load_const": (114, ("constant", "register"), (31, 7)),
    "read_mem": (106, ("register", "address"), (7, 19)),
    "write_mem": (155, ("address_register", "value_register"), (7, 7)),
    "less_than": (143, ("left_register", "right_register"), (7, 7)),
}

OPCODE_WIDTHS = {spec[0]: spec[2] for spec in INSTRUCTION_SPECS.values()}


def validate_operand(value, width, name):
    """Require an unsigned integer that fits the specified field."""
    limit = 2 ** width
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"Invalid operand {name}: {value!r}")
    if not MIN_OPERAND <= value < limit:
        raise ValueError(f"Invalid operand {name}: {value!r}")
    return value


def parse_instruction(command):
    """Convert one YAML mapping to a dictionary of fields A, B and C."""
    if not isinstance(command, dict):
        raise ValueError("Instruction must be a mapping")
    mnemonic = command.get("op")
    if not isinstance(mnemonic, str) or mnemonic not in INSTRUCTION_SPECS:
        raise ValueError(f"Unknown instruction: {mnemonic!r}")
    opcode, names, widths = INSTRUCTION_SPECS[mnemonic]
    if set(command) != {"op", *names}:
        raise ValueError(f"Expected operands for {mnemonic}: {names}")
    fields = {"A": opcode}
    for field, name, width in zip(FIELD_NAMES, names, widths):
        fields[field] = validate_operand(command[name], width, name)
    return fields


def assemble(source_path):
    """Read a YAML program and return its intermediate representation."""
    program = yaml.safe_load(source_path.read_text(encoding="utf-8"))
    if not isinstance(program, list):
        raise ValueError("Program must be a YAML list")
    return [parse_instruction(command) for command in program]


def encode_instruction(fields):
    """Pack one intermediate instruction into six little-endian bytes."""
    opcode = fields["A"]
    width_b, width_c = OPCODE_WIDTHS[opcode]
    operand_b = validate_operand(fields["B"], width_b, "B")
    operand_c = validate_operand(fields["C"], width_c, "C")
    shift_c = OPCODE_WIDTH + width_b
    word = opcode | (operand_b << OPCODE_WIDTH) | (operand_c << shift_c)
    return word.to_bytes(INSTRUCTION_SIZE, BYTE_ORDER)


def encode_program(instructions):
    """Concatenate encoded instructions in program order."""
    return b"".join(encode_instruction(fields) for fields in instructions)


def format_bytes(data):
    """Format a byte sequence as hexadecimal specification values."""
    return ", ".join(f"0x{value:02X}" for value in data)


def print_binary(data):
    """Print one hexadecimal line for every encoded instruction."""
    for offset in range(0, len(data), INSTRUCTION_SIZE):
        print(format_bytes(data[offset:offset + INSTRUCTION_SIZE]))


def create_parser():
    """Configure source, destination and test-mode CLI arguments."""
    parser = argparse.ArgumentParser(description="UVM assembler, variant 19")
    parser.add_argument("source", type=Path, help="Source YAML file")
    parser.add_argument("output", type=Path, help="Binary output file")
    parser.add_argument(
        "--test", action="store_true", help="Print encoded bytes"
    )
    return parser


def main():
    """Assemble a YAML program, save machine code and print its size."""
    parser = create_parser()
    args = parser.parse_args()
    try:
        instructions = assemble(args.source)
        data = encode_program(instructions)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
    except (OSError, ValueError, yaml.YAMLError) as error:
        parser.error(str(error))
    print(f"Binary size: {len(data)} bytes")
    if args.test:
        print_binary(data)


if __name__ == "__main__":
    main()
