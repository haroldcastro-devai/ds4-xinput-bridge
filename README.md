# ds4-xinput-bridge

Puente de **DualShock 4** (USB o Bluetooth) a un **mando Xbox 360 virtual** para
GTA V y cualquier juego de Windows que use **XInput**.

La aplicación lee el DS4 con SDL (`pygame-ce`) y reenvía botones, sticks y
gatillos por [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases). La ventana
muestra el mando en vivo, el touchpad, el giroscopio, la batería y el color de
la barra de luz.

![Ventana del puente DS4 -> XInput](docs/screenshot.png)

Desarrollado por [haroldcastro-devai](https://github.com/haroldcastro-devai).

## Licencia y colaboración

Este proyecto es **software libre** bajo la licencia [MIT](LICENSE).

Cualquiera puede usarlo, copiarlo y modificarlo. Las contribuciones para
mejorar el script son bienvenidas: correcciones, soporte de más mandos, mejor
lectura de sensores o de batería, y traducción. Abre un issue o envía un cambio
con una descripción breve de qué mejora y cómo lo probaste.

## Capturas

La imagen de arriba es la ventana principal: indicadores de ViGEmBus, control y
puente, el dibujo del DualShock 4, el touchpad, los ejes del giroscopio y el
selector del LED. El archivo debe guardarse en `docs/screenshot.png`.

## Requisitos

- Windows 10 u 11
- [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases)
- Python 3.10 o superior

ViGEmBus fue retirado por su autor, Nefarius: el repositorio está archivado
desde noviembre de 2023 y ya no recibe actualizaciones
([aviso de fin de vida](https://docs.nefarius.at/projects/ViGEm/End-of-Life/)).
El driver instalado sigue funcionando en Windows 10 y 11, pero puede dejar de
hacerlo en el futuro.
- Dependencias: `python -m pip install -r requirements.txt`

En Python 3.14 el `pygame` clásico no tiene wheel. Este proyecto usa
**pygame-ce**, que se importa igual como `pygame`.

## Ejecutar

```bat
run.bat
```

`run.bat` abre la ventana sin consola. También puedes usar `python ds4_bridge.py`;
en ese caso la consola se oculta al arrancar.

1. Empareja el DS4: mantén **PS + Share** hasta que la luz parpadee, o conéctalo por USB.
2. Comprueba las tarjetas de arriba: ViGEmBus, control y puente.
3. Deja esta ventana abierta y abre GTA V. Windows verá un **Xbox 360 Controller**.

La ventana se abre en la esquina superior derecha y se puede mover. El tamaño
está fijo.

## Qué muestra la ventana

- **Indicadores** de ViGEmBus, del control detectado y del puente.
- **Batería** del DS4. Por cable suele verse al 100 %. Por Bluetooth, SDL solo
  informa tramos (100 %, 70 %, 20 % o 5 %).
- **Mando dibujado** con cada botón, stick y gatillo en su sitio. La pulsación
  se marca en azul semitransparente. El botón **PS** se muestra y no se reenvía
  al juego, porque el Xbox 360 virtual no tiene ese botón.
- **Touchpad** encima del de la imagen, con hasta dos dedos.
- **Giroscopio** en dos recuadros: eje X (cabeceo) y eje Y (guiñada).
- **LED**: una muestra de color abre el mezclador (tono, saturación, brillo,
  hexadecimal y RGB). El color se envía al mando mientras lo cambias. La flecha
  ofrece colores rápidos.

## Mapeo

| PS4 | Xbox 360 |
| --- | --- |
| Cruz / Círculo / Cuadrado / Triángulo | A / B / X / Y |
| L1 / R1 | LB / RB |
| Share / Options | Back / Start |
| L3 / R3 | Clic de los sticks |
| Cruceta | Cruceta |
| Sticks | Sticks (el eje Y se invierte, como exige XInput) |
| L2 / R2 | Gatillos analógicos 0–255 |

## Notas para GTA V

- GTA V usa XInput. El mando virtual aparece como `Xbox 360 Controller`.
- Si la entrada se duplica, desactiva **Steam Input** en GTA V.
- La vibración del juego se reenvía al DS4. El botón **Probar vibración** la
  dispara desde la ventana.
- El touchpad y el giroscopio viajan en el reporte extendido del DS4. Con este
  mando, por Bluetooth a menudo solo llega el reporte simple (sticks y botones).
  Por **cable USB** sí llegan la posición del touchpad y los sensores.

## Pruebas

Desde la raíz del repositorio:

- `python tests/functional_test.py`: comprueba por XInput los botones, sticks y gatillos del mando virtual.
- `python tests/selftest.py ds4_bridge`: arranca la ventana unos segundos y reporta excepciones de Tk.
- `python tests/rumble_integration_test.py`: comprueba que la vibración del mando virtual llega al callback.
- `python tests/touch_integration_test.py`: comprueba el touchpad con un DS4 virtual. No debe haber un DS4 físico conectado, porque la app toma el primero que encuentra.

## Estructura

| Archivo | Función |
| --- | --- |
| `ds4_bridge.py` | Aplicación: lectura del DS4, mando virtual y ventana |
| `run.bat` | Arranque sin consola |
| `install.bat` | Instala las dependencias |
| `requirements.txt` | `pygame-ce` y `vgamepad` |
| `tests/` | Pruebas de XInput, de la ventana, de vibración y del touchpad |
| `Image/` | Dibujo del mando e icono de la ventana |

## Créditos

- Imagen del mando (`Image/Dualshock_4_Layout.svg.png`): PNG derivado de
  [Dualshock 4 Layout.svg](https://commons.wikimedia.org/wiki/File:Dualshock_4_Layout.svg),
  obra de **Tokyoship**, publicada en Wikimedia Commons bajo
  [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
  Atribución: Tokyoship, Wikimedia Commons.
- [ViGEmBus](https://github.com/nefarius/ViGEmBus), de Nefarius: driver que crea el mando virtual.
- [vgamepad](https://github.com/yannbouteiller/vgamepad): biblioteca de Python que habla con ese driver.

---

**haroldcastro-devai**
Desarrollador de ds4-xinput-bridge.
https://github.com/haroldcastro-devai
