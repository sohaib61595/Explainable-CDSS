import sys
from pathlib import Path

# Insert project root and src/ so both 'src.*' and 'cdss.*' are discoverable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = PROJECT_ROOT / "src"
for p in (str(PROJECT_ROOT), str(SRC_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)
