import ast
import sys

class TestLinter(ast.NodeVisitor):
    def __init__(self):
        self.problems = []

    def visit_FunctionDef(self, node):
        # Only check functions that look like test functions
        if node.name.startswith('test_'):
            has_assert = False
            # Iterate through the function's body to find assert statements
            for item in node.body:
                if isinstance(item, ast.Expr) and isinstance(item.value, ast.Call) and isinstance(item.value.func, ast.Attribute):
                    # Check for common assert methods like self.assertEqual (unittest) or specific calls
                    if item.value.func.attr.startswith('assert'):
                        has_assert = True
                        break
                elif isinstance(item, ast.Assert):
                    has_assert = True
                    break
                # More complex check for pytest.raises or other context managers that imply an assertion
                elif isinstance(item, ast.With):
                    for withitem in item.items:
                        if isinstance(withitem.context_expr, ast.Call) and isinstance(withitem.context_expr.func, ast.Attribute) and withitem.context_expr.func.attr == 'raises':
                            # This is a basic detection for pytest.raises. Can be improved.
                            has_assert = True
                            break
                    if has_assert: # If found in a 'with' block, no need to check further
                        break

            if not has_assert:
                self.problems.append(
                    {
                        "type": "missing-assert",
                        "message": f"Test function '{node.name}' has no assert statements.",
                        "line": node.lineno,
                        "col": node.col_offset
                    }
                )
        self.generic_visit(node) # Continue visiting child nodes

def lint_file(filepath):
    """Parses a Python file and runs the linter visitor."""
    with open(filepath, 'r', encoding='utf-8') as f:
        tree = ast.parse(f.read(), filename=filepath)

    linter = TestLinter()
    linter.visit(tree)
    return linter.problems

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python test_linter.py <filepath>")
        sys.exit(1)

    filepath = sys.argv[1]
    print(f"Linting {filepath}...")
    issues = lint_file(filepath)

    if issues:
        for issue in issues:
            print(f"  [L{issue['line']}:{issue['col']}] {issue['message']}")
        sys.exit(1) # Indicate failure if issues are found
    else:
        print("  No issues found.")
        sys.exit(0)
