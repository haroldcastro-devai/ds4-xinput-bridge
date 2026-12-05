"""Arnes de prueba: arranca la App, corre ~2.5s y captura excepciones de callbacks Tk."""
import sys
import traceback
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

mod = __import__(sys.argv[1])

root = tk.Tk()
errores = []


def report_callback_exception(exc, val, tb):
    errores.append("".join(traceback.format_exception(exc, val, tb)))


root.report_callback_exception = report_callback_exception
app = mod.App(root)
root.after(2500, root.destroy)
root.mainloop()

print("=== EXCEPCIONES DE CALLBACK:", len(errores), "===")
for e in errores:
    print(e)

print("=== DIAGNOSTICO ===")
print("ds4_name :", repr(app.ds4_name))
print("ds4 vivo :", app.ds4 is not None)
print("pad      :", app.pad is not None, "| error:", app.pad_error)
print("bridge_on:", app.bridge_on)
print("state    :", app.state)

# Limpieza del mando virtual para que no quede "conectado" tras el test.
try:
    app.reset_pad()
    app.drop_ds4()
    import pygame
    pygame.quit()
except Exception:
    pass
