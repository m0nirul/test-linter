import argparse
import ast
import os
import sys

class TestLinter(ast.NodeVisitor):
    """
    A simple linter for Python test files to catch common issues.
    """
    def __init__(self, filename):
        self.filename = filename
        self.issues = []
        # Store source code lines to check for comments near skipif
        with open(filename, 'r', encoding='utf-8') as f:
            self.source_lines = f.readlines()

    def report_issue(self, lineno, col_offset, message, level="INFO"):
        self.issues.append({
            "filename": self.filename,
            "lineno": lineno,
            "col_offset": col_offset,
            "message": message,
            "level": level
        })

    def visit_FunctionDef(self, node):
        """
        Visitor for function definitions.
        Checks for: 1. Test functions without any assert statements.
        """
        if node.name.startswith("test_"):
            # Feature: Flag test functions without any assert statements.
            has_assert = False
            for child in ast.walk(node):
                if isinstance(child, ast.Assert) or \
                   (isinstance(child, ast.Call) and 
                    isinstance(child.func, ast.Attribute) and 
                    child.func.attr.startswith('assert')):
                    has_assert = True
                    break
            
            if not has_assert:
                self.report_issue(
                    node.lineno,
                    node.col_offset,
                    f"Test function '{node.name}' has no assert statements.",
                    "WARN"
                )
        self.generic_visit(node) # Continue visiting children

    def visit_Call(self, node):
        """
        Visitor for function calls.
        Checks for: 1. `pytest.mark.skipif` or `unittest.skipIf` without an explanatory comment.
        """
        # Feature: Identify `pytest.mark.skipif` or `unittest.skipIf` without an explanatory comment.
        is_skip_call = False
        module_name = None

        if isinstance(node.func, ast.Attribute) and node.func.attr in ("skipif", "skipIf"):
            if isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "mark":
                # Potentially pytest.mark.skipif
                if isinstance(node.func.value.value, ast.Name) and node.func.value.value.id == "pytest":
                    is_skip_call = True
                    module_name = "pytest"
            elif isinstance(node.func.value, ast.Name) and node.func.value.id == "unittest":
                # Potentially unittest.skipIf
                is_skip_call = True
                module_name = "unittest"

        if is_skip_call:
            # Check for a comment on the same line or immediately preceding lines
            # This is a simplified check; robust comment detection is more complex.
            line_idx = node.lineno - 1
            found_comment = False
            # Check the line itself and up to 2 lines above for a comment
            for i in range(max(0, line_idx - 2), line_idx + 1):
                line = self.source_lines[i].strip()
                if '#' in line and line.strip().startswith('#'): # Simple check for full line comment
                    found_comment = True
                    break
                elif '#' in line and line.find('#') < line.find(f'{node.func.attr}('): # Inline comment after code
                    found_comment = True
                    break

            if not found_comment:
                self.report_issue(
                    node.lineno,
                    node.col_offset,
                    f"Potential '{module_name}.skipIf' or 'pytest.mark.skipif' without an explanatory comment.",
                    "INFO"
                )
        
        # Feature: Detect unused fixtures in pytest tests.
        # This feature requires more advanced AST analysis (e.g., symbol table, scope tracking)
        # which is beyond a simple NodeVisitor's capability in a single pass. 
        # A full implementation would typically involve a multi-pass approach or a more powerful 
        # library like 'astroid' or a custom symbol resolver.
        pass # Placeholder for future implementation

        self.generic_visit(node)

def lint_file(filepath):
    """Lints a single Python file."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=filepath)
        linter = TestLinter(filepath)
        linter.visit(tree)
        return linter.issues
    except SyntaxError as e:
        print(f"ERROR: Syntax error in {filepath}: {e}")
        return []
    except Exception as e:
        print(f"ERROR: Could not lint {filepath}: {e}")
        return []

def find_test_files(path):
    """Finds Python files that look like test files."""
    test_files = []
    if os.path.isfile(path):
        if path.endswith(".py") and (path.startswith("test_") or path.endswith("_test.py")):
            test_files.append(path)
    elif os.path.isdir(path):
        for root, _, files in os.walk(path):
            for file in files:
                if file.endswith(".py") and (file.startswith("test_") or file.endswith("_test.py")):
                    test_files.append(os.path.join(root, file))
    return test_files

def main():
    parser = argparse.ArgumentParser(
        description="A simple linter for Python test files to catch common issues."
    )
    parser.add_argument(
        "paths",
        metavar="PATH",
        nargs=":", # Allow 0 or more paths
        default=['.'], # Default to current directory if no path is given
        help="One or more file or directory paths to lint. Defaults to current directory."
    )
    args = parser.parse_args()

    all_issues = []
    for path in args.paths:
        test_files = find_test_files(path)
        if not test_files:
            print(f"INFO: No test files found in '{path}'. Skipping.")
            continue

        for filepath in test_files:
            print(f"Linting {filepath}...")
            issues = lint_file(filepath)
            all_issues.extend(issues)

    if all_issues:
        print("\n--- Linting Results ---")
        for issue in all_issues:
            print(
                f"[{issue['level']}] {issue['filename']}:{issue['lineno']}:{issue['col_offset']}: {issue['message']}"
            )
        sys.exit(1) # Exit with error code if issues found
    else:
        print("\nNo issues found. Good job!")
        sys.exit(0) # Exit successfully

if __name__ == "__main__":
    main()
