import ast
import sys

class LinterViolation:
    """Represents a single linter violation found in a file."""
    def __init__(self, filename: str, line: int, col: int, message: str, rule_id: str):
        self.filename = filename
        self.line = line
        self.col = col
        self.message = message
        self.rule_id = rule_id

    def __str__(self):
        return f"{self.filename}:{self.line}:{self.col}: {self.rule_id} {self.message}"

    def __repr__(self):
        return f"Violation({self.rule_id}, {self.filename}:{self.line}:{self.col}, '{self.message}')"


class NoAssertInTestVisitor(ast.NodeVisitor):
    """AST visitor to find test functions lacking assert statements."""
    def __init__(self, filename: str):
        self.filename = filename
        self.violations: list[LinterViolation] = []
        self._current_test_function: ast.FunctionDef | None = None
        self._has_assert_in_current_test: bool = False

    def visit_FunctionDef(self, node: ast.FunctionDef):
        if node.name.startswith("test_"):
            # This is potentially a test function
            self._current_test_function = node
            self._has_assert_in_current_test = False
            self.generic_visit(node)  # Visit children to find asserts

            # After visiting children, check if an assert was found
            if not self._has_assert_in_current_test:
                self.violations.append(
                    LinterViolation(
                        self.filename,
                        node.lineno,
                        node.col_offset,
                        f"Test function '{node.name}' has no assert statement.",
                        "TL002" # Test Linter Rule 002
                    )
                )
            self._current_test_function = None # Reset for next function
        else:
            # Not a test function, continue visiting children normally
            self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert):
        if self._current_test_function: # Only care about asserts within a test function context
            self._has_assert_in_current_test = True
        self.generic_visit(node)


def lint_file(filepath: str) -> list[LinterViolation]:
    """Parses a file and returns a list of linter violations."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=filepath)
    except FileNotFoundError:
        print(f"Error: File not found at {filepath}", file=sys.stderr)
        return []
    except SyntaxError as e:
        print(f"Error: Syntax error in {filepath}: {e}", file=sys.stderr)
        return []

    violations: list[LinterViolation] = []

    # Run TL002: No Assert In Test check
    no_assert_visitor = NoAssertInTestVisitor(filepath)
    no_assert_visitor.visit(tree)
    violations.extend(no_assert_visitor.violations)

    return violations

def main():
    """Main entry point for the linter CLI."""
    if len(sys.argv) < 2:
        print("Usage: python test_linter.py <file1> [file2 ...]", file=sys.stderr)
        sys.exit(1)

    all_violations: list[LinterViolation] = []
    for filepath in sys.argv[1:]:
        print(f"Linting {filepath}...")
        violations = lint_file(filepath)
        for violation in violations:
            print(violation)
        all_violations.extend(violations)

    if all_violations:
        print(f"\nFound {len(all_violations)} violations across all files.", file=sys.stderr)
        sys.exit(1)
    else:
        print("\nNo violations found.")
        sys.exit(0)

if __name__ == "__main__":
    main()
