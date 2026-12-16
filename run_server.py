"""Launch the development server without the debug reloader."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, ensure_ready

ensure_ready()
app.run(host="127.0.0.1", port=5000, debug=False)
