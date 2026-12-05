"""
Puente DS4 -> Xbox 360 virtual, con GUI de verificacion.
Requisitos:  pip install vgamepad pygame
"""
import os

# Que el control siga leyéndose aunque esta ventana no tenga el foco (GTA V al frente)
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import tkinter as tk
from tkinter import ttk

import pygame
from pygame._sdl2 import controller

VG_ERROR = None
try:
    import vgamepad as vg
except Exception as e:  # vgamepad no instalado o ViGEmBus ausente
    vg = None
    VG_ERROR = str(e)

GREEN, RED, GRAY = "#2e9e4f", "#d64545", "#888888"

# (etiqueta PS4, constante SDL, nombre del botón XUSB)
BUTTONS = [
    ("Cruz (A)", pygame.CONTROLLER_BUTTON_A, "XUSB_GAMEPAD_A"),
    ("Círculo (B)", pygame.CONTROLLER_BUTTON_B, "XUSB_GAMEPAD_B"),
    ("Cuadrado (X)", pygame.CONTROLLER_BUTTON_X, "XUSB_GAMEPAD_X"),
    ("Triángulo (Y)", pygame.CONTROLLER_BUTTON_Y, "XUSB_GAMEPAD_Y"),
    ("L1 (LB)", pygame.CONTROLLER_BUTTON_LEFTSHOULDER, "XUSB_GAMEPAD_LEFT_SHOULDER"),
    ("R1 (RB)", pygame.CONTROLLER_BUTTON_RIGHTSHOULDER, "XUSB_GAMEPAD_RIGHT_SHOULDER"),
    ("Share (Back)", pygame.CONTROLLER_BUTTON_BACK, "XUSB_GAMEPAD_BACK"),
    ("Options (Start)", pygame.CONTROLLER_BUTTON_START, "XUSB_GAMEPAD_START"),
    ("L3", pygame.CONTROLLER_BUTTON_LEFTSTICK, "XUSB_GAMEPAD_LEFT_THUMB"),
    ("R3", pygame.CONTROLLER_BUTTON_RIGHTSTICK, "XUSB_GAMEPAD_RIGHT_THUMB"),
    ("D-pad ↑", pygame.CONTROLLER_BUTTON_DPAD_UP, "XUSB_GAMEPAD_DPAD_UP"),
    ("D-pad ↓", pygame.CONTROLLER_BUTTON_DPAD_DOWN, "XUSB_GAMEPAD_DPAD_DOWN"),
    ("D-pad ←", pygame.CONTROLLER_BUTTON_DPAD_LEFT, "XUSB_GAMEPAD_DPAD_LEFT"),
    ("D-pad →", pygame.CONTROLLER_BUTTON_DPAD_RIGHT, "XUSB_GAMEPAD_DPAD_RIGHT"),
]


def clamp16(v):
    return max(-32768, min(32767, int(v)))


