"""
Puente DS4 -> Xbox 360 virtual, con GUI de verificacion.
Requisitos:  pip install vgamepad pygame-ce
"""
import colorsys
import ctypes
import json
import math
import os

# Que el control siga leyéndose aunque esta ventana no tenga el foco (GTA V al frente)
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# El rumble del DS4 por Bluetooth necesita "extended input reports" en SDL.
# Sin esto, Controller.rumble() devuelve False y el mando no vibra.
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI_PS5_RUMBLE", "1")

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

BLUE, RED, GRAY = "#1f6feb", "#d64545", "#888888"
# Azul del indicador de pulsación, con alfa para dejar ver el dibujo de debajo.
PRESS_FILL = (31, 111, 235, 150)
PRESS_EDGE = (31, 111, 235, 210)

# SDL_SensorType del acelerómetro y el giroscopio del mando.
SDL_SENSOR_ACCEL = 1
SDL_SENSOR_GYRO = 2
BG = "#eef1f4"
CARD = "#ffffff"
INK = "#1c2430"
MUTED = "#6b7785"

THEMES = {
    "light": {
        "bg": "#eef1f4",
        "card": "#ffffff",
        "ink": "#1c2430",
        "muted": "#6b7785",
        "line": "#d5dce3",
        "line2": "#c5ced6",
        "okbg": "#e7f0ff",
        "badbg": "#fdecec",
        "arrow": "#f4f6f8",
        "track": "#eeeeee",
        "hint": "#555555",
    },
    "dark": {
        "bg": "#101418",
        "card": "#1b222c",
        "ink": "#e8eef6",
        "muted": "#93a0ae",
        "line": "#2c3846",
        "line2": "#3d4b5c",
        "okbg": "#15283a",
        "badbg": "#3a2224",
        "arrow": "#24303c",
        "track": "#2a3340",
        "hint": "#93a0ae",
    },
}
COLOR_ROLE = {}
for _palette in THEMES.values():
    for _role, _hex in _palette.items():
        COLOR_ROLE.setdefault(_hex.lower(), _role)
COLOR_ROLE["#fff"] = "card"
COLOR_ROLE["white"] = "card"
COLOR_ROLE["#555"] = "hint"

# Imagen del layout del DS4 (960x640) que se dibuja a 480x320.
PAD_IMG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "Image", "Dualshock_4_Layout.svg.png"
)
PAD_IMG_W, PAD_IMG_H = 480, 320

# Nombres con los que SDL puede presentar nuestro mando virtual (o un Xbox real).
# Se excluyen para no leer nuestra propia salida y crear un bucle.
VIRTUAL_HINTS = ("xbox", "xinput", "vigem", "virtual")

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
    # El botón PS no existe en el Xbox 360: solo se muestra, no se reenvía.
    ("PS", pygame.CONTROLLER_BUTTON_GUIDE, None),
]

# Centro y semiejes (x, y, rx, ry) de cada botón, medidos sobre la imagen
# de 480x320 para que el resalte coincida con el dibujo de fondo.
PAD_POS = {
    "Cruz (A)": (378, 132, 14, 14),
    "Círculo (B)": (410, 100, 14, 14),
    "Cuadrado (X)": (346, 100, 14, 14),
    "Triángulo (Y)": (378, 68, 14, 14),
    "L1 (LB)": (106, 30, 27, 6),
    "R1 (RB)": (374, 30, 27, 6),
    "Share (Back)": (151, 58, 7, 13),
    "Options (Start)": (330, 58, 7, 13),
    "L3": (170, 160, 25, 25),
    "R3": (311, 160, 25, 25),
    "D-pad ↑": (103, 79, 12, 14),
    "D-pad ↓": (103, 121, 12, 14),
    "D-pad ←": (82, 100, 14, 12),
    "D-pad →": (124, 100, 14, 12),
    "PS": (240, 163, 11, 11),
}
PAD_STICK_POS = ((170, 160), (311, 160))  # centro real de cada stick
PAD_TOUCH_RECT = (168, 36, 314, 116)      # touchpad de la imagen: 146 x 80
PAD_TRIG_X = (22, 458)                    # barras de L2 y R2
# Motor grande del DS4: vive dentro de la empuñadura izquierda.
PAD_MOTOR_POS = (72, 244)
LED_DEFAULT = (31, 111, 235)


def led_pref_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "led_color.json")


def load_led_color():
    """Último color del LED. Si no hay preferencia, el azul de fábrica."""
    try:
        with open(led_pref_path(), encoding="utf-8") as fh:
            data = json.load(fh)
        rgb = data["led"]
        if len(rgb) != 3:
            raise ValueError
        return tuple(max(0, min(255, int(c))) for c in rgb)
    except Exception:
        return LED_DEFAULT


def save_led_color(rgb):
    try:
        with open(led_pref_path(), "w", encoding="utf-8") as fh:
            json.dump({"led": [int(c) for c in rgb]}, fh)
    except Exception:
        pass

# Colores rápidos de la barra de luz del DS4.
LED_PRESETS = (
    ("Azul", (31, 111, 235)),
    ("Rojo", (214, 48, 48)),
    ("Verde", (36, 168, 84)),
    ("Amarillo", (232, 184, 32)),
    ("Violeta", (138, 72, 210)),
    ("Blanco", (255, 255, 255)),
    ("Apagado", (0, 0, 0)),
)


def clamp16(v):
    return max(-32768, min(32767, int(v)))


def place_top_right(win, margin=16):
    """Coloca la ventana en la esquina superior derecha de la pantalla."""
    win.update_idletasks()
    w = win.winfo_reqwidth()
    h = win.winfo_reqheight()
    x = max(0, win.winfo_screenwidth() - w - margin)
    win.geometry(f"{w}x{h}+{x}+{margin}")


class _SensorApi:
    """Lectura de acelerómetro y giroscopio vía SDL. pygame-ce no la expone."""

    def __init__(self):
        dll = os.path.join(os.path.dirname(pygame.__file__), "SDL2.dll")
        sdl = ctypes.WinDLL(dll)
        self.from_id = sdl.SDL_GameControllerFromInstanceID
        self.from_id.argtypes = [ctypes.c_int32]
        self.from_id.restype = ctypes.c_void_p
        self.has = sdl.SDL_GameControllerHasSensor
        self.has.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.has.restype = ctypes.c_int
        self.enable = sdl.SDL_GameControllerSetSensorEnabled
        self.enable.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        self.enable.restype = ctypes.c_int
        self.get = sdl.SDL_GameControllerGetSensorData
        self.get.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_float), ctypes.c_int,
        ]
        self.get.restype = ctypes.c_int
        self.joy_from_id = sdl.SDL_JoystickFromInstanceID
        self.joy_from_id.argtypes = [ctypes.c_int32]
        self.joy_from_id.restype = ctypes.c_void_p
        self.power = sdl.SDL_JoystickCurrentPowerLevel
        self.power.argtypes = [ctypes.c_void_p]
        self.power.restype = ctypes.c_int

    def read(self, gc, kind):
        buf = (ctypes.c_float * 3)()
        if not gc or self.get(gc, kind, buf, 3) != 0:
            return None
        return (float(buf[0]), float(buf[1]), float(buf[2]))


_SENSOR_API = None


def sensor_api():
    global _SENSOR_API
    if _SENSOR_API is None:
        try:
            _SENSOR_API = _SensorApi()
        except Exception:
            _SENSOR_API = False
    return _SENSOR_API or None


