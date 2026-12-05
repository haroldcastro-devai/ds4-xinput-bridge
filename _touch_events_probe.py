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
for _ in range(6):
    pygame.event.pump()
    time.sleep(0.1)

print("controllers:", controller.get_count())
c = controller.Controller(0)
j = c.as_joystick()
print("Controller.id (device index):", c.id)
print("joystick instance id:", j.get_instance_id())
print("get_instance_id existe:", hasattr(j, "get_instance_id"))

# Click del touchpad
print("\n-- click touchpad --")
for pressed in (True, False):
    if pressed:
        ds4.press_special_button(vg.DS4_SPECIAL_BUTTONS.DS4_SPECIAL_BUTTON_TOUCHPAD)
    else:
        ds4.release_special_button(vg.DS4_SPECIAL_BUTTONS.DS4_SPECIAL_BUTTON_TOUCHPAD)
    ds4.update()
    for _ in range(3):
        pygame.event.pump()
        time.sleep(0.03)
    print("  special pressed=", pressed, "| get_button(20)=", c.get_button(20))

# Movimiento + eventos
print("\n-- movimiento --")
for n in range(5):
    ds4.touchpad((200 + n * 300, 150 + n * 120), None)
    ds4.update()
    pygame.event.pump()
    time.sleep(0.05)
    print("  get_button(20)=", c.get_button(20))
    for e in pygame.event.get():
        if e.type in (
            pygame.CONTROLLERTOUCHPADDOWN,
            pygame.CONTROLLERTOUCHPADMOTION,
            pygame.CONTROLLERTOUCHPADUP,
        ):
            print("   evento:", e.type, e.dict)

ds4.touchpad(None, None)
ds4.update()
pygame.event.pump()
ds4.reset()
ds4.update()
pygame.quit()
