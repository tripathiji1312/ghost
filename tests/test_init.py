import ast
import json

from ghost.init import (
    CodeAnalyzer,
    add_parent_links,
    analyze_file,
    ensure_ghost_layout,
    ensure_gitignore,
    ghost_init,
)


class TestCodeAnalyzer:
    def test_empty_module(self):
        tree = ast.parse("")
        analyzer = CodeAnalyzer()
        analyzer.visit(tree)
        assert analyzer.functions == []
        assert analyzer.classes == {}

    def test_detects_top_level_functions(self):
        source = """
def foo():
    pass

def bar(x, y):
    return x + y
"""
        tree = ast.parse(source)
        add_parent_links(tree)
        analyzer = CodeAnalyzer()
        analyzer.visit(tree)
        assert "foo()" in analyzer.functions
        assert "bar(x, y)" in analyzer.functions

    def test_ignores_nested_functions(self):
        source = """
def outer():
    def inner():
        pass
    return inner
"""
        tree = ast.parse(source)
        add_parent_links(tree)
        analyzer = CodeAnalyzer()
        analyzer.visit(tree)
        assert "outer()" in analyzer.functions
        assert "inner()" not in analyzer.functions

    def test_detects_classes_and_methods(self):
        source = """
class MyClass:
    def method_a(self):
        pass

    def method_b(self, arg):
        pass
"""
        tree = ast.parse(source)
        add_parent_links(tree)
        analyzer = CodeAnalyzer()
        analyzer.visit(tree)
        assert "MyClass" in analyzer.classes
        assert "method_a" in analyzer.classes["MyClass"]
        assert "method_b" in analyzer.classes["MyClass"]

    def test_empty_class_has_no_methods(self):
        source = """
class Empty:
    pass
"""
        tree = ast.parse(source)
        add_parent_links(tree)
        analyzer = CodeAnalyzer()
        analyzer.visit(tree)
        assert "Empty" in analyzer.classes
        assert analyzer.classes["Empty"] == []


class TestAnalyzeFile:
    def test_analyzes_valid_python(self, tmp_path):
        py_file = tmp_path / "module.py"
        py_file.write_text("""
def greet(name):
    return f"Hi {name}"

class Handler:
    def run(self):
        pass
""")
        functions, classes = analyze_file(str(py_file))
        assert functions is not None
        assert classes is not None
        assert "greet(name)" in functions
        assert "Handler" in classes

    def test_returns_none_on_syntax_error(self, tmp_path):
        py_file = tmp_path / "broken.py"
        py_file.write_text("def foo(:\n    pass\n")
        result = analyze_file(str(py_file))
        assert result is None


class TestGhostLayout:
    def test_ghost_init_creates_runtime_layout(self, tmp_path):
        ghost_init(str(tmp_path))
        ghost_dir = tmp_path / ".ghost"
        assert (ghost_dir / "state.json").is_file()
        assert (ghost_dir / "logs").is_dir()
        assert (ghost_dir / "runs").is_dir()
        assert (ghost_dir / "context").is_dir()

    def test_state_json_is_valid_and_preserved(self, tmp_path):
        ensure_ghost_layout(str(tmp_path))
        state_path = tmp_path / ".ghost" / "state.json"
        assert json.loads(state_path.read_text()) == {"version": 1}

        state_path.write_text('{"custom": true}')
        ensure_ghost_layout(str(tmp_path))
        assert json.loads(state_path.read_text()) == {"custom": True}

    def test_gitignore_gets_ghost_and_env_entries(self, tmp_path):
        ensure_gitignore(str(tmp_path))
        lines = (tmp_path / ".gitignore").read_text().splitlines()
        assert ".ghost/" in lines
        assert ".env" in lines

    def test_gitignore_preserves_existing_entries_and_avoids_duplicates(self, tmp_path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("build/\n.env\n")
        ensure_gitignore(str(tmp_path))
        lines = gitignore.read_text().splitlines()
        assert "build/" in lines
        assert ".ghost/" in lines
        assert lines.count(".env") == 1
