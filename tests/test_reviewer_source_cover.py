import ast
from pathlib import Path


def test_reviewer_does_not_inject_a_pdf_source_banner_on_either_side():
    addon = Path(__file__).resolve().parents[1] / "__init__.py"
    tree = ast.parse(addon.read_text())
    review_hooks = {"reviewer_did_show_question", "reviewer_did_show_answer"}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        hook = node.func.value
        if node.func.attr == "append" and isinstance(hook, ast.Attribute) and hook.attr in review_hooks:
            assert all(
                not isinstance(callback, ast.Name) or callback.id != "_sync_reviewer_source_cover"
                for callback in node.args
            ), f"{hook.attr} still injects the PDF source banner"
