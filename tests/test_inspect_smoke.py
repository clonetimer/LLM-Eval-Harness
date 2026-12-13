import pytest

pytestmark = pytest.mark.inspect


def test_inspect_ai_imports() -> None:
    pytest.importorskip("inspect_ai")
