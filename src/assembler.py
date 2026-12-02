"""Translate YAML assembly into the fields of UVM instructions."""

import argparse
from pathlib import Path

import yaml


MIN_OPERAND = 0
FIELD_NAMES = ("B", "C")
INSTRUCTION_SPECS = {
    "load_const": (114, ("constant", "register"), (31, 7)),
    "read_mem": (106, ("register", "address"), (7, 19)),
    "write_mem": (155, ("address_register", "value_register"), (7, 7)),
    "less_than": (143, ("left_register", "right_register"), (7, 7)),
}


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


def format_instruction(fields):
    """Format the intermediate fields like the specification examples."""
    return f"A={fields['A']}, B={fields['B']}, C={fields['C']}"


def create_parser():
    """Configure source, destination and test-mode CLI arguments."""
    parser = argparse.ArgumentParser(description="UVM assembler, variant 19")
    parser.add_argument("source", type=Path, help="Source YAML file")
    parser.add_argument("output", type=Path, help="Binary output (stage 2)")
    parser.add_argument("--test", action="store_true", help="Print IR")
    return parser


def main():
    """Run the stage-one assembler and optionally print its fields."""
    parser = create_parser()
    args = parser.parse_args()
    try:
        instructions = assemble(args.source)
    except (OSError, ValueError, yaml.YAMLError) as error:
        parser.error(str(error))
    if args.test:
        for fields in instructions:
            print(format_instruction(fields))


if __name__ == "__main__":
    main()
