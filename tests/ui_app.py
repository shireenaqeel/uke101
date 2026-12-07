"""Entry point for NiceGUI's simulated-user tests (not collected by pytest).

The page modules register their routes at import time, so the app module is
reloaded inside each simulation's fresh NiceGUI context.
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import koa.app  # noqa: E402

importlib.reload(koa.app)

from nicegui import ui  # noqa: E402

ui.run(storage_secret="test", reload=False, show=False)
