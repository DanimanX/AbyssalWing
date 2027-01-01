# Abyssal Wing — Guía para PortMaster H700 (SDL2 / OpenGL ES)

**Abyssal Wing** está diseñado desde cero para ejecutarse a **60 FPS constantes** en consolas ARM64 con chipset **Allwinner H700 + GPU Mali-G31 MP2** (Anbernic RG35XX Plus/H/SP, RG34XX, RG40XX, RG28XX) bajo Knulli, muOS o ArkOS.

## Decisiones técnicas para rendimiento en H700 / SDL2

- **Resolución nativa 4:3 (`640x480`)**: coincide 1:1 con la pantalla H700, con `stretch/mode="viewport"` y filtro `Nearest` (sin difuminado ni MSAA).
- **Renderizador `GL Compatibility` (`--rendering-driver opengl3_es`)**: compatible con libmali / Panfrost / gl4es. Sin 3D, sin post-procesado pesado, sin fragment shaders complejos.
- **Cambio de colores Darius ultraliviano**: las capas del cielo, planeta anillado, nubes, horizonte y océano biomecánico usan sprites ligeros con modulación de color (`Color.lerp`) por fotograma en GDScript, logrando transiciones psicodélicas continuas al estilo *Darius / Darius Gaiden* con costo de GPU prácticamente cero.
- **Object Pooling sin GC**: balas, misiles, estelas de humo y explosiones se dibujan mediante un gestor central con `_draw()` por lotes y arrays preasignados (cero `instantiate()`/`queue_free()` en lluvia de balas).
- **Audio**. 14 pistas Ogg Vorbis FM metal, efectos y voces WAV. Mezcla mono a 22.050 Hz.
- **Controles SDL2 + `gptokeyb`**: soporta tanto Gamepad nativo (SDL2 `gamecontrollerdb.txt` con fallback para RG34XX/Knulli) como mapeo `abyssalwing.gptk`.

## Controles

En el título, pulsa arriba para Sound Test o abajo para el Top 10. Tras 16 segundos comienza la demostración. En pausa puedes ajustar velocidad, disparo automático, líneas CRT y vibración de pantalla. Al registrar iniciales, cambia de letra con izquierda/derecha, edita con arriba/abajo y confirma con disparo.

| Acción | Teclado | Gamepad H700 |
|---|---|---|
| Mover nave | Flechas / WASD | D-Pad / Stick Izquierdo |
| Disparar (SHOT + Misiles BOMB) | `Z` / `J` / `Espacio` | `A` / `X` |
| Black Hole Bomb (Especial) | `X` / `K` | `B` / `Y` / `R2` |
| Cambiar arma | `C` | `L1` / `R1` |
| Crédito / Coin | `Tab` | `Select` |
| Pausa / Iniciar | `Enter` / `Esc` | `Start` |

## Cómo empaquetar para PortMaster

1. Abre `/PROCESOS/AbyssalWing/project.godot` en **Godot 4.3+**.
2. Ve a **Project → Export → PortMaster ARM64 PCK (H700)** y pulsa **Export PCK/ZIP** para generar:
   `portmaster/abyssalwing/abyssalwing.pck`
3. (Opcional) Copia `gamecontrollerdb.txt` dentro de `portmaster/abyssalwing/` si quieres soporte extendido de mandos SDL2.
4. Copia `portmaster/AbyssalWing.sh` y la carpeta `portmaster/abyssalwing/` a la carpeta `ports/` de tu tarjeta SD.
5. Ejecútalo desde el menú **Ports** de EmulationStation / muOS / Knulli.
