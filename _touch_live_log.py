"""Monitor en vivo del touchpad del DS4 REAL.

Espera hasta 60 s el primer toque y luego graba 20 s.
Escribe el resultado en _touch_live_log.txt
"""
import ctypes
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "1")

import pygame
from pygame._sdl2 import controller

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_touch_live_log.txt")
lines = []
try:
    os.remove(LOG)
except OSError:
    pass


def log(msg):
    stamp = time.strftime("%H:%M:%S")
    line = f"[{stamp}] {msg}"
    print(line)
    lines.append(line)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


pygame.init()
controller.init()
for _ in range(8):
    pygame.event.pump()
    time.sleep(0.1)

count = controller.get_count()
log(f"controllers={count}")
idx = None
for i in range(count):
    c = controller.Controller(i)
    log(f"  dev {i}: {c.name!r}")
    if "xbox" not in (c.name or "").lower():
        idx = i
if idx is None:
    log("NO HAY DS4")
    pygame.quit()
    sys.exit(1)

ctrl = controller.Controller(idx)
joy = ctrl.as_joystick()
log(f"usando indice {idx}, instance_id={joy.get_instance_id()}")

# --- Polling crudo por SDL (metodo viejo) ---
sdl = ctypes.CDLL(os.path.join(os.path.dirname(pygame.__file__), "SDL2.dll"))
sdl.SDL_GameControllerOpen.argtypes = [ctypes.c_int]
sdl.SDL_GameControllerOpen.restype = ctypes.c_void_p
sdl.SDL_GameControllerClose.argtypes = [ctypes.c_void_p]
sdl.SDL_GameControllerClose.restype = None
sdl.SDL_GameControllerUpdate.argtypes = []
sdl.SDL_GameControllerUpdate.restype = None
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
log(f"SDL handle={ptr}")
if ptr:
    npads = sdl.SDL_GameControllerGetNumTouchpads(ptr)
    nfing = sdl.SDL_GameControllerGetNumTouchpadFingers(ptr, 0) if npads else 0
    log(f"touchpads={npads} dedos={nfing}")


def poll():
    if not ptr:
        return None
    sdl.SDL_GameControllerUpdate()
    out = []
    for f in range(nfing):
        st = ctypes.c_uint8()
        x = ctypes.c_float()
        y = ctypes.c_float()
        p = ctypes.c_float()
        rc = sdl.SDL_GameControllerGetTouchpadFinger(
            ptr, 0, f, ctypes.byref(st), ctypes.byref(x),
            ctypes.byref(y), ctypes.byref(p),
        )
        if rc == 0 and st.value:
            out.append((round(x.value, 3), round(y.value, 3), round(p.value, 3)))
    return out


first_motion = None
start = time.time()
last_poll = None
while time.time() - start < 180:
    pygame.event.pump()
    events = pygame.event.get()
    for e in events:
        if e.type in (
            pygame.CONTROLLERTOUCHPADDOWN,
            pygame.CONTROLLERTOUCHPADMOTION,
            pygame.CONTROLLERTOUCHPADUP,
        ):
            log(f"EVENTO tipo={e.type} {e.dict}")
            if e.type == pygame.CONTROLLERTOUCHPADMOTION or (
                getattr(e, "x", 0) or getattr(e, "y", 0)
            ):
                if first_motion is None:
                    first_motion = time.time()
    pr = poll()
    if pr != last_poll:
        log(f"POLL {pr}")
        last_poll = pr
        if pr and any(x or y for x, y, _ in pr) and first_motion is None:
            first_motion = time.time()
    if first_motion is not None and time.time() - first_motion > 20:
        break
    time.sleep(0.04)

log("FIN")
if ptr:
    sdl.SDL_GameControllerClose(ptr)
pygame.quit()
print("guardado en", LOG)
