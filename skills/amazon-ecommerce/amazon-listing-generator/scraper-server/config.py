"""
scraper-server configuration.
All values can be overridden via environment variables.
"""
import os
import sys
from pathlib import Path

# -- Project root (listing-generator/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# -- webclaw binary --
# Resolution order:
#   1. WEBCLAW_DIR env var (explicit override)
#   2. Same directory as this script/exe (bundled distribution)
#   3. Default dev path (../webclaw-v0.6.13-x86_64-pc-windows-msvc)
_WEBCLAW_DIR = os.environ.get("WEBCLAW_DIR", "")
if _WEBCLAW_DIR:
    WEBCLAW_BIN = str(Path(_WEBCLAW_DIR) / "webclaw.exe")
else:
    # Check bundled path first (same dir as exe/script)
    _bundled = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent / "webclaw.exe"
    if _bundled.is_file():
        WEBCLAW_BIN = str(_bundled)
    else:
        WEBCLAW_BIN = str(PROJECT_ROOT.parent / "webclaw-v0.6.13-x86_64-pc-windows-msvc" / "webclaw.exe")

# -- Server --
SERVER_HOST = os.environ.get("WEBCLAW_SERVER_HOST", "127.0.0.1")
SERVER_PORT = int(os.environ.get("WEBCLAW_SERVER_PORT", "9401"))
# Optional Bearer token (if set, must be included in Authorization header)
API_KEY = os.environ.get("WEBCLAW_SERVER_API_KEY", "")

# -- webclaw request settings --
WEBCLAW_TIMEOUT = int(os.environ.get("WEBCLAW_TIMEOUT", "45"))
WEBCLAW_RETRIES = int(os.environ.get("WEBCLAW_RETRIES", "3"))

# Browser profiles to rotate (safari-ios first — best Amazon success rate)
WEBCLAW_BROWSERS = os.environ.get(
    "WEBCLAW_BROWSERS", "safari-ios,chrome,firefox"
).split(",")

# Proxy for webclaw (set via WEBCLAW_PROXY env)
WEBCLAW_PROXY = os.environ.get("WEBCLAW_PROXY", "")

# Extra flags for webclaw CLI
WEBCLAW_EXTRA = os.environ.get("WEBCLAW_EXTRA_FLAGS", "")
WEBCLAW_EXTRA_FLAGS = WEBCLAW_EXTRA.split() if WEBCLAW_EXTRA else []

# -- Rate limiting --
REQUEST_DELAY_MIN = int(os.environ.get("REQUEST_DELAY_MIN", "25"))
REQUEST_DELAY_MAX = int(os.environ.get("REQUEST_DELAY_MAX", "35"))
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "5"))
BATCH_PAUSE = int(os.environ.get("BATCH_PAUSE", "120"))

# -- Cookie file for logged-in Amazon sessions --
# Export from Chrome Extension popup "Export Cookies" button,
# or use a browser extension like "EditThisCookie".
# Format: [{name, value, domain, path, ...}] (Chrome cookies API format)
WEBCLAW_COOKIE_FILE = os.environ.get("WEBCLAW_COOKIE_FILE", "")

# -- Amazon --
AMAZON_BASE = "https://www.amazon.com/dp/"
AMAZON_SEARCH_BASE = "https://www.{marketplace}/s"


def validate():
    """Check that webclaw binary exists. Called at server startup."""
    if not os.path.isfile(WEBCLAW_BIN):
        raise FileNotFoundError(
            f"webclaw binary not found at: {WEBCLAW_BIN}\n"
            f"Set WEBCLAW_DIR env var to the correct directory."
        )
    return True
