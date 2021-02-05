# test-linter

A simple linter for Python test files to catch common issues and improve test quality.
It automatically identifies potential problems in `pytest` or `unittest` test suites,
such as unused fixtures, missing assertions, or conditionally skipped tests without comments,
making tests more robust and maintainable.

## Features

- Detect unused fixtures in pytest tests.
- Flag test functions without any assert statements.
- Identify `pytest.mark.skipif` or `unittest.skipIf` without an explanatory comment.

## Installation

To get started, clone the repository and install the dependencies:

```bash
git clone https://github.com/your-org/test-linter.git
cd test-linter
pip install -r requirements.txt
# Or, for editable installation (development):
# pip install -e .
```

## Usage

Run the linter against a specific file or a directory containing your test files:

```bash
python test_linter.py tests/my_feature/
python test_linter.py tests/test_example.py
```

Example Output:

```
Linting tests/test_example.py...
[WARN] tests/test_example.py:7:4: Test function 'test_function_no_assert' has no assert statements.
[INFO] tests/test_example.py:12:12: Potential 'pytest.skipif' or 'unittest.skipIf' without an explanatory comment.

--- Linting Results ---
[WARN] tests/test_example.py:7:4: Test function 'test_function_no_assert' has no assert statements.
[INFO] tests/test_example.py:12:12: Potential 'pytest.skipif' or 'unittest.skipIf' without an explanatory comment.
```

## Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.