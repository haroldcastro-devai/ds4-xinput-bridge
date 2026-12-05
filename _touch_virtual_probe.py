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

print("Creando DS4 virtual...")
ds4 = vg.VDS4Gamepad()
ds4.touchpad((300, 200), (1200, 700))
ds4.update()

pygame.init()
controller.init()
for _ in range(8):
    pygame.event.pump()
    time.sleep(0.15)

print("controllers:", controller.get_count(), "joysticks:", pygame.joystick.get_count())
t = m.TouchpadReader()
for i in range(controller.get_count()):
    c = controller.Controller(i)
    print("dev", i, repr(c.name), "id=", c.id)
    ok = t.open(i)
    print("   touch disponible:", ok, "pads:", t.n_touchpads, "dedos:", t.n_fingers)
    print("   read:", t.read())
    t.close()

print("eventos touchpad:")
for e in pygame.event.get():
    if e.type in (
        pygame.CONTROLLERTOUCHPADDOWN,
        pygame.CONTROLLERTOUCHPADMOTION,
        pygame.CONTROLLERTOUCHPADUP,
    ):
        print("  ", e.type, e.dict)

ds4.reset()
ds4.update()
pygame.quit()
