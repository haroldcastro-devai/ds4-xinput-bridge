import ctypes
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import vgamepad as vg


class VIB(ctypes.Structure):
    _fields_ = [
        ("wLeftMotorSpeed", ctypes.c_ushort),
        ("wRightMotorSpeed", ctypes.c_ushort),
    ]


class XI_STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_ulong), ("pad", ctypes.c_byte * 12)]


xi = ctypes.windll.xinput1_4


def find_slot():
    for s in range(4):
        st = XI_STATE()
        if xi.XInputGetState(s, ctypes.byref(st)) == 0:
            return s
    return None


pad = vg.VX360Gamepad()
slot = find_slot()
print("slot XInput:", slot)
got = []


class Holder:
    def cb(self, client, target, large_motor, small_motor, led_number, user_data):
        got.append((large_motor, small_motor, led_number))


h = Holder()
try:
    pad.register_notification(h.cb)
    print("register_notification OK (metodo enlazado)")
except Exception as e:
    print("register_notification FALLO:", type(e).__name__, e)
    raise

for left, right in ((32000, 16000), (65535, 65535), (0, 0)):
    r = xi.XInputSetState(slot, ctypes.byref(VIB(left, right)))
    print("XInputSetState", left, right, "->", r)
    time.sleep(0.4)

print("notificaciones recibidas:", got)
pad.unregister_notification()
pad.reset()
pad.update()
