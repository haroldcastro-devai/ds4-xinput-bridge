import sys
import time

sys.path.insert(0, r"C:\Users\pcere\AppData\Local\Temp\opencode\hidlib")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import hid

PATH = b'\\\\?\\HID#{00001124-0000-1000-8000-00805f9b34fb}_VID&0002054c_PID&05c4#9&2665cbaf&8&0000#{4d1e55b2-f16f-11cf-88cb-001111000030}'

dev = hid.device()
try:
    dev.open_path(PATH)
    print("abierto OK")
except Exception as e:
    print("ERROR abriendo:", type(e).__name__, e)
    sys.exit(1)

dev.set_nonblocking(0)
count = 0
lengths = {}
start = time.time()
first = None
while time.time() - start < 3 and count < 400:
    data = dev.read(128, 200)
    if data:
        count += 1
        lengths[len(data)] = lengths.get(len(data), 0) + 1
        if first is None:
            first = data
            print("primer reporte len=", len(data))
            print("hex:", bytes(first).hex(" "))
    # no sleep: read blocks up to 200ms
print("reportes en 3s:", count, "| longitudes:", lengths)
dev.close()
