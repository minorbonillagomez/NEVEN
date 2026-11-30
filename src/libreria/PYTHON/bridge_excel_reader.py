# ============================================================================
# NEVEN Bridge — Excel Range Reader
# ============================================================================
# Reads a range from the active Excel workbook and pushes to bridge.
# Called as: =NEVEN.P("exec(open(r'C:\NEVEN\functions\bridge_excel_reader.py').read())")
# Or with parameters via bridge_read_range(sheet, range_addr, key)
# ============================================================================

import json
import os
import time
import sys

_BRIDGE_DIR = r"C:\NEVEN\bridge"


def bridge_read_selection(key="default"):
    """
    Read the current selection from Excel via COM and push to bridge.
    Uses win32com to access Excel.Application.
    
    Returns:
        str: status message
    """
    try:
        import win32com.client
        xl = win32com.client.GetObject(Class="Excel.Application")
        sel = xl.Selection
        
        if sel is None:
            return "Error: no selection"
        
        rows = sel.Rows.Count
        cols = sel.Columns.Count
        
        if rows < 2:
            return "Error: need at least 2 rows (header + data)"
        
        # Read values
        values = sel.Value
        if rows == 1:
            values = [values]
        
        # First row = headers
        headers = [str(v) if v else f"Col{i+1}" for i, v in enumerate(values[0])]
        data_rows = []
        for r in range(1, rows):
            row = []
            for c in range(cols):
                val = values[r][c] if values[r][c] is not None else ""
                row.append(val)
            data_rows.append(row)
        
        # Write to bridge
        os.makedirs(_BRIDGE_DIR, exist_ok=True)
        filepath = os.path.join(_BRIDGE_DIR, f"{key}.json")
        payload = {
            "columns": headers,
            "rows": data_rows,
            "timestamp": time.time(),
            "source": "excel"
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f)
        
        return f"OK: {len(data_rows)} rows x {len(headers)} cols -> {key}"
    
    except ImportError:
        return "Error: pywin32 not installed (pip install pywin32)"
    except Exception as e:
        return f"Error: {e}"


def bridge_read_range(range_addr, sheet_name=None, key="default"):
    """
    Read a specific range from Excel via COM and push to bridge.
    
    Args:
        range_addr: e.g. "A1:D10"
        sheet_name: sheet name (None = active sheet)
        key: bridge key
    
    Returns:
        str: status message
    """
    try:
        import win32com.client
        xl = win32com.client.GetObject(Class="Excel.Application")
        wb = xl.ActiveWorkbook
        
        if sheet_name:
            ws = wb.Sheets(sheet_name)
        else:
            ws = xl.ActiveSheet
        
        rng = ws.Range(range_addr)
        rows = rng.Rows.Count
        cols = rng.Columns.Count
        
        if rows < 2:
            return "Error: need at least 2 rows (header + data)"
        
        values = rng.Value
        if rows == 1:
            values = [values]
        
        # First row = headers
        headers = [str(v) if v else f"Col{i+1}" for i, v in enumerate(values[0])]
        data_rows = []
        for r in range(1, rows):
            row = []
            for c in range(cols):
                val = values[r][c] if values[r][c] is not None else ""
                row.append(val)
            data_rows.append(row)
        
        # Write to bridge
        os.makedirs(_BRIDGE_DIR, exist_ok=True)
        filepath = os.path.join(_BRIDGE_DIR, f"{key}.json")
        payload = {
            "columns": headers,
            "rows": data_rows,
            "timestamp": time.time(),
            "source": "excel"
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f)
        
        return f"OK: {len(data_rows)} rows x {len(headers)} cols -> {key}"
    
    except ImportError:
        return "Error: pywin32 not installed (pip install pywin32)"
    except Exception as e:
        return f"Error: {e}"
