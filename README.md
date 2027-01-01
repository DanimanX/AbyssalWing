# Abyssal Wing

**[Jugar en el navegador](https://danimanx.github.io/AbyssalWing/)** · [Descargar la última versión](https://github.com/DanimanX/AbyssalWing/releases/latest)

Usa un navegador con WebGL 2 y pulsa Enter o Z para empezar. Las flechas mueven la nave, X activa la bomba y C cambia el arma. También puedes usar un mando.

Para jugar desde el ZIP web, extrae `AbyssalWing-Web.zip`, ejecuta `python3 -m http.server 8000` en la carpeta de `index.html` y abre [localhost:8000](http://localhost:8000). GitHub Actions despliega la versión de `main` en Pages e incluye el ZIP web en las nuevas versiones etiquetadas.

**Abyssal Wing** es un *shoot-'em-up* espacial biomecánico de estilo **arcade japonés de 1994** inspirado en **Darius Gaiden**, desarrollado en **Godot 4 (`GL Compatibility / OpenGL ES 3.0`)** y diseñado desde cero para ejecutarse a **60 FPS constantes en consolas PortMaster con chipset Allwinner H700** (Anbernic RG35XX Plus/H/SP, RG34XX, RG40XX, RG28XX) y PC.

<p align="center">
  <img src="docs/screenshots/title.png" width="32%" alt="Pantalla de título 1994">
  <img src="docs/screenshots/boss_iron_fossil.png" width="32%" alt="Jefe 3D Iron Fossil">
  <img src="docs/screenshots/zone_map_28.png" width="32%" alt="Mapa piramidal de 28 zonas">
</p>

## Características principales

- **Resolución arcade nativa `320×240`** (escalado entero **2× exacto** a `640×480` en pantallas H700) con tipografía bitmap `8×8` propia y filtro *Nearest* sin difuminado.
- **Campaña completa de 7 Fases y 28 Zonas (`A` → `V'`)**: pirámide ramificada como el *Darius* original (`1+2+3+4+5+6+7 = 28` zonas), mapa interactivo entre fases y 7 zonas finales (`ENDING ZONE V..V'`).
- **Fondo con cambio dinámico de colores estilo Darius**: 6 temas psicodélicos con interpolación continua (`Color.lerp`), dithering Bayer 4×4 y océano de 12 tiras de perspectiva estilo Taito F3 sin fragment shaders pesados.
- **Modelos 3D prerrenderizados a sprite sheets 2D (cero carga 3D en H700)**:
  - **Silver Hawk 3D** con 5 frames de alabeo real (`-32°` a `+32°`), **orbes de poder 3D** giratorios de 8 frames y **minas giroscópicas 3D** de 8 frames.
  - **6 jefes biomecánicos 3D y un erizo en pixel art** (4 frames cada uno, 3 fases de combate y torretas destructibles): **Iron Fossil**, **Great Thing**, **Neon Illusion**, **Dual Shears**, **Electric Fan** **Storm Causer** y **Crown of Thorns** (+ variantes de fases avanzadas).
  - Incluye todos los modelos `.obj/.mtl` en [`assets/models/`](assets/models) y scripts de prerrenderizado para **Blender** ([`tools/blender_prerender.py`](tools/blender_prerender.py)) y **Godot 4 PBR** ([`tools/prerender_3d_godot.gd`](tools/prerender_3d_godot.gd)).
- **Dificultad arcade real de los 90**:
  - Modos **`1994 ARCADE`** y **`MANIAC 90S`** seleccionables en pantalla de título.
  - Sistema dinámico de **`RANK` (`RK:01..16`)**, inicio sin escudo gratuito, balas de venganza en Rank alto, hitstop arcade, **ARM Shield**, ocho armas de cinco niveles, misiles guiados con estela de humo, **Mid-Boss capturable** y **Black Hole Bomb**.
- **FM Metal Edition** incorpora 14 composiciones originales y ocho anuncios de armas. Las siete fases duran entre 88 y 92 segundos antes de la alarma. El subjefe entra al 37,5 % de la fase y el escenario cambia al comenzar el solo.
- **Puntuación**. Encadena bajas en 1,65 s para subir el multiplicador cada cinco enemigos hasta ×5. Destruir una formación suma 2.000 puntos. Completar una zona otorga 30.000 más 50.000 si conservas todas las vidas.
- **Armas**. Vulcan abre el abanico, Laser atraviesa enemigos, Wave oscila y Hunter persigue. Napalm daña un área, Thunder salta entre blancos, Orbit intercepta proyectiles y Photon concentra el daño. El orbe rojo mejora el nivel compartido. Perder una nave resta un nivel.

## Enemigos y suministros

El marlín dispara antes de acelerar, el cangrejo cubre los flancos, el calamar deja minas y la raya dispara tres proyectiles a distinta velocidad. El erizo blindado aparece en C, K y X. Sus minas forman corredores y alternan con abanicos de disparos. Cada torreta activa resta un 20 % del daño base de los disparos al casco.

Los portadores llevan un arco dorado. Arcade ofrece hasta seis por zona, separados por al menos 14 segundos. Maniac ofrece cuatro, separados por al menos 20 segundos. El orbe dorado del subjefe es adicional. Para regenerar las cinco hojas de sprites, instala Pillow y ejecuta `python3 tools/generate_reef.py`.

## Música y pruebas

La síntesis FM y los pulsos PSG se inspiran en YM2612 y SN76489. El juego reproduce archivos Ogg Vorbis mono de 22.050 Hz. Para regenerarlos instala NumPy y SoundFile y ejecuta `python3 tools/generate_metal.py`. Los anuncios se renderizaron con la voz Alex de macOS.

Ejecuta `godot --headless --path . tools/SoakTest.tscn` después de importar el proyecto. La prueba usa `user://soak_test.cfg`.

## Controles

En el título, pulsa arriba para Sound Test o abajo para el Top 10. Tras 16 segundos comienza la demostración. En pausa puedes ajustar velocidad, disparo automático, líneas CRT y vibración de pantalla. Al registrar iniciales, cambia de letra con izquierda/derecha, edita con arriba/abajo y confirma con disparo.

| Acción | Teclado | Gamepad H700 (SDL2 / `gptokeyb`) |
|---|---|---|
| Mover nave / Elegir ruta | Flechas / WASD | D-Pad / Stick izquierdo |
| Disparar (SHOT + BOMB) | `Z` / `J` / `Espacio` | `A` / `X` |
| Black Hole Bomb | `X` / `K` | `B` / `Y` / `R2` |
| Cambiar arma | `C` | `L1` / `R1` |
| Insertar crédito | `Tab` | `Select` |
| Pausa / Iniciar | `Enter` / `Esc` | `Start` |

## Ejecutar en PC

Requiere **Godot 4.3+** (probado en Godot 4.3 y 4.5.1):

```bash
godot --path .
```

## Desplegar en PortMaster (H700)

El paquete listo para portátil ([`portmaster/abyssalwing/abyssalwing.pck`](portmaster/abyssalwing/abyssalwing.pck), **~6,9 MiB**) y el lanzador [`portmaster/AbyssalWing.sh`](portmaster/AbyssalWing.sh) con mapeo SDL2/RG34XX y `gptokeyb` ya están incluidos. Consulta [`PORTMASTER_H700.md`](PORTMASTER_H700.md) para los pasos de copia a la tarjeta SD y reexportación.
