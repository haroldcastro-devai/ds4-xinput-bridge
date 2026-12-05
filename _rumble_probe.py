import glob
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
print("HINT SDL_JOYSTICK_HIDAPI_PS4_RUMBLE =", repr(os.environ.get("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE")))
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
from pygame._sdl2 import controller

print("pygame:", pygame.version.ver, "SDL:", pygame.get_sdl_version())
pygame.init()
controller.init()

base = os.path.dirname(pygame.__file__)
stubs = glob.glob(os.path.join(base, "**", "*controller*"), recursive=True)
print("archivos controller en pygame:", stubs)

for i in range(controller.get_count()):
    c = controller.Controller(i)
    print("dev", i, repr(c.name), "attached=", c.attached())
    if "xbox" in (c.name or "").lower():
        continue
    try:
        j = c.as_joystick()
        print("  path:", j.get_path())
        print("  guid:", j.get_guid())
    except Exception as e:
        print("  path/guid ERROR", type(e).__name__, e)
    for args in ((0.7, 0.7, 400), (1.0, 1.0, 1000)):
        try:
            print("  Controller.rumble", args, "->", c.rumble(*args))
        except Exception as e:
            print("  Controller.rumble", args, "ERROR", type(e).__name__, e)
        time.sleep(1.0)
    try:
        j = c.as_joystick()
        print("  Joystick.rumble(1,1,800) ->", j.rumble(1.0, 1.0, 800))
    except Exception as e:
        print("  Joystick.rumble ERROR", type(e).__name__, e)
    time.sleep(1.0)
    try:
        c.stop_rumble()
    except Exception as e:
        print("  stop_rumble ERROR", type(e).__name__, e)

pygame.quit()
