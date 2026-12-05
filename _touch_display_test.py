"""Comprueba que el panel dibuja y MUEVE los dedos cuando llegan eventos reales.

Inyecta eventos CONTROLLERTOUCHPADMOTION en la app (mismo instance_id que el
DS4 detectado) y verifica que las coordenadas y los puntos cambian.
"""
import sys
import tkinter as tk

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import pygame

import ds4_bridge as m

root = tk.Tk()
app = m.App(root)
res = {}


def step1():
    if app.ds4_instance is None:
        res["error"] = "sin DS4 detectado"
        root.after(100, finish)
        return
    pygame.event.post(
        pygame.event.Event(
            pygame.CONTROLLERTOUCHPADMOTION,
            instance_id=app.ds4_instance,
            touch_id=0,
            finger_id=0,
            x=0.30,
            y=0.40,
            pressure=1.0,
        )
    )
    root.after(300, step2)


def step2():
    pygame.event.post(
        pygame.event.Event(
            pygame.CONTROLLERTOUCHPADMOTION,
            instance_id=app.ds4_instance,
            touch_id=0,
            finger_id=0,
            x=0.70,
            y=0.80,
            pressure=1.0,
        )
    )
    root.after(300, check)


def check():
    res["touches"] = app.state.get("touches") if app.state else None
    res["unsupported"] = app.state.get("touch_unsupported") if app.state else None
    res["dots"] = [app.touch_canvas.coords(d) for d in app.finger_dots]
    res["info"] = app.touch_info.cget("text")
    root.after(100, finish)


def finish():
    print("touches:", res.get("touches"))
    print("unsupported:", res.get("unsupported"))
    print("dots:", res.get("dots"))
    print("info:", repr(res.get("info")))
    t = res.get("touches") or []
    ok = (
        len(t) == 1
        and abs(t[0][0] - 0.70) < 0.01
        and abs(t[0][1] - 0.80) < 0.01
        and res.get("unsupported") is False
        and "D1:" in (res.get("info") or "")
    )
    print("RESULTADO:", "OK" if ok else "FALLO")
    root.destroy()


root.after(1200, step1)
root.mainloop()