class App:
    def __init__(self, root):
        self.root = root
        root.title("Puente DS4 → Xbox 360")
        root.configure(bg=BG)
        # Se puede mover, pero el tamaño queda fijo.
        root.resizable(False, False)
        root.state("normal")
        self._set_window_icon()

        pygame.init()
        controller.init()

        self.ds4 = None
        self.ds4_name = ""
        self.state = None
        self.pad = None
        self.pad_error = VG_ERROR
        self.bridge_on = False
        self.ticks = 0
        self.scan_wait = 0
        self.pad_rumble = (0, 0)  # (motor grande, motor pequeño) 0-255 del juego
        self.last_rumble_ms = 0
        self.touch_fingers = {}  # finger_id -> (x, y, presion)
        self.touches = []
        self.touch_click = False
        self.ds4_instance = None
        # Algunos DS4 (clones o firmware antiguo) solo envían el reporte simple
        # 0x01 por Bluetooth: no incluye posición del touchpad ni sensores.
        # SDL entonces emite un toque falso justo al abrir el control. Lo
        # detectamos para no dibujar un dedo inexistente y avisar en la GUI.
        self.touch_motion_seen = False   # el dedo cambió de posición de verdad
        self.touch_early_seen = False    # hubo un toque casi al abrir (sospechoso)
        self.ds4_since_ms = None
        self.touch_unsupported = False
        self.accel = None
        self.gyro = None
        self.gyro_x_deg = 0.0
        self.gyro_y_deg = 0.0
        self.gyro_x_rate = 0.0
        self.gyro_y_rate = 0.0
        self._gyro_tick = None
        self.sensors_ready = False
        self.sensors_msg = "Conecta el control para leer los seis ejes"
        self._drag = None
        self.led_color = load_led_color()
        self._led_saved = self.led_color
        r, g, b = (c / 255 for c in self.led_color)
        self.led_h, self.led_s, self.led_v = colorsys.rgb_to_hsv(r, g, b)
        self._led_after = None
        self._mixer = None
        self.theme_name = "dark"
        self._closing = False

        self.build_ui()
        self.init_pad()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        place_top_right(root)
        self.loop()

    # ---------- Virtual pad ----------
    def init_pad(self):
        if vg is None:
            return
        try:
            self.pad = vg.VX360Gamepad()
            try:
                # El juego envía la vibración al mando virtual: la reenviamos al DS4.
                self.pad.register_notification(self.on_pad_rumble)
            except Exception:
                pass  # versión de vgamepad sin notificaciones
            self.pad_error = None
            self.bridge_on = True
            self._paint_bridge_btn()
        except Exception as e:
            self.pad = None
            self.pad_error = str(e)

    def reset_pad(self):
        if self.pad is not None:
            try:
                self.pad.reset()
                self.pad.update()
            except Exception:
                pass

    def toggle_bridge(self):
        if self.pad is None:
            return
        self.bridge_on = not self.bridge_on
        self.reset_pad()
        self._paint_bridge_btn()

    # ---------- DS4 ----------
    @staticmethod
    def is_virtual(name):
        low = (name or "").lower()
        return any(hint in low for hint in VIRTUAL_HINTS)

    def drop_ds4(self):
        c = self.ds4
        self.ds4 = None
        self.ds4_name = ""
        self.state = None
        self.ds4_instance = None
        self.touch_motion_seen = False
        self.touch_early_seen = False
        self.ds4_since_ms = None
        self.touch_unsupported = False
        self.touch_fingers.clear()
        self.touches = []
        self.touch_click = False
        self.accel = None
        self.gyro = None
        self.gyro_x_deg = 0.0
        self.gyro_y_deg = 0.0
        self.gyro_x_rate = 0.0
        self.gyro_y_rate = 0.0
        self._gyro_tick = None
        self.sensors_ready = False
        self.sensors_msg = "Conecta el control para leer los seis ejes"
        if c is not None:
            try:
                c.quit()
            except Exception:
                pass
        self.reset_pad()

    def find_ds4(self):
        if self.ds4 is not None:
            try:
                attached = self.ds4.attached
                if callable(attached):  # pygame-ce: método; pygame antiguo: propiedad
                    attached = attached()
                if attached:
                    return
            except Exception:
                pass
            self.drop_ds4()

        # Re-escanear solo cada ~160 ms cuando no hay control (evita crear
        # objetos Controller sin parar mientras el DS4 está desconectado).
        if self.scan_wait > 0:
            self.scan_wait -= 1
            return
        self.scan_wait = 20

        try:
            count = controller.get_count()
        except Exception:
            return
        for i in range(count):
            c = None
            try:
                if not controller.is_controller(i):
                    continue
                c = controller.Controller(i)
                name = c.name or ""
                if self.is_virtual(name):
                    c = None  # se libera al salir del ámbito
                    continue
                self.ds4 = c
                self.ds4_name = name
                try:
                    self.ds4_instance = c.as_joystick().get_instance_id()
                except Exception:
                    self.ds4_instance = None
                self.touch_motion_seen = False
                self.touch_early_seen = False
                self.ds4_since_ms = pygame.time.get_ticks()
                self.touch_unsupported = False
                self.touch_fingers.clear()
                self.enable_sensors()
                self.apply_led(quiet=True)
                return
            except Exception:
                c = None
                continue

    def _handle_event(self, e):
        t = e.type
        if t not in (
            pygame.CONTROLLERTOUCHPADDOWN,
            pygame.CONTROLLERTOUCHPADMOTION,
            pygame.CONTROLLERTOUCHPADUP,
        ):
            return
        if self.ds4 is None:
            return
        if self.ds4_instance is not None:
            inst = getattr(e, "instance_id", None)
            if inst is not None and inst != self.ds4_instance:
                return
        fid = getattr(e, "finger_id", 0)
        if t == pygame.CONTROLLERTOUCHPADUP:
            self.touch_fingers.pop(fid, None)
            return
        x = float(getattr(e, "x", 0.0))
        y = float(getattr(e, "y", 0.0))
        # Un toque que aparece a los pocos ms de abrir el control no es humano:
        # es el artefacto del reporte simple 0x01 (el control no manda touchpad).
        if (
            self.ds4_since_ms is not None
            and pygame.time.get_ticks() - self.ds4_since_ms < 800
        ):
            self.touch_early_seen = True
        # Movimiento real = la posición cambia respecto al evento anterior.
        prev = self.touch_fingers.get(fid)
        if prev is not None and (
            abs(prev[0] - x) > 1e-3 or abs(prev[1] - y) > 1e-3
        ):
            self.touch_motion_seen = True
        self.touch_fingers[fid] = (
            x,
            y,
            float(getattr(e, "pressure", 0.0)),
        )

    def read_state(self):
        d = self.ds4
        # Si tras ~2 s el control no envió ni un movimiento real, asumimos que
        # no transmite la posición del touchpad (reporte simple 0x01).
        if self.touch_motion_seen:
            self.touch_unsupported = False
        elif (
            self.touch_early_seen
            and self.ds4_since_ms is not None
            and pygame.time.get_ticks() - self.ds4_since_ms > 1500
        ):
            if not self.touch_unsupported:
                self.touch_fingers.clear()  # descarta el toque falso
            self.touch_unsupported = True
        self.touches = [] if self.touch_unsupported else [
            self.touch_fingers[k] for k in sorted(self.touch_fingers)
        ]
        try:
            self.touch_click = bool(d.get_button(20))  # SDL_CONTROLLER_BUTTON_TOUCHPAD
        except Exception:
            self.touch_click = False
        self.read_sensors()
        self.state = {
            "btn": {lbl: bool(d.get_button(c)) for lbl, c, _ in BUTTONS},
            "lx": d.get_axis(pygame.CONTROLLER_AXIS_LEFTX),
            "ly": d.get_axis(pygame.CONTROLLER_AXIS_LEFTY),
            "rx": d.get_axis(pygame.CONTROLLER_AXIS_RIGHTX),
            "ry": d.get_axis(pygame.CONTROLLER_AXIS_RIGHTY),
            "lt": d.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT),
            "rt": d.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT),
            "touches": self.touches,
            "touch_click": self.touch_click,
            "touch_unsupported": self.touch_unsupported,
        }

    def forward(self):
        s, p = self.state, self.pad
        for lbl, _, xname in BUTTONS:
            if not xname:
                continue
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
        self._flash_motor()
        if self.ds4 is None:
            self.set_rumble_msg("Conecta el DS4 para probar la vibración", RED)
            return
        ok = False
        try:
            ok = bool(self.ds4.rumble(0.8, 0.8, 600))
        except Exception:
            ok = False
        if not ok:  # algunos backends solo responden por la API de joystick
            try:
                ok = bool(self.ds4.as_joystick().rumble(0.8, 0.8, 600))
            except Exception:
                ok = False
        if ok:
            self.set_rumble_msg("Vibración enviada al DS4 ✔", BLUE)
        else:
            self.set_rumble_msg(
                "El DS4 no aceptó la vibración (prueba por USB o reconecta)", RED
            )

    def on_pad_rumble(self, client, target, large_motor, small_motor, led_number, user_data):
        # Se ejecuta en un hilo de ViGEm: solo guardamos los valores.
        self.pad_rumble = (large_motor, small_motor)

    def apply_game_rumble(self):
        if self.ds4 is None:
            return
        large, small = self.pad_rumble
        if not large and not small:
            return
        now = pygame.time.get_ticks()
        if now - self.last_rumble_ms < 150:
            return
        self.last_rumble_ms = now
        try:
            self.ds4.rumble(
                min(1.0, large / 255.0),
                min(1.0, small / 255.0),
                200,
            )
        except Exception:
            pass

    def enable_sensors(self):
        self.accel = None
        self.gyro = None
        self.gyro_x_deg = 0.0
        self.gyro_y_deg = 0.0
        self.gyro_x_rate = 0.0
        self.gyro_y_rate = 0.0
        self._gyro_tick = None
        self.sensors_ready = False
        api = sensor_api()
        if api is None or self.ds4_instance is None:
            self.sensors_msg = "Sensores no disponibles en este sistema"
            return
        gc = api.from_id(int(self.ds4_instance))
        if not gc:
            self.sensors_msg = "SDL no expone los sensores de este control"
            return
        has_accel = bool(api.has(gc, SDL_SENSOR_ACCEL))
        has_gyro = bool(api.has(gc, SDL_SENSOR_GYRO))
        if not has_accel and not has_gyro:
            self.sensors_msg = (
                "Este control no envía los seis ejes. Prueba a conectarlo con cable USB."
            )
            return
        if has_accel:
            api.enable(gc, SDL_SENSOR_ACCEL, 1)
        if has_gyro:
            api.enable(gc, SDL_SENSOR_GYRO, 1)
        self.sensors_ready = True
        self.sensors_msg = ""

    def read_sensors(self):
        if not self.sensors_ready or self.ds4_instance is None:
            return
        api = sensor_api()
        if api is None:
            return
        try:
            gc = api.from_id(int(self.ds4_instance))
            acc = api.read(gc, SDL_SENSOR_ACCEL)
            gyro = api.read(gc, SDL_SENSOR_GYRO)
        except Exception:
            return
        if acc is not None:
            self.accel = acc
        if gyro is not None:
            self.gyro = gyro
            self._integrate_gyro()

    # ---------- Loop ----------
    def loop(self):
        if self._closing:
            return
        try:
            pygame.event.pump()
            self.find_ds4()
            for e in pygame.event.get():
                self._handle_event(e)
            if self.ds4 is not None:
                try:
                    self.read_state()
                    if self.bridge_on and self.pad is not None:
                        self.forward()
                        self.apply_game_rumble()
                except Exception:
                    # El control se desconectó a mitad de lectura.
                    self.drop_ds4()
        except Exception:
            # Nunca dejar morir el bucle por un error puntual.
            pass

        self.ticks += 1
        if self.ticks % 5 == 0:  # ~40 ms a 125 Hz
            try:
                self.refresh_ui()
            except Exception:
                pass
        if not self._closing:
            self.root.after(8, self.loop)

    # ---------- UI ----------
    def build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        f = tk.Frame(self.root, bg=BG, padx=14, pady=12)
        f.grid(sticky="nsew")
        f.columnconfigure(0, weight=1)

        head = tk.Frame(f, bg=BG, cursor="fleur")
        head.grid(row=0, column=0, sticky="ew")
        for col in range(4):
            head.columnconfigure(col, weight=1)
        for w in (head,):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
        self.st = {}
        cards = (
            ("drv", "VIGEMBUS"),
            ("ds4", "CONTROL"),
            ("bridge", "PUENTE"),
        )
        for col, (key, title) in enumerate(cards):
            card = tk.Frame(
                head, bg=CARD, highlightthickness=1, highlightbackground="#d5dce3",
                cursor="fleur",
            )
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0))
            accent = tk.Frame(card, bg=GRAY, width=5)
            accent.pack(side="left", fill="y")
            if key == "ds4":
                badge = tk.Frame(card, bg=CARD)
                badge.pack(side="right", padx=(0, 8), pady=6)
                tk.Label(
                    badge, text="BATERÍA", bg=CARD, fg=MUTED,
                    font=("Segoe UI", 7, "bold"),
                ).pack(anchor="e")
                self.battery_lbl = tk.Label(
                    badge, text="—", bg=CARD, fg=INK,
                    font=("Segoe UI", 10, "bold"),
                )
                self.battery_lbl.pack(anchor="e")
            if key == "bridge":
                self.bridge_btn = tk.Canvas(
                    card, width=36, height=36, bg=CARD,
                    highlightthickness=0, cursor="hand2",
                )
                self.bridge_btn.pack(side="right", padx=(0, 8), pady=6)
                self.bridge_btn.bind("<Button-1>", lambda _e: self.toggle_bridge())
            body = tk.Frame(card, bg=CARD, cursor="fleur")
            body.pack(side="left", fill="both", expand=True, padx=10, pady=8)
            cap = tk.Label(
                body, text=title, bg=CARD, fg=MUTED,
                font=("Segoe UI", 8, "bold"), anchor="w", cursor="fleur",
            )
            cap.pack(anchor="w")
            value = tk.Label(
                body, text="Comprobando…", bg=CARD, fg=INK,
                font=("Segoe UI", 10, "bold"), anchor="w", justify="left",
                wraplength=92 if key == "bridge" else 108, cursor="fleur",
            )
            value.pack(anchor="w", pady=(2, 0))
            for w in (card, body, cap, value, accent):
                w.bind("<ButtonPress-1>", self._drag_start)
                w.bind("<B1-Motion>", self._drag_move)
            self.st[key] = (accent, value)

        self._build_led_select(head)
        self._build_theme_switch(head)

        self.verdict = tk.Label(
            f, text="", font=("Segoe UI", 10, "bold"),
            bg="#e7f0ff", fg=BLUE, padx=12, pady=7, anchor="w",
        )
        self.verdict.grid(row=1, column=0, sticky="ew", pady=(10, 8))

        pf = ttk.LabelFrame(
            f, text="Control PS4 (cada botón se ilumina en su posición)"
        )
        pf.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        self.pad_canvas = tk.Canvas(
            pf, width=PAD_IMG_W, height=PAD_IMG_H,
            bg="white", highlightthickness=0,
        )
        self.pad_canvas.pack(padx=8, pady=(8, 2))
        # El touchpad se dibuja sobre esta misma imagen, no en un panel aparte.
        self.touch_canvas = self.pad_canvas
        self.pad_img = self._load_pad_image()
        self.pad_img_item = None
        if self.pad_img is not None:
            self.pad_img_item = self.pad_canvas.create_image(0, 0, image=self.pad_img, anchor="nw")
        self._build_pad_overlay()
        self.pad_legend = ttk.Label(
            pf,
            text=(
                "Cruz=A   Círculo=B   Cuadrado=X   Triángulo=Y   |   "
                "L1=LB   R1=RB   L3/R3=clics   Share=Back   Options=Start   |   "
                "PS solo se muestra"
            ),
            font=("Segoe UI", 8),
            style="Hint.TLabel",
        )
        self.pad_legend.pack(pady=(0, 2))
        self.touch_info = ttk.Label(
            pf, text="Sin toques", font=("Segoe UI", 9),
            wraplength=PAD_IMG_W, justify="center",
        )
        self.touch_info.pack(pady=(0, 6))

        self._build_axis_box(f)

        self.rumble_msg = ttk.Label(f, text="", font=("Segoe UI", 9))
        self.rumble_msg.grid(row=4, column=0, pady=(6, 0))

        tk.Label(
            f,
            text="Arrastra la barra de arriba para mover la ventana. Déjala abierta mientras juegas.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9),
        ).grid(row=5, column=0, pady=(8, 0))
        self.apply_theme()

    def color(self, role):
        return THEMES[self.theme_name][role]

    def _build_theme_switch(self, head):
        self.theme_holder = tk.Frame(head, bg=BG)
        self.theme_holder.grid(row=0, column=4, sticky="ns", padx=(8, 0))
        self.theme_canvas = tk.Canvas(
            self.theme_holder, width=68, height=34, bg=BG,
            highlightthickness=0, cursor="hand2",
        )
        self.theme_canvas.pack(expand=True)
        self.theme_canvas.bind("<Button-1>", self._on_theme_click)
        self.theme_holder.bind("<ButtonPress-1>", self._drag_start)
        self.theme_holder.bind("<B1-Motion>", self._drag_move)

    def _on_theme_click(self, event):
        self.set_theme("light" if event.x < 34 else "dark")

    def set_theme(self, name):
        if name == self.theme_name:
            return
        self.theme_name = name
        self.apply_theme()
        self.refresh_ui()

    def _paint_theme_switch(self):
        c = getattr(self, "theme_canvas", None)
        if c is None:
            return
        p = THEMES[self.theme_name]
        c.configure(bg=p["bg"])
        if getattr(self, "theme_holder", None) is not None:
            self.theme_holder.configure(bg=p["bg"])
        c.delete("all")
        dark = self.theme_name == "dark"
        self._round_rect(c, 1, 1, 67, 33, 16, fill=p["card"], outline=p["line"])
        if dark:
            self._round_rect(c, 34, 2, 66, 32, 15, fill=BLUE, outline=BLUE)
            self._draw_sun(c, 18, 17, p["muted"])
            self._draw_moon(c, 50, 17, "#ffffff", BLUE)
        else:
            self._round_rect(c, 2, 2, 34, 32, 15, fill=BLUE, outline=BLUE)
            self._draw_sun(c, 18, 17, "#ffffff")
            self._draw_moon(c, 50, 17, p["muted"], p["card"])

    @staticmethod
    def _round_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
        r = radius
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return canvas.create_polygon(points, smooth=True, **kwargs)

    @staticmethod
    def _draw_sun(canvas, x, y, color):
        canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=color, outline=color)
        for i in range(8):
            ang = math.radians(i * 45)
            canvas.create_line(
                x + math.cos(ang) * 6, y + math.sin(ang) * 6,
                x + math.cos(ang) * 9, y + math.sin(ang) * 9,
                fill=color, width=2, capstyle="round",
            )

    @staticmethod
    def _draw_moon(canvas, x, y, color, cut):
        canvas.create_oval(x - 6, y - 6, x + 6, y + 6, fill=color, outline=color)
        canvas.create_oval(x - 1, y - 8, x + 9, y + 4, fill=cut, outline=cut)

    def apply_theme(self):
        p = THEMES[self.theme_name]
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=p["bg"], foreground=p["ink"])
        style.configure("TFrame", background=p["bg"])
        style.configure("TLabel", background=p["bg"], foreground=p["ink"])
        style.configure("Hint.TLabel", background=p["bg"], foreground=p["hint"])
        style.configure(
            "TLabelframe", background=p["bg"], foreground=p["ink"],
            bordercolor=p["line"],
        )
        style.configure("TLabelframe.Label", background=p["bg"], foreground=p["muted"])
        style.configure("TButton", background=p["card"], foreground=p["ink"])
        style.map("TButton", background=[("active", p["line"])])
        self._recolor(self.root)
        if getattr(self, "pad_canvas", None) is not None:
            self.pad_canvas.config(bg=p["card"])
        self.pad_img = self._load_pad_image()
        if getattr(self, "pad_img_item", None) is not None and self.pad_img is not None:
            self.pad_canvas.itemconfig(self.pad_img_item, image=self.pad_img)
        for item in getattr(self, "pad_trig_track", []):
            self.pad_canvas.itemconfig(item, fill=p["track"], outline=p["muted"])
        for item in getattr(self, "pad_trig_label", []):
            self.pad_canvas.itemconfig(item, fill=p["muted"])
        popup = getattr(self, "_led_popup", None)
        if popup is not None:
            try:
                if popup.winfo_exists():
                    self._recolor(popup)
            except tk.TclError:
                pass
        if getattr(self, "_mixer", None) is not None and self._mixer.winfo_exists():
            self._recolor(self._mixer)
            for scale in getattr(self, "mix_scales", []):
                scale.configure(bg=p["card"], troughcolor=p["track"], fg=p["ink"])
            self._style_fields(getattr(self, "mix_fields", []))
        self._paint_theme_switch()
        self._paint_bridge_btn()

    def _recolor(self, widget):
        p = THEMES[self.theme_name]
        for key in ("bg", "fg", "highlightbackground"):
            try:
                value = str(widget.cget(key)).lower()
            except tk.TclError:
                continue
            role = COLOR_ROLE.get(value)
            if role in p:
                try:
                    widget.configure(**{key: p[role]})
                except tk.TclError:
                    pass
        for child in widget.winfo_children():
            self._recolor(child)

    def _style_fields(self, widgets):
        p = THEMES[self.theme_name]
        for widget in widgets:
            try:
                widget.configure(
                    bg=p["card"], fg=p["ink"], insertbackground=p["ink"],
                    highlightbackground=p["line"], buttonbackground=p["arrow"],
                )
            except tk.TclError:
                try:
                    widget.configure(bg=p["card"], fg=p["ink"], insertbackground=p["ink"])
                except tk.TclError:
                    pass

    def _load_pad_image(self):
        """Carga la imagen del DS4 escalada a 480x320 (con Pillow si está)."""
        try:
            from PIL import Image, ImageTk

            im = Image.open(PAD_IMG_PATH).convert("RGBA")
            fondo = Image.new("RGB", im.size, self._hex_rgb(self.color("card")))
            fondo.paste(im, mask=im.split()[3])
            im = fondo.resize((PAD_IMG_W, PAD_IMG_H), Image.LANCZOS)
            return ImageTk.PhotoImage(im)
        except Exception:
            # Sin Pillow: Tk carga el PNG y lo reduce a la mitad.
            try:
                ph = tk.PhotoImage(file=PAD_IMG_PATH)
                return ph.subsample(2, 2)
            except Exception:
                return None

    @staticmethod
    def _hex_rgb(value):
        value = value.lstrip("#")
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))

    def _build_pad_overlay(self):
        c = self.pad_canvas
        x0, y0, x1, y1 = PAD_TOUCH_RECT
        self._press_key = None
        self._press_photo = None
        self._press_item = None
        try:
            from PIL import Image, ImageTk

            blank = Image.new("RGBA", (PAD_IMG_W, PAD_IMG_H), (0, 0, 0, 0))
            self._press_photo = ImageTk.PhotoImage(blank)
            self._press_alpha = True
        except Exception:
            self._press_alpha = False

        # Marco del touchpad. Con alfa lo pinta la capa transparente.
        if self._press_alpha:
            self.touch_rect = None
        else:
            self.touch_rect = c.create_rectangle(
                x0, y0, x1, y1,
                fill="", outline="", width=2,
            )

        # Posición de los sticks.
        self.pad_stick_dots = []
        for color in ("#1f6feb", "#e8891a"):
            dot = c.create_oval(0, 0, 0, 0, fill=color, outline="white", width=1)
            self.pad_stick_dots.append(dot)

        # Resalte al pulsar. Sin Pillow se usa un tramado; con Pillow, alfa real.
        self.pad_rings = {}
        if not self._press_alpha:
            for lbl, _, _ in BUTTONS:
                x, y, rx, ry = PAD_POS[lbl]
                ring = c.create_oval(
                    x - rx, y - ry, x + rx, y + ry,
                    fill=BLUE, stipple="gray25", outline=BLUE, width=2,
                    state="hidden",
                )
                self.pad_rings[lbl] = ring

        # Barras de L2/R2 en las esquinas superiores.
        self.pad_trig_fill = []
        self.pad_trig_text = []
        self.pad_trig_track = []
        self.pad_trig_label = []
        for x, name in zip(PAD_TRIG_X, ("L2", "R2")):
            track = c.create_rectangle(x - 6, 38, x + 6, 112, outline="#888", fill="#eeeeee")
            fill = c.create_rectangle(x - 6, 112, x + 6, 112, outline="", fill="#1f6feb")
            label = c.create_text(x, 26, text=name, font=("Segoe UI", 7, "bold"), fill="#6b7785")
            txt = c.create_text(x, 122, text="0", font=("Segoe UI", 7), fill="#6b7785")
            self.pad_trig_track.append(track)
            self.pad_trig_label.append(label)
            self.pad_trig_label.append(txt)
            self.pad_trig_fill.append(fill)
            self.pad_trig_text.append(txt)

        if self._press_alpha:
            self._press_item = c.create_image(
                0, 0, image=self._press_photo, anchor="nw"
            )

        # Dedos encima del touchpad de la imagen (mismo rectángulo).
        self.finger_dots = []
        for color in ("#1f6feb", "#e8891a"):
            dot = c.create_oval(
                0, 0, 0, 0, fill=color, outline="white", width=1, state="hidden"
            )
            self.finger_dots.append(dot)

        self._place_motor_button(c)

    def _motor_photo(self, lit=False):
        """Motor de vibración: carcasa, eje y contrapeso excéntrico."""
        from PIL import Image, ImageDraw, ImageTk

        scale = 3
        width, height = 54 * scale, 32 * scale
        im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(im)
        draw.rounded_rectangle(
            (3 * scale, 6 * scale, 37 * scale, 28 * scale),
            radius=7 * scale, fill=(0, 0, 0, 70),
        )
        draw.rounded_rectangle(
            (1 * scale, 3 * scale, 35 * scale, 25 * scale),
            radius=7 * scale, fill=(46, 52, 62, 255),
        )
        draw.rounded_rectangle(
            (2 * scale, 4 * scale, 34 * scale, 24 * scale),
            radius=6 * scale, outline=(226, 232, 240, 255), width=scale,
        )
        for i in range(4):
            x = (8 + i * 5) * scale
            draw.line((x, 8 * scale, x, 20 * scale), fill=(96, 106, 120, 255), width=scale)
        draw.rectangle((33 * scale, 12 * scale, 41 * scale, 16 * scale), fill=(176, 184, 194, 255))
        weight = (120, 186, 255, 255) if lit else (31, 111, 235, 255)
        draw.ellipse((36 * scale, 4 * scale, 52 * scale, 22 * scale), fill=weight)
        draw.ellipse((41 * scale, 9 * scale, 47 * scale, 17 * scale), fill=(18, 36, 72, 200))
        im = im.resize((54, 32), Image.LANCZOS)
        return ImageTk.PhotoImage(im)

    def _place_motor_button(self, canvas):
        self.motor_img = self._motor_photo(False)
        self.motor_img_on = self._motor_photo(True)
        self._motor_job = None
        x, y = PAD_MOTOR_POS
        self.motor_item = canvas.create_image(x, y, image=self.motor_img)
        canvas.tag_bind(self.motor_item, "<Button-1>", lambda _e: self.test_rumble())
        canvas.tag_bind(self.motor_item, "<Enter>", lambda _e: canvas.configure(cursor="hand2"))
        canvas.tag_bind(self.motor_item, "<Leave>", lambda _e: canvas.configure(cursor=""))

    def _flash_motor(self):
        item = getattr(self, "motor_item", None)
        if item is None:
            return
        self.pad_canvas.itemconfig(item, image=self.motor_img_on)
        if self._motor_job is not None:
            self.root.after_cancel(self._motor_job)
        self._motor_job = self.root.after(
            600, lambda: self.pad_canvas.itemconfig(item, image=self.motor_img)
        )

    def _paint_bridge_btn(self):
        canvas = getattr(self, "bridge_btn", None)
        if canvas is None:
            return
        p = THEMES[self.theme_name]
        canvas.configure(bg=p["card"])
        canvas.delete("all")
        ready = self.pad is not None
        running = ready and self.bridge_on
        if running:
            canvas.create_oval(2, 2, 34, 34, fill=BLUE, outline=BLUE)
            canvas.create_rectangle(13, 13, 23, 23, fill="white", outline="white")
        else:
            mark = BLUE if ready else p["muted"]
            canvas.create_oval(2, 2, 34, 34, outline=mark, width=2)
            canvas.create_polygon(14, 11, 14, 25, 25, 18, fill=mark, outline=mark)

    def _update_pad(self, s):
        c = self.pad_canvas
        for j, dot in enumerate(self.pad_stick_dots):
            if s is None:
                ax = ay = 0
            elif j == 0:
                ax, ay = s["lx"], s["ly"]
            else:
                ax, ay = s["rx"], s["ry"]
            cx = PAD_STICK_POS[j][0] + ax / 32768 * 18
            cy = PAD_STICK_POS[j][1] + ay / 32768 * 18
            c.coords(dot, cx - 5, cy - 5, cx + 5, cy + 5)

        for j, axis in enumerate(("lt", "rt")):
            val = max(0, s[axis]) if s else 0
            x = PAD_TRIG_X[j]
            h = 74 * val / 32767
            c.coords(self.pad_trig_fill[j], x - 6, 112 - h, x + 6, 112)
            c.itemconfig(self.pad_trig_text[j], text=str(int(round(val / 327.67))))

        if not self._press_alpha:
            for lbl, _, _ in BUTTONS:
                on = bool(s and s["btn"][lbl])
                c.itemconfig(self.pad_rings[lbl], state="normal" if on else "hidden")

    def _update_touchpad(self, s):
        touches = s.get("touches", []) if s else []
        click = bool(s.get("touch_click")) if s else False
        unsupported = bool(s.get("touch_unsupported")) if s else False
        c = self.pad_canvas
        x0, y0, x1, y1 = PAD_TOUCH_RECT
        if self.touch_rect is not None:
            c.itemconfig(
                self.touch_rect,
                outline=BLUE if click else "",
                fill=BLUE if click else "",
                stipple="gray25" if click else "",
            )
        self._paint_press(s)
        tw, th = x1 - x0, y1 - y0
        for k, dot in enumerate(self.finger_dots):
            if k < len(touches):
                x, y, pressure = touches[k]
                cx = x0 + x * tw
                cy = y0 + y * th
                r = 3 + 3 * max(0.0, min(1.0, pressure))
                c.coords(dot, cx - r, cy - r, cx + r, cy + r)
                c.itemconfig(dot, state="normal")
                c.tag_raise(dot)
            else:
                c.itemconfig(dot, state="hidden")
        if unsupported:
            texto = (
                "Este control no envía la posición del touchpad "
                "(reporte simple 0x01). Prueba a conectarlo con cable USB."
            )
            color = "#d68a2e"
            if click:
                texto += "  [CLICK detectado]"
        elif touches:
            texto = "   ".join(
                f"D{k + 1}: x={x:.2f} y={y:.2f} p={p:.2f}"
                for k, (x, y, p) in enumerate(touches)
            )
            color = self.color("ink")
            if click:
                texto += "   [CLICK]"
        else:
            texto = "Sin toques"
            color = self.color("ink")
            if click:
                texto += "   [CLICK]"
        self.touch_info.config(text=texto, foreground=color)

    def _paint_press(self, s):
        """Dibuja los botones pulsados en azul semitransparente."""
        if not self._press_alpha:
            return
        pressed = tuple(
            lbl for lbl, _, _ in BUTTONS if s and s["btn"].get(lbl)
        )
        click = bool(s and s.get("touch_click"))
        key = (pressed, click)
        if key == self._press_key:
            return
        self._press_key = key
        from PIL import Image, ImageDraw, ImageTk

        im = Image.new("RGBA", (PAD_IMG_W, PAD_IMG_H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(im)
        for lbl in pressed:
            x, y, rx, ry = PAD_POS[lbl]
            draw.ellipse(
                (x - rx, y - ry, x + rx, y + ry),
                fill=PRESS_FILL, outline=PRESS_EDGE, width=2,
            )
        if click:
            draw.rectangle(PAD_TOUCH_RECT, fill=PRESS_FILL, outline=PRESS_EDGE, width=2)
        self._press_photo = ImageTk.PhotoImage(im)
        self.pad_canvas.itemconfig(self._press_item, image=self._press_photo)

    def _set_window_icon(self):
        path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "Image", "app.ico"
        )
        if not os.path.isfile(path):
            return
        try:
            self.root.iconbitmap(path)
        except Exception:
            pass
        try:
            from PIL import Image, ImageTk

            img = Image.open(path).resize((64, 64), Image.LANCZOS)
            self._icon_img = ImageTk.PhotoImage(img)
            self.root.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def _build_led_select(self, head):
        card = tk.Frame(
            head, bg=CARD, highlightthickness=1, highlightbackground="#d5dce3",
        )
        card.grid(row=0, column=3, sticky="nsew", padx=(8, 0))
        self.led_accent = tk.Frame(card, bg="#1f6feb", width=5)
        self.led_accent.pack(side="left", fill="y")
        body = tk.Frame(card, bg=CARD)
        body.pack(side="left", fill="both", expand=True, padx=10, pady=8)
        self.led_cap = tk.Label(
            body, text="LED", bg=CARD, fg=MUTED,
            font=("Segoe UI", 8, "bold"), anchor="w",
        )
        self.led_cap.pack(anchor="w")
        self.led_select = tk.Frame(
            body, bg=CARD, highlightthickness=1, highlightbackground="#c5ced6",
            cursor="hand2",
        )
        self.led_select.pack(anchor="w", fill="x", pady=(4, 0))
        self.led_fill = tk.Frame(self.led_select, bg="#1f6feb", width=72, height=16)
        self.led_fill.pack(side="left", fill="both", expand=True)
        self.led_fill.pack_propagate(False)
        self.led_arrow = tk.Label(
            self.led_select, text="▾", bg="#f4f6f8", fg=INK,
            font=("Segoe UI", 8), width=2, cursor="hand2",
        )
        self.led_arrow.pack(side="right", fill="y")
        self.led_fill.bind("<Button-1>", self._open_color_mixer)
        self.led_select.bind("<Button-1>", self._open_color_mixer)
        self.led_arrow.bind("<Button-1>", self._toggle_led_menu)
        for w in (card, self.led_cap):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
        self._led_popup = None
        self._paint_led_swatch()

    def _toggle_led_menu(self, _event=None):
        if self._led_popup is not None and self._led_popup.winfo_exists():
            self._close_led_menu()
            return
        self._open_led_menu()

    def _open_led_menu(self):
        pop = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        try:
            pop.attributes("-topmost", True)
        except Exception:
            pass
        pop.configure(bg="#d5dce3")
        self.led_select.update_idletasks()
        x = self.led_select.winfo_rootx()
        y = self.led_select.winfo_rooty() + self.led_select.winfo_height()
        width = max(120, self.led_select.winfo_width())
        inner = tk.Frame(pop, bg=CARD, highlightthickness=1, highlightbackground="#c5ced6")
        inner.pack(fill="both", expand=True)
        current = tuple(self.led_color)
        for _name, rgb in LED_PRESETS:
            self._led_swatch_row(inner, rgb, current == rgb, lambda c=rgb: self._choose_led(c))
        tk.Frame(inner, height=4, bg=CARD).pack()
        pop.update_idletasks()
        pop.geometry(f"{width}x{inner.winfo_reqheight()}+{x}+{y}")
        self._recolor(pop)
        self._led_popup = pop
        self.root.bind_all("<Button-1>", self._led_click_away, add="+")
        pop.bind("<Escape>", lambda e: self._close_led_menu())

    def _led_swatch_row(self, parent, rgb, selected, command):
        hexcol = "#{:02x}{:02x}{:02x}".format(*rgb)
        wrap = tk.Frame(parent, bg=CARD)
        wrap.pack(fill="x", padx=4, pady=(4, 0))
        bar = tk.Frame(wrap, bg=hexcol, height=18, cursor="hand2")
        bar.pack(fill="x")
        bar.pack_propagate(False)
        edge = BLUE if selected else ("#c5ced6" if rgb == (0, 0, 0) else hexcol)
        bar.configure(highlightthickness=2, highlightbackground=edge)
        bar.bind("<Button-1>", lambda e: command())
        wrap.bind("<Button-1>", lambda e: command())

    def _led_click_away(self, event):
        if self._led_popup is None:
            return
        if self._inside(event.widget, self._led_popup) or self._inside(event.widget, self.led_select):
            return
        self._close_led_menu()

    @staticmethod
    def _inside(widget, parent):
        while widget is not None:
            if widget == parent:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _close_led_menu(self):
        pop = self._led_popup
        self._led_popup = None
        try:
            self.root.unbind_all("<Button-1>")
        except Exception:
            pass
        if pop is not None:
            try:
                pop.destroy()
            except Exception:
                pass

    def _choose_led(self, rgb):
        self._close_led_menu()
        self.apply_led(rgb)

    def _open_color_mixer(self, _event=None):
        if self._mixer is not None and self._mixer.winfo_exists():
            self._mixer.lift()
            self._mixer.focus_force()
            return "break"
        self._close_led_menu()
        win = tk.Toplevel(self.root)
        win.title("Color del LED")
        win.resizable(False, False)
        win.configure(bg=CARD)
        win.transient(self.root)
        self._mixer = win
        self._mixer_busy = False
        self._sv_hue = None
        win.protocol("WM_DELETE_WINDOW", self._close_color_mixer)

        pad = tk.Frame(win, bg=CARD, padx=12, pady=12)
        pad.pack()
        top = tk.Frame(pad, bg=CARD)
        top.pack(anchor="w")
        self.sv_canvas = tk.Canvas(
            top, width=210, height=130, highlightthickness=1,
            highlightbackground="#c5ced6", cursor="crosshair", bg=CARD,
        )
        self.sv_canvas.pack(side="left")
        self.hue_canvas = tk.Canvas(
            top, width=18, height=130, highlightthickness=1,
            highlightbackground="#c5ced6", cursor="sb_v_double_arrow", bg=CARD,
        )
        self.hue_canvas.pack(side="left", padx=(8, 0))
        self._sv_item = self.sv_canvas.create_image(0, 0, anchor="nw")
        self._sv_mark = self.sv_canvas.create_oval(0, 0, 0, 0, outline="white", width=2)
        self._hue_item = self.hue_canvas.create_image(0, 0, anchor="nw")
        self._hue_mark = self.hue_canvas.create_line(0, 0, 0, 0, fill="white", width=2)
        self.sv_canvas.bind("<Button-1>", self._on_sv_pick)
        self.sv_canvas.bind("<B1-Motion>", self._on_sv_pick)
        self.hue_canvas.bind("<Button-1>", self._on_hue_pick)
        self.hue_canvas.bind("<B1-Motion>", self._on_hue_pick)

        info = tk.Frame(pad, bg=CARD)
        info.pack(fill="x", pady=(10, 6))
        self.mix_preview = tk.Frame(info, width=46, height=22, bg="#1f6feb", highlightthickness=1, highlightbackground="#c5ced6")
        self.mix_preview.pack(side="left")
        self.mix_preview.pack_propagate(False)
        self.mix_hex = tk.Entry(info, width=8, font=("Consolas", 10), relief="solid", bd=1)
        self.mix_hex.pack(side="left", padx=(8, 0))
        self.mix_hex.bind("<KeyRelease>", self._on_mix_hex)

        self.mix_vars = []
        self.mix_scales = []
        self.mix_fields = [self.mix_hex]
        for label, idx in (("R", 0), ("G", 1), ("B", 2)):
            row = tk.Frame(pad, bg=CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, width=2, bg=CARD, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left")
            var = tk.IntVar(value=self.led_color[idx])
            scale = tk.Scale(
                row, from_=0, to=255, orient="horizontal", showvalue=False,
                variable=var, length=168, sliderlength=14, width=10,
                highlightthickness=0, bg=CARD, troughcolor="#e6ebf0",
                activebackground=BLUE, command=lambda _v, i=idx: self._on_mix_channel(),
            )
            scale.pack(side="left", padx=4)
            self.mix_scales.append(scale)
            spin = tk.Spinbox(
                row, from_=0, to=255, width=4, textvariable=var,
                command=self._on_mix_channel, relief="solid", bd=1,
            )
            spin.pack(side="left")
            spin.bind("<KeyRelease>", self._on_mix_channel)
            self.mix_vars.append(var)
            self.mix_fields.append(spin)

        self._draw_hue_bar()
        self._redraw_mixer(push_vars=True)
        self._recolor(win)
        for scale in self.mix_scales:
            scale.configure(
                bg=self.color("card"), troughcolor=self.color("track"),
                fg=self.color("ink"),
            )
        self._style_fields(self.mix_fields)
        place_top_right(win)
        return "break"

    def _close_color_mixer(self):
        win = self._mixer
        self._mixer = None
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass

    def _on_sv_pick(self, event):
        w = max(1, self.sv_canvas.winfo_width() - 1)
        h = max(1, self.sv_canvas.winfo_height() - 1)
        self.led_s = min(1.0, max(0.0, event.x / w))
        self.led_v = 1.0 - min(1.0, max(0.0, event.y / h))
        self._rgb_from_hsv()
        self._redraw_mixer(push_vars=True)
        self.apply_led(quiet=True)

    def _on_hue_pick(self, event):
        h = max(1, self.hue_canvas.winfo_height() - 1)
        self.led_h = min(1.0, max(0.0, event.y / h))
        self._rgb_from_hsv()
        self._redraw_mixer(push_vars=True)
        self.apply_led(quiet=True)

    def _on_mix_channel(self, *_args):
        if getattr(self, "_mixer_busy", False) or self._mixer is None:
            return
        try:
            rgb = tuple(max(0, min(255, int(v.get()))) for v in self.mix_vars)
        except (tk.TclError, ValueError):
            return
        self.led_color = rgb
        self._hsv_from_led()
        self._redraw_mixer(push_vars=False)
        self.apply_led(quiet=True)

    def _on_mix_hex(self, _event=None):
        if getattr(self, "_mixer_busy", False):
            return
        text = self.mix_hex.get().strip().lstrip("#")
        if len(text) != 6:
            return
        try:
            rgb = tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            return
        self.led_color = rgb
        self._hsv_from_led()
        self._redraw_mixer(push_vars=True, update_hex=False)
        self.apply_led(quiet=True)

    def _rgb_from_hsv(self):
        r, g, b = colorsys.hsv_to_rgb(self.led_h % 1.0, self.led_s, self.led_v)
        self.led_color = (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))

    def _hsv_from_led(self):
        r, g, b = (c / 255 for c in self.led_color)
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        self.led_s, self.led_v = s, v
        if s > 0.01:
            self.led_h = h

    def _draw_hue_bar(self):
        from PIL import Image, ImageTk

        w, h = 18, 130
        im = Image.new("RGB", (w, h))
        px = im.load()
        for y in range(h):
            color = colorsys.hsv_to_rgb(y / (h - 1), 1, 1)
            rgb = tuple(int(c * 255) for c in color)
            for x in range(w):
                px[x, y] = rgb
        self._hue_photo = ImageTk.PhotoImage(im)
        self.hue_canvas.itemconfig(self._hue_item, image=self._hue_photo)

    def _ensure_sv_image(self):
        from PIL import Image, ImageTk

        key = round(self.led_h, 3)
        if getattr(self, "_sv_hue", None) == key and getattr(self, "_sv_photo", None) is not None:
            return
        self._sv_hue = key
        w, h = 210, 130
        im = Image.new("RGB", (w, h))
        px = im.load()
        for y in range(h):
            v = 1 - y / (h - 1)
            for x in range(w):
                s = x / (w - 1)
                color = colorsys.hsv_to_rgb(self.led_h % 1.0, s, v)
                px[x, y] = tuple(int(c * 255) for c in color)
        self._sv_photo = ImageTk.PhotoImage(im)
        self.sv_canvas.itemconfig(self._sv_item, image=self._sv_photo)

    def _redraw_mixer(self, push_vars, update_hex=True):
        if self._mixer is None or not self._mixer.winfo_exists():
            return
        self._mixer_busy = True
        try:
            self._ensure_sv_image()
            x = int(self.led_s * 209)
            y = int((1 - self.led_v) * 129)
            self.sv_canvas.coords(self._sv_mark, x - 5, y - 5, x + 5, y + 5)
            hy = int((self.led_h % 1.0) * 129)
            self.hue_canvas.coords(self._hue_mark, 0, hy, 18, hy)
            r, g, b = self.led_color
            self.mix_preview.config(bg=f"#{r:02x}{g:02x}{b:02x}")
            if push_vars:
                for var, value in zip(self.mix_vars, self.led_color):
                    var.set(value)
            if update_hex:
                self.mix_hex.delete(0, "end")
                self.mix_hex.insert(0, f"#{r:02X}{g:02X}{b:02X}")
        finally:
            self._mixer_busy = False

    def _paint_led_swatch(self):
        r, g, b = self.led_color
        hexcol = f"#{r:02x}{g:02x}{b:02x}"
        fill = getattr(self, "led_fill", None)
        if fill is not None:
            fill.config(bg=hexcol)
        accent = getattr(self, "led_accent", None)
        if accent is not None:
            accent.config(bg="#5c6770" if (r, g, b) == (0, 0, 0) else hexcol)

    def apply_led(self, color=None, quiet=False):
        if color is not None:
            self.led_color = tuple(max(0, min(255, int(c))) for c in color[:3])
            self._hsv_from_led()
        self._paint_led_swatch()
        self._remember_led()
        self._led_quiet = quiet
        if quiet:
            if self._led_after is None:
                self._led_after = self.root.after(40, self._flush_led)
            return
        self._flush_led()

    def _remember_led(self):
        if getattr(self, "_led_saved", None) == self.led_color:
            return
        save_led_color(self.led_color)
        self._led_saved = self.led_color

    def _flush_led(self):
        self._led_after = None
        quiet = getattr(self, "_led_quiet", False)
        if self.ds4 is None:
            if not quiet:
                self._set_led_msg("Sin mando", RED)
            return
        r, g, b = self.led_color
        ok = False
        for value in ((r, g, b), f"#{r:02x}{g:02x}{b:02x}"):
            try:
                ok = bool(self.ds4.set_led(value))
            except Exception:
                ok = False
            if ok:
                break
        if ok:
            self._set_led_msg("LED", MUTED)
        elif not quiet:
            self._set_led_msg("No aceptado", RED)

    def _set_led_msg(self, text, color):
        cap = getattr(self, "led_cap", None)
        if cap is not None:
            cap.config(text=text, fg=color)

    def _drag_start(self, event):
        self._drag = (
            event.x_root - self.root.winfo_x(),
            event.y_root - self.root.winfo_y(),
        )

    def _drag_move(self, event):
        if not self._drag:
            return
        x = event.x_root - self._drag[0]
        y = event.y_root - self._drag[1]
        self.root.geometry(f"+{int(x)}+{int(y)}")

    def _integrate_gyro(self):
        """Suma la velocidad del giroscopio para ver el giro real en X y en Y."""
        now = pygame.time.get_ticks()
        prev = self._gyro_tick
        self._gyro_tick = now
        if prev is None or self.gyro is None:
            return
        dt = (now - prev) / 1000.0
        if dt <= 0 or dt > 0.25:
            return
        rx = math.degrees(self.gyro[0])
        ry = math.degrees(self.gyro[1])
        self.gyro_x_rate = rx
        self.gyro_y_rate = ry
        # Por debajo de esto es deriva del sensor, no un giro del mando.
        if abs(rx) >= 1.5:
            self.gyro_x_deg += rx * dt
        if abs(ry) >= 1.5:
            self.gyro_y_deg += ry * dt

    def _build_axis_box(self, parent):
        row = tk.Frame(parent, bg=BG)
        row.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        self.gyro_x_canvas = self._gyro_card(row, 0, "EJE X", "Cabeceo del giroscopio")
        self.gyro_y_canvas = self._gyro_card(row, 1, "EJE Y", "Guiñada del giroscopio")

    def _gyro_card(self, parent, col, title, subtitle):
        card = tk.Frame(
            parent, bg=CARD, highlightthickness=1, highlightbackground="#d5dce3",
        )
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0))
        tk.Label(
            card, text=title, bg=CARD, fg=INK,
            font=("Segoe UI", 10, "bold"), anchor="w",
        ).pack(anchor="w", padx=10, pady=(8, 0))
        tk.Label(
            card, text=subtitle, bg=CARD, fg=MUTED,
            font=("Segoe UI", 8), anchor="w",
        ).pack(anchor="w", padx=10)
        canvas = tk.Canvas(
            card, width=236, height=168, bg="#151a21", highlightthickness=0,
        )
        canvas.pack(padx=10, pady=(6, 10))
        return canvas

    def _update_axes(self):
        ready = self.sensors_ready and self.gyro is not None
        self._draw_gyro_x(self.gyro_x_canvas, ready)
        self._draw_gyro_y(self.gyro_y_canvas, ready)

    def _draw_gyro_x(self, c, ready):
        """Vista lateral: el mando cabecea alrededor del eje X."""
        c.delete("all")
        w, h = 236, 168
        cx, cy = w / 2, 78
        c.create_line(16, cy, w - 16, cy, fill="#2c3542")
        c.create_line(cx, 18, cx, 138, fill="#2c3542")
        if not ready:
            c.create_text(
                cx, cy, text=self.sensors_msg or "Sin giroscopio",
                fill="#8b97a6", font=("Segoe UI", 9), width=200, justify="center",
            )
        else:
            self._draw_rotated(
                c, cx, cy, self.gyro_x_deg, 50, 16, nose="right",
            )
        rate = self.gyro_x_rate if ready else 0.0
        ang = self.gyro_x_deg if ready else 0.0
        c.create_text(
            cx, 152,
            text=f"{rate:+.0f} °/s    {ang:+.0f}°",
            fill="#c5d0dc", font=("Segoe UI", 9),
        )

    def _draw_gyro_y(self, c, ready):
        """Vista superior: el mando gira alrededor del eje Y."""
        c.delete("all")
        w, h = 236, 168
        cx, cy = w / 2, 78
        c.create_oval(cx - 54, cy - 54, cx + 54, cy + 54, outline="#2c3542")
        c.create_line(cx, cy - 58, cx, cy + 58, fill="#2c3542")
        c.create_line(cx - 58, cy, cx + 58, cy, fill="#2c3542")
        if not ready:
            c.create_text(
                cx, cy, text=self.sensors_msg or "Sin giroscopio",
                fill="#8b97a6", font=("Segoe UI", 9), width=200, justify="center",
            )
        else:
            self._draw_rotated(
                c, cx, cy, self.gyro_y_deg, 22, 46, nose="up",
            )
        rate = self.gyro_y_rate if ready else 0.0
        ang = self.gyro_y_deg if ready else 0.0
        c.create_text(
            cx, 152,
            text=f"{rate:+.0f} °/s    {ang:+.0f}°",
            fill="#c5d0dc", font=("Segoe UI", 9),
        )

    def _draw_rotated(self, c, cx, cy, angle_deg, hw, hh, nose):
        rad = math.radians(angle_deg)
        cos, sin = math.cos(rad), math.sin(rad)

        def rp(x, y):
            return cx + x * cos - y * sin, cy + x * sin + y * cos

        body = [rp(-hw, -hh), rp(hw, -hh), rp(hw, hh), rp(-hw, hh)]
        c.create_polygon(body, fill="#243044", outline="#4aa3ff", width=2)
        if nose == "right":
            tip = [rp(hw + 12, 0), rp(hw - 2, -9), rp(hw - 2, 9)]
        else:
            tip = [rp(0, -hh - 12), rp(-9, -hh + 2), rp(9, -hh + 2)]
        c.create_polygon(tip, fill="#4aa3ff", outline="")
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#7eb6ff", outline="")

    def set_status(self, key, ok, text):
        accent, value = self.st[key]
        accent.config(bg=BLUE if ok else RED)
        value.config(text=text)

    def set_rumble_msg(self, text, color):
        if getattr(self, "rumble_msg", None) is not None:
            self.rumble_msg.config(text=text, foreground=color)

    def refresh_ui(self):
        drv_ok = self.pad is not None
        self.set_status(
            "drv", drv_ok,
            "Instalado y funcionando" if drv_ok else "No disponible",
        )
        ds4_ok = self.ds4 is not None
        self.set_status(
            "ds4", ds4_ok,
            self.ds4_name if ds4_ok else "No detectado",
        )
        bridge_ok = drv_ok and self.bridge_on
        self.set_status(
            "bridge", bridge_ok,
            "Activo · Xbox 360" if bridge_ok else "Detenido",
        )

        if drv_ok and ds4_ok and self.bridge_on:
            self.verdict.config(
                text="  Listo para abrir GTA V", fg=BLUE, bg=self.color("okbg"),
            )
        else:
            detail = "" if drv_ok else f"  {self.pad_error or ''}"
            self.verdict.config(
                text="  Revisa los indicadores de arriba" + detail,
                fg=RED, bg=self.color("badbg"),
            )

        s = self.state
        self._update_pad(s)
        self._update_touchpad(s)
        self._update_axes()
        self._update_battery()

    def _update_battery(self):
        lbl = getattr(self, "battery_lbl", None)
        if lbl is None:
            return
        level = -1
        if self.ds4 is not None and self.ds4_instance is not None:
            api = sensor_api()
            if api is not None:
                try:
                    joy = api.joy_from_id(int(self.ds4_instance))
                    if joy:
                        level = int(api.power(joy))
                except Exception:
                    level = -1
        # SDL solo informa tramos, no el porcentaje exacto del DS4.
        shown = {
            0: (5, RED),
            1: (20, "#c47b12"),
            2: (70, "#c47b12"),
            3: (100, "#1c7c45"),
            4: (100, "#1c7c45"),
            5: (100, "#1c7c45"),
        }
        if level not in shown or self.ds4 is None:
            lbl.config(text="—", fg=self.color("muted"))
            return
        pct, fg = shown[level]
        lbl.config(text=f"{pct}%", fg=fg)

    def on_close(self):
        if self._closing:
            return
        self._closing = True
        try:
            self._shutdown()
        finally:
            try:
                self.root.destroy()
            except Exception:
                pass
            # pythonw no tiene consola: si queda un hilo nativo (SDL o ViGEm)
            # el proceso seguiría en segundo plano. Esto lo termina siempre.
            os._exit(0)

    def _shutdown(self):
        try:
            for job in self.root.tk.call("after", "info"):
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
        except Exception:
            pass
        self._release_ds4()
        self._release_virtual_pad()
        try:
            controller.quit()
        except Exception:
            pass
        try:
            pygame.quit()
        except Exception:
            pass

    def _release_ds4(self):
        c = self.ds4
        self.ds4 = None
        if c is None:
            return
        try:
            c.rumble(0, 0, 0)
        except Exception:
            pass
        try:
            # Apaga la barra. El color elegido sigue en led_color.json.
            c.set_led((0, 0, 0))
        except Exception:
            pass
        try:
            c.quit()
        except Exception:
            pass

    def _release_virtual_pad(self):
        pad = self.pad
        self.pad = None
        self.bridge_on = False
        if pad is None:
            return
        try:
            pad.unregister_notification()
        except Exception:
            pass
        try:
            pad.reset()
            pad.update()
        except Exception:
            pass
        try:
            pad.cmp_func = None
            pad.__del__()
        except Exception:
            pass
        try:
            # El recolector no debe liberar otra vez el mismo dispositivo.
            pad.__class__.__del__ = lambda _self: None
        except Exception:
            pass


def hide_console():
    """Oculta la consola de Windows al arrancar la GUI."""
    if os.name != "nt":
        return
    try:
        import ctypes

        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE
    except Exception:
        pass


def set_taskbar_identity():
    """Hace que Windows use el icono de esta app y no el de Python."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Bluethoot.DS4Bridge"
        )
    except Exception:
        pass


if __name__ == "__main__":
    hide_console()
    set_taskbar_identity()
    root = tk.Tk()
    App(root)
    root.mainloop()
