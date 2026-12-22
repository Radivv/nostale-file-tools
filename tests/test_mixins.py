"""The window is put together from many classes; two of them with the same method name would silently replace each other."""
import ast
import glob
import os

FOLDER = os.path.join(os.path.dirname(__file__), "..", "nostale_tools")


def test_no_method_is_defined_twice():
    where: dict[str, list[str]] = {}
    for path in glob.glob(os.path.join(FOLDER, "gui*.py")):
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for cls in tree.body:
            if isinstance(cls, ast.ClassDef) and (cls.name.endswith("Mixin") or cls.name == "App"):
                for fn in cls.body:
                    names = [fn.name] if isinstance(fn, ast.FunctionDef) else \
                        [t.id for t in fn.targets if isinstance(t, ast.Name)] if isinstance(fn, ast.Assign) else []
                    for name in names:
                        where.setdefault(name, []).append(cls.name)
    assert {n: c for n, c in where.items() if len(c) > 1} == {}
