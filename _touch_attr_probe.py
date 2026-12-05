import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "1")

import pygame
from pygame._sdl2 import controller
import vgamepad as vg

ds4 = vg.VDS4Gamepad()
pygame.init()
controller.init()
for _ in range(10):
    pygame.event.pump()
    time.sleep(0.1)

print("controllers:", controller.get_count())

ds4.touchpad((300, 200), (1200, 700))
ds4.update()

captured = []
for _ in range(10):
    pygame.event.pump()
    time.sleep(0.05)
    for e in pygame.event.get():
        if e.type in (
            pygame.CONTROLLERTOUCHPADDOWN,
            pygame.CONTROLLERTOUCHPADMOTION,
            pygame.CONTROLLERTOUCHPADUP,
        ):
            captured.append(e)
        elif "TOUCH" in str(getattr(e, "type", "")):
            print("otro:", e.type, e.dict)

print("capturados:", len(captured))
for e in captured:
    print("tipo:", e.type, "dict:", e.dict)
    for attr in ("instance_id", "touch_id", "finger_id", "x", "y", "pressure"):
        try:
            print(f"   e.{attr} =", getattr(e, attr))
        except Exception as ex:
            print(f"   e.{attr} ERROR {type(ex).__name__}: {ex}")

ds4.touchpad(None, None)
ds4.update()
pygame.event.pump()
ds4.reset()
ds4.update()
pygame.quit()
