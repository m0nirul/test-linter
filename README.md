# test-linter

A simple linter for Python test files to catch common issues and improve test quality.

## Features

This linter helps maintain high-quality Python test suites by detecting the following issues:

- **Unused Pytest Fixtures:** Identifies `pytest` fixtures that are defined but not used by any test functions within the same file. This helps in cleaning up test code and removing dead code.
- **Missing Assertions:** Flags test functions that do not contain any `assert` statements. Tests without assertions might not be effectively testing anything or might be incomplete.
- **Uncommented Skip Conditions:** Detects `pytest.mark.skipif` or `unittest.skipIf` decorators that lack an accompanying explanatory comment. While skipping tests can be necessary, explaining *why* a test is skipped improves maintainability and understanding.

## Installation

Since `test-linter` is a standalone script, you can simply clone the repository:

```bash
git clone https://github.com/your-org/test-linter.git
cd test-linter
```

It's recommended to install the dependencies in a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

To run the linter, execute the `test_linter.py` script and provide the path to the test files or directory you want to lint.

```bash
python test_linter.py <path_to_tests>
```

**Examples:**

Lint a single test file:
```bash
python test_linter.py tests/my_test_file.py
```

Lint an entire directory of test files:
```bash
python test_linter.py tests/
```

## Example Output

The linter will report issues found with the filename, line number, and a descriptive message.

```
test_example.py:10: Unused fixture 'my_fixture' detected.
test_example.py:25: Test function 'test_something_without_assert' has no assert statements.
test_example.py:40: pytest.mark.skipif detected without an explanatory comment: 'test_skip_without_comment'.
```

## Contributing

Contributions are welcome! Please see the issue tracker for ideas or submit pull requests.
