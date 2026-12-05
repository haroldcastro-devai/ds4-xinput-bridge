"""Ventana de diagnostico del touchpad: muestra reporte HID crudo y valores SDL."""
import os
import sys
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, r"C:\Users\pcere\AppData\Local\Temp\opencode\hidlib")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "1")

import hid
import pygame
from pygame._sdl2 import controller

PATH = b'\\\\?\\HID#{00001124-0000-1000-8000-00805f9b34fb}_VID&0002054c_PID&05c4#9&2665cbaf&8&0000#{4d1e55b2-f16f-11cf-88cb-001111000030}'


class Debug:
    def __init__(self, root):
        self.root = root
        root.title("Diagnóstico touchpad DS4")
        root.resizable(False, False)

        self.hid_dev = None
        self.hid_error = ""
        self.prev = None
        self.changed = set()
        self.report_ids = {}
        self.fingers = {}
        self.last_report = b""

        pygame.init()
        controller.init()
        self.ctrl = None
        self.instance = None

        self.build()
        self.open_hid()
        self.loop()

    def build(self):
        f = ttk.Frame(self.root, padding=10)
        f.grid()
        ttk.Label(
            f,
            text="Mueve el stick izquierdo y DESLIZA el dedo por el touchpad",
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        self.lbl_dev = ttk.Label(f, text="…")
        self.lbl_dev.grid(row=1, column=0, columnspan=2, sticky="w")

        self.lbl_touch = ttk.Label(f, text="Toques: —", font=("Consolas", 10))
        self.lbl_touch.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))

        self.lbl_ids = ttk.Label(f, text="IDs de reporte: —", font=("Consolas", 10))
        self.lbl_ids.grid(row=3, column=0, columnspan=2, sticky="w")

        self.lbl_changed = ttk.Label(f, text="Bytes que cambian: —", font=("Consolas", 10))
        self.lbl_changed.grid(row=4, column=0, columnspan=2, sticky="w")

        ttk.Label(f, text="Reporte HID crudo (64 bytes):").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(10, 2)
        )
        self.txt = tk.Text(f, width=72, height=6, font=("Consolas", 9), bg="#111", fg="#0f0")
        self.txt.grid(row=6, column=0, columnspan=2, sticky="ew")

        self.lbl_err = ttk.Label(f, text="", foreground="#d64545")
        self.lbl_err.grid(row=7, column=0, columnspan=2, sticky="w", pady=(6, 0))

    def open_hid(self):
        try:
            d = hid.device()
            d.open_path(PATH)
            d.set_nonblocking(1)
            self.hid_dev = d
            self.lbl_err.config(text="")
        except Exception as e:
            self.hid_dev = None
            self.hid_error = f"{type(e).__name__}: {e}"
            self.lbl_err.config(text="HID crudo no disponible: " + self.hid_error)

    def poll_hid(self):
        if self.hid_dev is None:
            return
        for _ in range(20):
            d = self.hid_dev.read(128, 0)
            if not d:
                break
            d = bytes(d)
            self.report_ids[d[0]] = self.report_ids.get(d[0], 0) + 1
            if self.prev is not None and d != self.prev:
                self.changed.update(
                    i for i in range(min(len(d), len(self.prev))) if d[i] != self.prev[i]
                )
            self.prev = d
            self.last_report = d

    def find_ctrl(self):
        if self.ctrl is not None:
            try:
                attached = self.ctrl.attached
                if callable(attached):
                    attached = attached()
                if attached:
                    return
            except Exception:
                pass
            self.ctrl = None
        for i in range(controller.get_count()):
            try:
                c = controller.Controller(i)
            except Exception:
                continue
            if "xbox" in (c.name or "").lower():
                continue
            self.ctrl = c
            try:
                self.instance = c.as_joystick().get_instance_id()
            except Exception:
                self.instance = None
            self.fingers.clear()
            return

    def handle(self, e):
        if e.type not in (
            pygame.CONTROLLERTOUCHPADDOWN,
            pygame.CONTROLLERTOUCHPADMOTION,
            pygame.CONTROLLERTOUCHPADUP,
        ):
            return
        if self.instance is not None and getattr(e, "instance_id", None) != self.instance:
            return
        fid = getattr(e, "finger_id", 0)
        if e.type == pygame.CONTROLLERTOUCHPADUP:
            self.fingers.pop(fid, None)
        else:
            self.fingers[fid] = (e.x, e.y, e.pressure)

    def loop(self):
        try:
            pygame.event.pump()
            self.find_ctrl()
            for e in pygame.event.get():
                self.handle(e)
            self.poll_hid()

            self.lbl_dev.config(
                text=(
                    f"Control: {self.ctrl.name if self.ctrl else 'NO DETECTADO'}"
                    f"   instance={self.instance}"
                )
            )
            if self.fingers:
                txt = "   ".join(
                    f"D{k+1}=({x:.2f},{y:.2f}) p={p:.2f}"
                    for k, (x, y, p) in sorted(self.fingers.items())
                )
            else:
                txt = "sin toques"
            self.lbl_touch.config(text="SDL touchpad: " + txt)
            self.lbl_ids.config(
                text="IDs de reporte: "
                + ", ".join(f"0x{k:02x}={v}" for k, v in sorted(self.report_ids.items()))
            )
            ch = sorted(self.changed)
            self.lbl_changed.config(
                text="Bytes que cambian (índices): " + (", ".join(map(str, ch)) or "—")
            )
            if self.last_report:
                self.txt.delete("1.0", "end")
                self.txt.insert("1.0", bytes(self.last_report[:64]).hex(" "))
        except Exception:
            pass
        self.root.after(40, self.loop)


if __name__ == "__main__":
    root = tk.Tk()
    Debug(root)
    root.mainloop()
