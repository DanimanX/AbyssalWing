# Abyssal Wing

## [Play Abyssal Wing in your browser](https://danimanx.github.io/AbyssalWing/)

**Open [danimanx.github.io/AbyssalWing](https://danimanx.github.io/AbyssalWing/) and press Enter or Z to start.** No installation is required. Use a WebGL 2 browser and a keyboard or gamepad.

Move with the arrow keys, press **C** to switch weapons, and use **X** to drop a Black Hole Bomb. Auto-fire is on by default.

[Download the latest release](https://github.com/DanimanX/AbyssalWing/releases/latest) for Windows, macOS, Linux, Android, PortMaster, Nintendo Switch homebrew, or a self-hosted web build.

Abyssal Wing is a side-scrolling arcade shooter inspired by *Darius Gaiden* and Japanese arcades of the 1990s. Fight through seven stages, choose your route across 28 zones, and face biomechanical sea creatures to an original FM metal soundtrack.

<p align="center">
  <img src="docs/screenshots/title.png" width="32%" alt="Abyssal Wing title screen">
  <img src="docs/screenshots/boss_iron_fossil.png" width="32%" alt="Fighting the Iron Fossil boss">
  <img src="docs/screenshots/zone_map_28.png" width="32%" alt="Branching map of all 28 zones">
</p>

## Controls

| Action | Keyboard | H700 gamepad (SDL2 / `gptokeyb`) |
|---|---|---|
| Start or pause | Enter / Esc | Start |
| Move or choose a route | Arrow keys / WASD | D-pad / Left stick |
| Fire guns and missiles | Z / J / Space | A / X |
| Black Hole Bomb | X / K | B / Y / R2 |
| Switch weapons | C | L1 / R1 |
| Insert credit | Tab | Select |

On the title screen, press **Left or Right** to choose **1994 Arcade** or **Maniac 90s**, **Up** to open Sound Test, or **Down** to view the top 10 scores. A gameplay demo starts after 16 seconds of inactivity.

Pause to adjust ship speed, auto-fire, CRT scanlines, and screen shake. When entering initials, move between letters with Left and Right, change each letter with Up and Down, and press Fire to save.

## Campaign and combat

Each run starts in Zone A. Choose a route between stages to reach one of seven final zones. Each stage lasts about 88–92 seconds before the boss warning. The capturable mid-boss arrives three-eighths of the way through, and the scenery changes as the solo begins.

You start without a shield. Collect ARM upgrades, guided missiles, and Black Hole Bombs to survive. The dynamic rank system ranges from 1 to 16. At higher ranks, some enemies fire a final shot when destroyed.

### Weapons and supplies

All eight weapons share five power levels. Collect a red orb to gain a level. Losing a ship costs one level.

| Weapon | Effect |
|---|---|
| Vulcan | Fires a widening spread |
| Laser | Pierces enemies |
| Wave | Sweeps up and down |
| Hunter | Homes in on targets |
| Napalm | Damages nearby enemies on impact |
| Thunder | Chains between targets |
| Orbit | Intercepts incoming projectiles |
| Photon | Concentrates damage in a single shot |

Look for a **golden arc** around supply carriers. Arcade offers up to six carriers per zone, at least 14 seconds apart. Maniac offers up to four, at least 20 seconds apart. The mid-boss drops an extra gold orb.

### Enemies and bosses

Marlins fire before accelerating, crabs cover the flanks, squid lay mines, and rays fire three shots at different speeds. The armored urchin in zones C, K, and X alternates between mine corridors and fans of bullets.

The seven boss types are Iron Fossil, Great Thing, Neon Illusion, Dual Shears, Electric Fan, Storm Causer, and Crown of Thorns. Later zones introduce variants. Each fight has three phases. **Destroy the turrets first.** Each active turret reduces damage to the hull by 20% of your shot's base damage.

### Scoring

- Destroy another enemy within 1.65 seconds to keep your chain alive. Every five enemies raise the multiplier, up to ×5.
- Destroy a complete formation for 2,000 bonus points.
- Clear a zone for 30,000 points and earn an extra 50,000 if you finish it without losing a ship.

## Downloads and local play

### Web ZIP

For the quickest start, [play online](https://danimanx.github.io/AbyssalWing/). To host a local copy, extract `AbyssalWing-Web.zip` from the [latest release](https://github.com/DanimanX/AbyssalWing/releases/latest). In the folder containing `index.html`, run the following command and open [localhost:8000](http://localhost:8000/).

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

GitHub Actions deploys successful builds of `main` to GitHub Pages and includes the web ZIP in tagged releases.

### PortMaster H700

Extract `abyssalwing.zip` into the SD card's `ports/` directory. Keep [AbyssalWing.sh](portmaster/AbyssalWing.sh) alongside the `abyssalwing/` folder containing the [game pack](portmaster/abyssalwing/abyssalwing.pck) and controller mapping. See the [PortMaster H700 guide (Spanish)](PORTMASTER_H700.md) for installation and export details.

The game targets 60 FPS on Allwinner H700 handhelds, including the Anbernic RG35XX Plus/H/SP, RG34XX, RG40XX, and RG28XX.

## Development

Use Godot 4.3 or later with the GL Compatibility renderer. The project has been tested with Godot 4.3 and 4.5.1. From the repository root, run the following commands to import, test, and launch the game. The automated test uses a separate save file at `user://soak_test.cfg`.

```bash
godot --headless --path . --import
godot --headless --path . tools/SoakTest.tscn
godot --path .
```

### Graphics

The native 320×240 image scales exactly 2× to 640×480 with nearest-neighbor filtering and a custom 8×8 bitmap font. Six color themes, 4×4 Bayer dithering, and 12 scrolling ocean strips create the changing backgrounds.

The ship has five banking frames, power orbs and gyroscopic mines have eight frames, and bosses have four frames each. Six bosses use pre-rendered 3D sprites. Crown of Thorns uses pixel art.

- Browse the [OBJ and MTL models](assets/models) and the rendering scripts for [Blender](tools/blender_prerender.py) and [Godot](tools/prerender_3d_godot.gd).
- To regenerate the four reef enemies and the urchin boss, install Pillow and run `python3 tools/generate_reef.py`.

### Music and sound

Each of the 28 zones and seven boss types has its own theme. Seven more cues cover the title, route selection, warning, continue, game over, stage clear, and ending. All 42 original tracks use SN76489 tone and noise commands plus a four-operator YM2612 bass patch. Game Music Emu renders the chip registers offline. The game plays mono Ogg Vorbis files at 22,050 Hz. Install NumPy, SoundFile, and the Game Music Emu 0.6.4 shared library with VGM and YM2612 support. Set `GME_LIBRARY` to the library path if needed. Run `python3 tools/generate_metal.py` to rebuild the score. The eight weapon announcements use the macOS Alex voice.
