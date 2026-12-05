"""Prueba funcional: forward() debe reflejarse en el Xbox 360 virtual leido por XInput
(que es la API que usa GTA V). Valida los 14 botones, sticks y gatillos."""
import ctypes
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import vgamepad as vg

import ds4_bridge as m


class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [
        ("wButtons", ctypes.c_ushort),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class XINPUT_STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_ulong), ("Gamepad", XINPUT_GAMEPAD)]


xinput = ctypes.windll.xinput1_4


def read_pad():
    """Devuelve el primer slot XInput conectado (el mando virtual)."""
    for slot in range(4):
        st = XINPUT_STATE()
        if xinput.XInputGetState(slot, ctypes.byref(st)) == 0:  # ERROR_SUCCESS
            return slot, st.Gamepad
    return None, None


class Dummy:
    pass


def make_state(active=None):
    active = active or set()
    return {
        "btn": {lbl: (lbl in active) for lbl, _, _ in m.BUTTONS},
        "lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0,
    }


pad = vg.VX360Gamepad()
d = Dummy()
d.pad = pad

fallos = []

# --- 1) Todos los botones, uno por uno ---
for lbl, _, xname in m.BUTTONS:
    if not xname:
        continue
    d.state = make_state({lbl})
    m.App.forward(d)
    slot, gp = read_pad()
    bit = int(getattr(vg.XUSB_BUTTON, xname))
    if slot is None:
        fallos.append(f"{lbl}: no hay mando XInput")
    elif not (gp.wButtons & bit):
        fallos.append(f"{lbl}: bit {bit:#x} no activado (wButtons={gp.wButtons:#x})")

# --- 2) Ningun boton pulsado ---
d.state = make_state()
m.App.forward(d)
_, gp = read_pad()
if gp.wButtons != 0:
    fallos.append(f"reposo: wButtons={gp.wButtons:#x} (deberia ser 0)")

# --- 3) Sticks y gatillos ---
d.state = {
    "btn": {lbl: False for lbl, _, _ in m.BUTTONS},
    "lx": 32767, "ly": -32768, "rx": -32768, "ry": 32767,
    "lt": 32767, "rt": 0,
}
m.App.forward(d)
_, gp = read_pad()
checks = {
    "LX arriba-derecha": gp.sThumbLX > 30000,
    "LY arriba (XInput +)": gp.sThumbLY > 30000,
    "RX izquierda": gp.sThumbRX < -30000,
    "RY abajo (XInput -)": gp.sThumbRY < -30000,
    "L2 a tope": gp.bLeftTrigger == 255,
    "R2 suelto": gp.bRightTrigger == 0,
}
for nombre, ok in checks.items():
    if not ok:
        fallos.append(f"{nombre}: LX={gp.sThumbLX} LY={gp.sThumbLY} "
                      f"RX={gp.sThumbRX} RY={gp.sThumbRY} LT={gp.bLeftTrigger} RT={gp.bRightTrigger}")

pad.reset()
pad.update()

print(f"Boton probados: {len(m.BUTTONS)} | fallos: {len(fallos)}")
for f in fallos:
    print("  -", f)
print("RESULTADO:", "OK" if not fallos else "FALLO")
sys.exit(0 if not fallos else 1)
