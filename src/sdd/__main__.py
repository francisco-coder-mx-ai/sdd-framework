"""
SDD Framework - CLI Entry Point

Allows running the SDD Framework as a module:
    python -m sdd [command] [options]
"""

import sys
from pathlib import Path

# Add the templates/scripts directory to the path
_FRAMEWORK_DIR = Path(__file__).parent.parent.parent
_SCRIPTS_DIR = _FRAMEWORK_DIR / "templates" / "scripts"

if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from sdd import main

if __name__ == "__main__":
    main()
