# -*- coding: utf-8 -*-
"""
Root-level config proxy forwarding to backend.config.
Ensures 'import config' always resolves regardless of execution directory.
"""
import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from backend.config import *
