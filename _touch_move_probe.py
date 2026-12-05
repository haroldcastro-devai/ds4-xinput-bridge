"""Diagnostico: ¿la posicion del touchpad se actualiza al mover el dedo?"""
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

print("controllers:", controller.get_count())
idx = None
for i in range(controller.get_count()):
    c = controller.Controller(i)
    print(" dev", i, repr(c.name))
    if "xbox" not in (c.name or "").lower():
        idx = i
print("indice DS4 virtual:", idx)

t = m.TouchpadReader()
print("open:", t.open(idx), "pads:", t.n_touchpads, "dedos:", t.n_fingers)

print("\n--- MOVIENDO EL DEDO (polling) ---")
for n in range(12):
    x = 100 + n * 140
    y = 100 + n * 60
    ds4.touchpad((x, y), None)
    ds4.update()
    for _ in range(3):
        pygame.event.pump()
        time.sleep(0.03)
    print(f"  set=({x},{y})  poll={t.read()[0]}")

print("\n--- MOVIENDO EL DEDO (eventos) ---")
for n in range(6):
    x = 1600 - n * 200
    y = 800 - n * 100
    ds4.touchpad((x, y), None)
    ds4.update()
    pygame.event.pump()
    time.sleep(0.05)
    for e in pygame.event.get():
        if e.type in (
            pygame.CONTROLLERTOUCHPADDOWN,
            pygame.CONTROLLERTOUCHPADMOTION,
            pygame.CONTROLLERTOUCHPADUP,
        ):
            print(f"  set=({x},{y}) evento tipo={e.type} {e.dict}")

ds4.touchpad(None, None)
ds4.update()
pygame.event.pump()
t.close()
ds4.reset()
ds4.update()
pygame.quit()
