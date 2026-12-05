"""Verifica que la vibracion que el juego manda al mando virtual llega al callback."""
import ctypes
import sys
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import ds4_bridge as m


class VIB(ctypes.Structure):
    _fields_ = [
        ("wLeftMotorSpeed", ctypes.c_ushort),
        ("wRightMotorSpeed", ctypes.c_ushort),
    ]


class XI_STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_ulong), ("pad", ctypes.c_byte * 12)]


xi = ctypes.windll.xinput1_4


def find_slot():
    for s in range(4):
        st = XI_STATE()
        if xi.XInputGetState(s, ctypes.byref(st)) == 0:
            return s
    return None


root = tk.Tk()
app = m.App(root)
res = {}


def start():
    res["slot"] = find_slot()
    xi.XInputSetState(res["slot"], ctypes.byref(VIB(32000, 16000)))
    root.after(500, check)


def check():
    res["pad_rumble"] = app.pad_rumble
    xi.XInputSetState(res["slot"], ctypes.byref(VIB(0, 0)))
    root.after(300, finish)


def finish():
    print("slot XInput:", res.get("slot"))
    print("pad_rumble recibido:", res.get("pad_rumble"))
    ok = res.get("pad_rumble") == (125, 62)
    print("RESULTADO:", "OK" if ok else "FALLO")
    root.destroy()


root.after(1000, start)
root.mainloop()
