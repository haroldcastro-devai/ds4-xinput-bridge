import ctypes
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "1")

import pygame
from pygame._sdl2 import controller

pygame.init()
controller.init()

print("constantes:", [n for n in dir(pygame) if "TOUCH" in n.upper()])

idx = None
for i in range(controller.get_count()):
    c = controller.Controller(i)
    print("dev", i, repr(c.name))
    print("  attrs:", [a for a in dir(c) if not a.startswith("__")])
    try:
        print("  __dict__:", c.__dict__)
    except Exception as e:
        print("  __dict__ err:", e)
    if "xbox" not in (c.name or "").lower() and idx is None:
        idx = i

print("indice DS4:", idx)

sdl = ctypes.CDLL(r"C:\Users\pcere\AppData\Local\Programs\Python\Python314\Lib\site-packages\pygame\SDL2.dll")
sdl.SDL_GameControllerOpen.argtypes = [ctypes.c_int]
sdl.SDL_GameControllerOpen.restype = ctypes.c_void_p
sdl.SDL_GameControllerGetNumTouchpads.argtypes = [ctypes.c_void_p]
sdl.SDL_GameControllerGetNumTouchpads.restype = ctypes.c_int
sdl.SDL_GameControllerGetNumTouchpadFingers.argtypes = [ctypes.c_void_p, ctypes.c_int]
sdl.SDL_GameControllerGetNumTouchpadFingers.restype = ctypes.c_int
sdl.SDL_GameControllerGetTouchpadFinger.argtypes = [
    ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
    ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_float),
    ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
]
sdl.SDL_GameControllerGetTouchpadFinger.restype = ctypes.c_int

ptr = sdl.SDL_GameControllerOpen(idx)
print("puntero SDL:", ptr)
if ptr:
    n = sdl.SDL_GameControllerGetNumTouchpads(ptr)
    print("touchpads:", n)
    for t in range(n):
        nf = sdl.SDL_GameControllerGetNumTouchpadFingers(ptr, t)
        print("  pad", t, "dedos:", nf)
        for f in range(nf):
            st = ctypes.c_uint8()
            x = ctypes.c_float()
            y = ctypes.c_float()
            p = ctypes.c_float()
            r = sdl.SDL_GameControllerGetTouchpadFinger(
                ptr, t, f, ctypes.byref(st), ctypes.byref(x), ctypes.byref(y), ctypes.byref(p)
            )
            print("    dedo", f, "ret", r, "state", st.value,
                  "x", round(x.value, 3), "y", round(y.value, 3), "pressure", round(p.value, 3))

pygame.quit()
