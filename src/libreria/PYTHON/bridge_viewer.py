# ============================================================================
# NEVEN Bridge Viewer Signal
# ============================================================================
# Escribe al bridge cual viewer esta activo para que el TaskPane
# lo cargue automaticamente.
# ============================================================================

import json
import os
import time

_BRIDGE_DIR = r"C:\NEVEN\bridge"


def _signal_active_viewer(filename):
    """Escribe al bridge el viewer activo."""
    try:
        os.makedirs(_BRIDGE_DIR, exist_ok=True)
        filepath = os.path.join(_BRIDGE_DIR, "active_viewer.json")
        payload = {
            "file": filename,
            "timestamp": time.time(),
            "source": "excel"
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f)
    except Exception:
        pass
