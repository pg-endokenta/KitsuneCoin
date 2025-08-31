from __future__ import annotations

import pytest
from django.conf import settings
from pathlib import Path


@pytest.mark.django_db
def test_openapi_yaml_available():
    # Load static file from repo root
    root = Path(settings.BASE_DIR)
    text = (root / "openapi.yaml").read_text(encoding="utf-8")
    assert text.startswith("openapi: 3") or "\nopenapi: 3" in text
    assert "\npaths:" in text