class App:
    def __init__(self, root):
        self.root = root
        root.title("Puente DS4 → Xbox 360")
        root.resizable(False, False)

        pygame.init()
        controller.init()

        self.ds4 = None
        self.ds4_name = ""
        self.state = None
        self.pad = None
        self.pad_error = VG_ERROR
        self.bridge_on = False
        self.ticks = 0

        self.build_ui()
        self.init_pad()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.loop()

    # ---------- Virtual pad ----------
    def init_pad(self):
        if vg is None:
            return
        try:
            self.pad = vg.VX360Gamepad()
            self.pad_error = None
            self.bridge_on = True
            self.toggle_btn.config(text="Detener puente")
        except Exception as e:
            self.pad = None
            self.pad_error = str(e)

    def toggle_bridge(self):
        if self.pad is None:
            return
        self.bridge_on = not self.bridge_on
        if not self.bridge_on:
            self.pad.reset()
            self.pad.update()
        self.toggle_btn.config(text="Detener puente" if self.bridge_on else "Iniciar puente")

    # ---------- DS4 ----------
    def find_ds4(self):
        if self.ds4 is not None:
            try:
                if self.ds4.attached():
                    return
            except Exception:
                pass
            self.ds4 = None
            self.state = None
        for i in range(controller.get_count()):
            if not controller.is_controller(i):
                continue
            name = controller.name_forindex(i) or ""
            if "xbox" in name.lower():  # ignorar nuestro propio control virtual
                continue
            try:
                self.ds4 = controller.Controller(i)
                self.ds4_name = name
                return
            except Exception:
                continue

    def read_state(self):
        d = self.ds4
        self.state = {
            "btn": {lbl: bool(d.get_button(c)) for lbl, c, _ in BUTTONS},
            "lx": d.get_axis(pygame.CONTROLLER_AXIS_LEFTX),
            "ly": d.get_axis(pygame.CONTROLLER_AXIS_LEFTY),
            "rx": d.get_axis(pygame.CONTROLLER_AXIS_RIGHTX),
            "ry": d.get_axis(pygame.CONTROLLER_AXIS_RIGHTY),
            "lt": d.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT),
            "rt": d.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT),
        }

    def forward(self):
        s, p = self.state, self.pad
        for lbl, _, xname in BUTTONS:
            xb = getattr(vg.XUSB_BUTTON, xname)
            if s["btn"][lbl]:
                p.press_button(button=xb)
            else:
                p.release_button(button=xb)
        # SDL: arriba = negativo. XInput: arriba = positivo.
        p.left_joystick(x_value=clamp16(s["lx"]), y_value=clamp16(-s["ly"]))
        p.right_joystick(x_value=clamp16(s["rx"]), y_value=clamp16(-s["ry"]))
        p.left_trigger(value=max(0, min(255, int(s["lt"]) >> 7)))
        p.right_trigger(value=max(0, min(255, int(s["rt"]) >> 7)))
        p.update()

    def test_rumble(self):
        if self.ds4:
            try:
                self.ds4.rumble(0.7, 0.7, 400)
            except Exception:
                pass

    # ---------- Loop ----------
    def loop(self):
        pygame.event.pump()
        self.find_ds4()
        if self.ds4:
            try:
                self.read_state()
                if self.bridge_on and self.pad:
                    self.forward()
            except Exception:
                self.ds4 = None
                self.state = None
        self.ticks += 1
        if self.ticks % 6 == 0:
            self.refresh_ui()
        self.root.after(2, self.loop)

    # ---------- UI ----------
    def build_ui(self):
        f = ttk.Frame(self.root, padding=12)
        f.grid()

        self.st = {}
        for i, key in enumerate(("drv", "ds4", "bridge")):
            dot = tk.Label(f, text="●", font=("Segoe UI", 16), fg=GRAY)
            txt = ttk.Label(f, text="…", font=("Segoe UI", 10))
            dot.grid(row=i, column=0, sticky="w")
            txt.grid(row=i, column=1, sticky="w", padx=6)
            self.st[key] = (dot, txt)

        self.verdict = tk.Label(f, text="", font=("Segoe UI", 11, "bold"))
        self.verdict.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 8))

        sf = ttk.Frame(f)
        sf.grid(row=4, column=0, columnspan=2)
        self.sticks = []
        for j, name in enumerate(("Stick izquierdo", "Stick derecho")):
            lf = ttk.LabelFrame(sf, text=name)
            lf.grid(row=0, column=j, padx=6)
            c = tk.Canvas(lf, width=110, height=110, bg="#1e1e1e", highlightthickness=0)
            c.pack(padx=6, pady=6)
            c.create_oval(5, 5, 105, 105, outline="#555")
            c.create_line(55, 5, 55, 105, fill="#333")
            c.create_line(5, 55, 105, 55, fill="#333")
            dot = c.create_oval(50, 50, 60, 60, fill="#4aa3ff", outline="")
            self.sticks.append((c, dot))

        tf = ttk.Frame(f)
        tf.grid(row=5, column=0, columnspan=2, pady=(8, 0))
        self.trig = []
        for j, name in enumerate(("L2", "R2")):
            ttk.Label(tf, text=name).grid(row=0, column=j * 2)
            pb = ttk.Progressbar(tf, length=110, maximum=32767)
            pb.grid(row=0, column=j * 2 + 1, padx=(4, 14))
            self.trig.append(pb)

        bf = ttk.LabelFrame(f, text="Botones (PS4 → equivalente Xbox)")
        bf.grid(row=6, column=0, columnspan=2, sticky="ew", pady=10)
        self.btn_lbl = {}
        for k, (lbl, _, _) in enumerate(BUTTONS):
            l = tk.Label(bf, text=lbl, width=15, relief="groove", bg="#2b2b2b", fg="#cccccc")
            l.grid(row=k // 4, column=k % 4, padx=2, pady=2)
            self.btn_lbl[lbl] = l

        af = ttk.Frame(f)
        af.grid(row=7, column=0, columnspan=2)
        self.toggle_btn = ttk.Button(af, text="Iniciar puente", command=self.toggle_bridge)
        self.toggle_btn.grid(row=0, column=0, padx=4)
        ttk.Button(af, text="Probar vibración", command=self.test_rumble).grid(row=0, column=1, padx=4)

        ttk.Label(
            f,
            text="Deja esta ventana abierta mientras juegas.",
            foreground="#666",
        ).grid(row=8, column=0, columnspan=2, pady=(8, 0))

    def set_status(self, key, ok, text):
        dot, lbl = self.st[key]
        dot.config(fg=GREEN if ok else RED)
        lbl.config(text=text)

    def refresh_ui(self):
        drv_ok = self.pad is not None
        self.set_status(
            "drv", drv_ok,
            "ViGEmBus: instalado y funcionando" if drv_ok
            else f"ViGEmBus: no disponible ({self.pad_error})",
        )
        ds4_ok = self.ds4 is not None
        self.set_status(
            "ds4", ds4_ok,
            f"Control detectado: {self.ds4_name}" if ds4_ok
            else "Control NO detectado (empareja: PS + Share, luz parpadeando)",
        )
        bridge_ok = drv_ok and self.bridge_on
        self.set_status(
            "bridge", bridge_ok,
            "Puente activo: Windows ve un Xbox 360" if bridge_ok else "Puente detenido",
        )

        if drv_ok and ds4_ok and self.bridge_on:
            self.verdict.config(text="✔ Todo listo: ya puedes abrir GTA V", fg=GREEN)
        else:
            self.verdict.config(text="✘ Falta algo (revisa los indicadores)", fg=RED)

        s = self.state
        for j, (c, dot) in enumerate(self.sticks):
            x, y = (s["lx"], s["ly"]) if j == 0 else (s["rx"], s["ry"]) if s else (0, 0)
            if not s:
                x = y = 0
            cx, cy = 55 + x / 32768 * 45, 55 + y / 32768 * 45
            c.coords(dot, cx - 5, cy - 5, cx + 5, cy + 5)
        self.trig[0]["value"] = max(0, s["lt"]) if s else 0
        self.trig[1]["value"] = max(0, s["rt"]) if s else 0
        for lbl, l in self.btn_lbl.items():
            on = bool(s and s["btn"][lbl])
            l.config(bg=GREEN if on else "#2b2b2b", fg="white" if on else "#cccccc")

    def on_close(self):
        try:
            if self.pad:
                self.pad.reset()
                self.pad.update()
        finally:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
