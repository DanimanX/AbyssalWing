# Abyssal Wing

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
  - **6 Jefes biomecánicos 3D animados** (4 frames cada uno, 3 fases de combate y torretas destructibles): **Iron Fossil**, **Great Thing**, **Neon Illusion**, **Dual Shears**, **Electric Fan** y **Storm Causer** (+ variantes de fases avanzadas).
  - Incluye todos los modelos `.obj/.mtl` en [`assets/models/`](assets/models) y scripts de prerrenderizado para **Blender** ([`tools/blender_prerender.py`](tools/blender_prerender.py)) y **Godot 4 PBR** ([`tools/prerender_3d_godot.gd`](tools/prerender_3d_godot.gd)).
- **Dificultad arcade real de los 90**:
  - Modos **`1994 ARCADE`** y **`MANIAC 90S`** seleccionables en pantalla de título.
  - Sistema dinámico de **`RANK` (`RK:01..16`)**, inicio sin escudo gratuito, balas de venganza en Rank alto, hitstop arcade, **ARM Shield**, evolución **Vulcan → Laser → Twin Wave**, misiles guiados con estela de humo, **Mid-Boss capturable** y **Black Hole Bomb**.
- **Banda sonora y SFX sintetizados al estilo Darius Gaiden (Zuntata / Taito EN)**:
  - 4 pistas en bucle (`bgm_title`, `bgm_stage`, `bgm_stage_b`, `bgm_boss`) con coro operático por formantes, breakbeats industriales y reverb estilo ES5510 + 13 SFX retro en WAV 22.05 kHz mono ([`tools/generate_zuntata_audio.py`](tools/generate_zuntata_audio.py)).

## Controles

| Acción | Teclado | Gamepad H700 (SDL2 / `gptokeyb`) |
|---|---|---|
| Mover nave / Elegir ruta | Flechas / WASD | D-Pad / Stick izquierdo |
| Disparar (SHOT + BOMB) | `Z` / `J` / `Espacio` | `A` / `X` |
| Black Hole Bomb | `X` / `K` | `B` / `Y` / `R2` |
| Alternar Auto-Fire | `C` | `L1` / `R1` |
| Insertar crédito | `Tab` | `Select` |
| Pausa / Iniciar | `Enter` / `Esc` | `Start` |

## Ejecutar en PC

Requiere **Godot 4.3+** (probado en Godot 4.8):

```bash
godot --path .
```

## Desplegar en PortMaster (H700)

El paquete listo para portátil ([`portmaster/abyssalwing/abyssalwing.pck`](portmaster/abyssalwing/abyssalwing.pck), **~973 KB**) y el lanzador [`portmaster/AbyssalWing.sh`](portmaster/AbyssalWing.sh) con mapeo SDL2/RG34XX y `gptokeyb` ya están incluidos. Consulta [`PORTMASTER_H700.md`](PORTMASTER_H700.md) para los pasos de copia a la tarjeta SD y reexportación.
