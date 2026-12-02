"""Verify three vector comparison programs through both CLI applications."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as element_tree


LEFT_START = 400
RIGHT_START = 500
RESULT_START = 600
DUMP_START = LEFT_START - 1
DUMP_END = 610
ZERO = 0
MIXED_LEFT = [1, 8, 3, 5, 0, 10, 7, 4, 9, 2]
MIXED_RIGHT = [2, 4, 3, 9, 0, 1, 8, 4, 6, 3]
MIXED_RESULT = [1, 0, 0, 1, 0, 0, 1, 0, 0, 1]
EQUAL_VALUES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
EQUAL_RESULT = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
BOUNDARY_LEFT = [0, 2147483646, 1, 50, 100, 200, 300, 400, 500, 600]
BOUNDARY_RIGHT = [1, 2147483647, 2, 51, 101, 201, 301, 401, 501, 601]
BOUNDARY_RESULT = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]


def run_program(source, directory):
    """Assemble, execute and read a program's complete test memory range."""
    binary = directory / "vector.bin"
    dump = directory / "vector.xml"
    assemble_command = [
        sys.executable, "-B", "-m", "src.assembler",
        str(source), str(binary),
    ]
    execute_command = [
        sys.executable, "-B", "-m", "src.interpreter",
        str(binary), str(dump), str(DUMP_START), str(DUMP_END),
    ]
    subprocess.run(assemble_command, capture_output=True, check=True)
    subprocess.run(execute_command, capture_output=True, check=True)
    root = element_tree.parse(dump).getroot()
    return {int(cell.attrib["address"]): int(cell.text) for cell in root}


def expected_memory(left, right, result):
    """Build expected memory with both inputs, output and untouched cells."""
    memory = dict.fromkeys(range(DUMP_START, DUMP_END + 1), ZERO)
    memory.update(enumerate(left, LEFT_START))
    memory.update(enumerate(right, RIGHT_START))
    memory.update(enumerate(result, RESULT_START))
    return memory


class VectorTests(unittest.TestCase):
    """Check independent examples with mixed, equal and boundary inputs."""

    def check_vector(self, name, left, right, result):
        """Compare all dumped cells with independently specified values."""
        source = Path(__file__).with_name(name)
        with tempfile.TemporaryDirectory() as directory:
            actual = run_program(source, Path(directory))
        self.assertEqual(actual, expected_memory(left, right, result))

    def test_mixed(self):
        """Compare vectors containing less, equal and greater pairs."""
        self.check_vector("vector_mixed.yaml", MIXED_LEFT, MIXED_RIGHT,
                          MIXED_RESULT)

    def test_equal(self):
        """Return false for all equal pairs without modifying inputs."""
        self.check_vector("vector_equal.yaml", EQUAL_VALUES, EQUAL_VALUES,
                          EQUAL_RESULT)

    def test_boundary(self):
        """Return true for all increasing pairs, including field limits."""
        self.check_vector("vector_boundary.yaml", BOUNDARY_LEFT,
                          BOUNDARY_RIGHT, BOUNDARY_RESULT)


if __name__ == "__main__":
    unittest.main()
