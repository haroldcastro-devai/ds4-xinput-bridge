"""Intenta forzar el modo extendido (reporte 0x11) del DS4 por Bluetooth."""
import sys
import time

sys.path.insert(0, r"C:\Users\pcere\AppData\Local\Temp\opencode\hidlib")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import hid

PATH = b'\\\\?\\HID#{00001124-0000-1000-8000-00805f9b34fb}_VID&0002054c_PID&05c4#9&2665cbaf&8&0000#{4d1e55b2-f16f-11cf-88cb-001111000030}'


def sdl_crc32(crc, data):
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xEDB88320
            else:
                crc >>= 1
    return crc & 0xFFFFFFFF


dev = hid.device()
dev.open_path(PATH)
dev.set_nonblocking(1)

# Reporte de efectos Bluetooth 0x11 (igual que SDL)
data = bytearray(78)
data[0] = 0x11
data[1] = 0xC0 | 0x04
data[3] = 0x03
# efectos (offset 6): todo a cero (sin rumble, LEDs apagados)
crc = sdl_crc32(0, b"\xA2")
crc = sdl_crc32(crc, data[:74])
data[74:78] = crc.to_bytes(4, "little")
print("CRC:", hex(crc), "reporte:", bytes(data[:8]).hex(" "))
try:
    n = dev.write(bytes(data))
    print("write ->", n)
except Exception as e:
    print("write ERROR", type(e).__name__, e)

# Leer IDs de reportes durante 3 s
ids = {}
start = time.time()
while time.time() - start < 3:
    d = dev.read(128, 100)
    if d:
        rid = d[0]
        ids[rid] = ids.get(rid, 0) + 1
        if rid != 1:
            print("reporte id", hex(rid), "len", len(d), "hex:", bytes(d[:48]).hex(" "))
print("ids:", {hex(k): v for k, v in ids.items()})

# Segundo intento con intervalos de blink distintos
data2 = bytearray(data)
data2[3] = 0x07
crc = sdl_crc32(0, b"\xA2")
crc = sdl_crc32(crc, data2[:74])
data2[74:78] = crc.to_bytes(4, "little")
try:
    print("write2 ->", dev.write(bytes(data2)))
except Exception as e:
    print("write2 ERROR", e)

ids2 = {}
start = time.time()
while time.time() - start < 3:
    d = dev.read(128, 100)
    if d:
        ids2[d[0]] = ids2.get(d[0], 0) + 1
        if d[0] != 1:
            print("reporte2 id", hex(d[0]), "len", len(d), "hex:", bytes(d[:48]).hex(" "))
print("ids2:", {hex(k): v for k, v in ids2.items()})

dev.close()
