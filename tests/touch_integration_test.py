"""Prueba de integracion del panel de touchpad usando un DS4 virtual."""
import sys
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import vgamepad as vg

import ds4_bridge as m

ds4 = vg.VDS4Gamepad()
root = tk.Tk()
app = m.App(root)
res = {}


def touch():
    ds4.touchpad((300, 200), (1200, 700))
    ds4.update()
    root.after(600, check)


def check():
    res["ds4"] = app.ds4_name
    res["touches"] = app.state.get("touches") if app.state else None
    res["dots"] = [app.touch_canvas.coords(d) for d in app.finger_dots]
    res["info"] = app.touch_info.cget("text")
    ds4.touchpad(None, None)
    ds4.update()
    root.after(400, finish)


def finish():
    print("DS4 detectado:", res.get("ds4"))
    print("touches:", res.get("touches"))
    print("dots:", res.get("dots"))
    print("info:", repr(res.get("info")))
    ok = (
        res.get("touches")
        and len(res["touches"]) == 2
        and abs(res["touches"][0][0] - 0.15625) < 0.01
        and abs(res["touches"][0][1] - 0.21739) < 0.01
        and len(res.get("dots", [])) == 2
        and "D1:" in (res.get("info") or "")
    )
    print("RESULTADO:", "OK" if ok else "FALLO")
    root.destroy()


root.after(1200, touch)
root.mainloop()
