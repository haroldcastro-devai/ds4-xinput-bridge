"""Captura el reporte HID crudo y muestra que bytes cambian al usar el control."""
import os
import sys
import time

sys.path.insert(0, r"C:\Users\pcere\AppData\Local\Temp\opencode\hidlib")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import hid

PATH = b'\\\\?\\HID#{00001124-0000-1000-8000-00805f9b34fb}_VID&0002054c_PID&05c4#9&2665cbaf&8&0000#{4d1e55b2-f16f-11cf-88cb-001111000030}'
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hid_raw_diff.txt")
try:
    os.remove(LOG)
except OSError:
    pass


def log(msg):
    print(msg)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")


dev = hid.device()
dev.open_path(PATH)
dev.set_nonblocking(1)
log("capturando 30 s. Mueve el stick izquierdo, desliza el dedo en el touchpad y pulsa el click.")

changed_ever = set()
prev = None
start = time.time()
last_log = 0
while time.time() - start < 30:
    d = dev.read(128, 50)
    if not d:
        continue
    d = bytes(d)
    if prev is None:
        prev = d
        log("base: " + d[:20].hex(" "))
        continue
    if d != prev:
        diffs = [(i, prev[i], d[i]) for i in range(min(len(prev), len(d))) if prev[i] != d[i]]
        changed_ever.update(i for i, _, _ in diffs)
        now = time.time()
        # Registrar cambios en la zona "no simple" (>=10) siempre, y el resto con límite
        interesting = [x for x in diffs if x[0] >= 10]
        if interesting and now - last_log > 0.15:
            log("cambio>=10: " + ", ".join(f"[{i}] {a:02x}->{b:02x}" for i, a, b in interesting))
            last_log = now
        prev = d

log("bytes que cambiaron alguna vez: " + ", ".join(str(i) for i in sorted(changed_ever)))
log("cambiaron en zona >=10: " + str(sorted(i for i in changed_ever if i >= 10)))
dev.close()
