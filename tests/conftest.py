"""Старые законы написаны по-русски, как и сама программа до 5.0. Английский проверяет test_i18n."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from sorter import i18n


@pytest.fixture(autouse=True)
def russian(monkeypatch):
    monkeypatch.setattr(i18n, "system_language", lambda: "ru")
    before = i18n.language()
    i18n.set_language("ru")
    yield
    i18n.set_language(before)
