import ast
import os
from typing import List, Set, Type, Union


class LinterError:
    """Represents a single linting error."""

    def __init__(self, line: int, col: int, code: str, message: str, filename: str = ""):
        self.line = line
        self.col = col
        self.code = code
        self.message = message
        self.filename = filename

    def __str__(self):
        return f"{self.filename}:{self.line}:{self.col}: {self.code} {self.message}"

    def __repr__(self):
        return f"LinterError(line={self.line}, col={self.col}, code='{self.code}', message='{self.message}', filename='{self.filename}')"


class BaseCheckVisitor(ast.NodeVisitor):
    """Base class for all AST visitor-based checks."""

    def __init__(self):
        self.errors: List[LinterError] = []

    def add_error(self, node: ast.AST, code: str, message: str):
        self.errors.append(LinterError(node.lineno, node.col_offset, code, message))


class UnusedFixtureChecker(BaseCheckVisitor):
    """
    Detects unused pytest fixtures (TL001).
    The full logic for identifying unused fixtures will be completed in subsequent commits;
    this refactor focuses on establishing the visitor structure.
    """

    def __init__(self):
        super().__init__()
        self.defined_fixtures: Set[str] = set()
        self.used_fixtures: Set[str] = set()
        self.fixture_definitions: dict[str, ast.FunctionDef] = {}

    def visit_FunctionDef(self, node: ast.FunctionDef):
        is_fixture = False
        for decorator in node.decorator_list:
            if (isinstance(decorator, ast.Name) and decorator.id == 'pytest.fixture') or \
               (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) and
                decorator.func.attr == 'fixture' and isinstance(decorator.func.value, ast.Name) and
                decorator.func.value.id == 'pytest'):
                is_fixture = True
                self.defined_fixtures.add(node.name)
                self.fixture_definitions[node.name] = node
                break

        if node.name.startswith('test_'):
            # Fixtures used as parameters in test functions
            for arg in node.args.args:
                if isinstance(arg, ast.arg):
                    self.used_fixtures.add(arg.arg)

        # A real implementation would also track fixture usage within function bodies
        # and more complex scenarios. For this refactor, collecting definitions and
        # parameter usage is sufficient to demonstrate the mechanism.
        self.generic_visit(node)

    def finalize(self):
        """
        This method will be where the actual comparison and error reporting
        for unused fixtures happens after the AST traversal is complete.
        For now, it's a placeholder.
        """
        # Example of future logic:
        # unused = self.defined_fixtures - self.used_fixtures
        # for fixture_name in unused:
        #     node = self.fixture_definitions[fixture_name]
        #     self.add_error(node, "TL001", f"Unused pytest fixture '{fixture_name}'.")
        pass


class MissingAssertChecker(BaseCheckVisitor):
    """
    Flags test functions that do not contain any assert statements (TL002).
    """

    def __init__(self):
        super().__init__()
        self.in_test_function: bool = False
        self.has_assert: bool = False
        self.current_test_node: Union[ast.FunctionDef, None] = None

    def visit_FunctionDef(self, node: ast.FunctionDef):
        if node.name.startswith('test_'):
            self.in_test_function = True
            self.has_assert = False
            self.current_test_node = node
            self.generic_visit(node)
            if not self.has_assert:
                self.add_error(self.current_test_node, "TL002", "Test function does not contain any assert statements.")
            self.in_test_function = False
            self.current_test_node = None
        else:
            self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert):
        if self.in_test_function:
            self.has_assert = True
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        # Detect calls to 'pytest.fail' or similar that can act as asserts
        if self.in_test_function:
            if isinstance(node.func, ast.Attribute):
                # Check for pytest.fail()
                if node.func.attr == 'fail' and isinstance(node.func.value, ast.Name) and node.func.value.id == 'pytest':
                    self.has_assert = True
            # Simplistic check for direct 'fail' call, assuming it's imported (scope analysis is complex for basic linter)
            elif isinstance(node.func, ast.Name) and node.func.id == 'fail': 
                self.has_assert = True
        self.generic_visit(node)


class UncommentedSkipIfChecker(BaseCheckVisitor):
    """
    Identifies `pytest.mark.skipif` or `unittest.skipIf` without a clear
    explanatory reason argument (TL003).
    """

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._check_decorators(node)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self._check_decorators(node)
        self.generic_visit(node)

    def _check_decorators(self, node: Union[ast.FunctionDef, ast.ClassDef]):
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call):
                func = decorator.func
                skip_type = None
                # Check for pytest.mark.skipif
                if isinstance(func, ast.Attribute) and func.attr == 'skipif':
                    if isinstance(func.value, ast.Attribute) and func.value.attr == 'mark':
                        if isinstance(func.value.value, ast.Name) and func.value.value.id == 'pytest':
                            skip_type = "pytest.mark.skipif"
                # Check for unittest.skipIf
                elif isinstance(func, ast.Attribute) and func.attr == 'skipIf':
                    if isinstance(func.value, ast.Name) and func.value.id == 'unittest':
                        skip_type = "unittest.skipIf"

                if skip_type:
                    # Expecting at least two arguments: condition and reason
                    if len(decorator.args) < 2:
                        self.add_error(decorator, "TL003", f"'{skip_type}' decorator is missing a reason argument.")
                    else:
                        # The reason argument should ideally be a string literal or an f-string
                        reason_arg = decorator.args[1]
                        if not isinstance(reason_arg, (ast.Constant, ast.Str, ast.JoinedStr)):
                            self.add_error(decorator, "TL003", f"'{skip_type}' reason argument should be a clear string literal explaining the skip condition.")
                        # Further checks could ensure the string is non-empty, etc. (future work)


class Linter:
    """
    Main Linter class that orchestrates the checks by parsing the source code
    and running all registered check visitors.
    """

    def __init__(self, filename: str = "<stdin>"):
        self.filename = filename
        self.checks: List[BaseCheckVisitor] = [
            UnusedFixtureChecker(),
            MissingAssertChecker(),
            UncommentedSkipIfChecker(),
        ]

    def lint(self, source_code: str) -> List[LinterError]:
        """
        Lints the given source code and returns a list of LinterError objects.
        """
        tree = ast.parse(source_code, filename=self.filename)
        all_errors: List[LinterError] = []
        for check in self.checks:
            # Reset errors for the check for each lint run to allow Linter instance reuse
            check.errors = []
            check.visit(tree)
            # Run post-traversal logic for checks that need it
            if hasattr(check, 'finalize'):
                check.finalize()
            # Assign filename to errors before adding them to the global list
            for error in check.errors:
                error.filename = self.filename
            all_errors.extend(check.errors)
        return all_errors
