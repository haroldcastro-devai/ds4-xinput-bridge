"""Replica el escenario de la app: pygame abre el DS4 Y el lector SDL tambien."""
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "1")

import pygame
from pygame._sdl2 import controller
import vgamepad as vg

import ds4_bridge as m

ds4 = vg.VDS4Gamepad()
pygame.init()
controller.init()
for _ in range(6):
    pygame.event.pump()
    time.sleep(0.1)

# Encontrar el DS4 virtual (no xbox)
idx = None
for i in range(controller.get_count()):
    c = controller.Controller(i)
    print(" dev", i, repr(c.name))
    if "xbox" not in (c.name or "").lower():
        idx = i

# La app mantiene abierto el Controller de pygame...
pc = controller.Controller(idx)
print("pygame Controller:", repr(pc.name), "id=", pc.id)

# ...y ademas abre el lector SDL con el MISMO indice
t = m.TouchpadReader()
print("reader open:", t.open(idx), "pads:", t.n_touchpads, "dedos:", t.n_fingers)

print("\n--- MOVIENDO con doble handle ---")
for n in range(12):
    x = 100 + n * 140
    y = 100 + n * 60
    ds4.touchpad((x, y), None)
    ds4.update()
    pygame.event.pump()
    time.sleep(0.04)
    print(f"  set=({x},{y})  poll={t.read()[0]}")

ds4.touchpad(None, None)
ds4.update()
pygame.event.pump()
t.close()
pc.quit()
ds4.reset()
ds4.update()
pygame.quit()
