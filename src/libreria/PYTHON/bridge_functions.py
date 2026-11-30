# ============================================================================
# NEVEN Bridge Functions — Excel <-> TaskPane bidirectional communication
# ============================================================================
# These functions are called from Excel formulas:
#   =P.Send(range, "key")     — Push data from Excel to TaskPane (via file)
#   =P.Receive("key")         — Pull data from TaskPane into Excel (via file)
#   =P.BridgeStatus()         — Check bridge buffer status
#
# Communication is via JSON files in C:\NEVEN\bridge\
# The HTTP server reads/writes the same files.
# ============================================================================

import json
import os
import time

_BRIDGE_DIR = r"C:\NEVEN\bridge"


def neven_bridge_send(columns, rows, key="default"):
    """
    Push data from Excel to the TaskPane bridge buffer.
    Writes a JSON file that the HTTP server can serve to the TaskPane.
    
    Args:
        columns: list of column names
        rows: list of lists (data rows)
        key: buffer key name
    
    Returns:
        str: "OK: N rows" or error message
    """
    try:
        os.makedirs(_BRIDGE_DIR, exist_ok=True)
        filepath = os.path.join(_BRIDGE_DIR, f"{key}.json")
        data = {
            "columns": columns,
            "rows": rows,
            "timestamp": time.time(),
            "source": "excel"
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        return f"OK: {len(rows)} rows -> {key}"
    except Exception as e:
        return f"Error: {e}"


def neven_bridge_receive(key="result"):
    """
    Pull data from the TaskPane bridge buffer into Excel.
    Reads a JSON file written by the HTTP server.
    
    Args:
        key: buffer key name
    
    Returns:
        The data or error message
    """
    try:
        filepath = os.path.join(_BRIDGE_DIR, f"{key}.json")
        if not os.path.isfile(filepath):
            return f"Empty: no data for '{key}'"
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get("data", data.get("rows", "Empty"))
    except Exception as e:
        return f"Error: {e}"


def neven_bridge_status():
    """
    Check which keys are available in the bridge.
    
    Returns:
        str: list of available keys
    """
    try:
        if not os.path.isdir(_BRIDGE_DIR):
            return "Empty: bridge dir not found"
        files = [f[:-5] for f in os.listdir(_BRIDGE_DIR) if f.endswith('.json')]
        if files:
            return "Keys: " + ", ".join(files)
        return "Empty: no data in bridge"
    except Exception as e:
        return f"Error: {e}"
