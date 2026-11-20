#!/usr/bin/env python3
"""Forward Django commands to the project root and its bundled environment."""
import os
import sys
from pathlib import Path


project_root = Path(__file__).resolve().parent.parent
python = project_root / "myenv" / "bin" / "python"
manage_py = project_root / "manage.py"

if not python.is_file():
    raise SystemExit(f"Project Python environment not found: {python}")

os.execv(str(python), [str(python), str(manage_py), *sys.argv[1:]])
