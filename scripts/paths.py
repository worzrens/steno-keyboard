"""The folders of the project, so that the scripts run from anywhere."""
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
STLS = ROOT / "stls"            # printable parts
WIRING = ROOT / "wiring"        # wiring instructions and pictures
RENDERS = ROOT / "renders"      # pictures of the keyboard
