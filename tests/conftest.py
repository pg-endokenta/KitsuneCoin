from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
import importlib.util


# Ensure project root is on sys.path so 'app' can be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Require DRF to be installed; skip tests gracefully otherwise
if importlib.util.find_spec("rest_framework") is None:
    pytest.skip(
        "rest_framework not installed. Use 'uv sync --dev' and run via 'uv run pytest'",
        allow_module_level=True,
    )

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "app.core.settings")
django.setup()
