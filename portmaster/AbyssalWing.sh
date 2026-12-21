#!/bin/bash
# PortMaster launch script for Abyssal Wing (Allwinner H700 / Mali-G31 MP2 / SDL2)
# Compatible with Knulli, muOS, ArkOS, spruce (uses $0 instead of BASH_SOURCE for busybox ash)

XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
elif [ -f "/mnt/SDCARD/App/PortMaster/control.txt" ]; then
  controlfolder="/mnt/SDCARD/App/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

[ -f "$controlfolder/control.txt" ] && source "$controlfolder/control.txt"
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
get_controls 2>/dev/null

GAMEDIR="$(cd "$(dirname "$0")" && pwd)/abyssalwing"
CONFDIR="$GAMEDIR/savedata"
mkdir -p "$CONFDIR"
cd "$GAMEDIR" || exit 1

> "$GAMEDIR/log.txt" && exec > >(tee "$GAMEDIR/log.txt") 2>&1

# Keep saves & config strictly inside the SD card port folder
export XDG_DATA_HOME="$CONFDIR"
export XDG_CONFIG_HOME="$CONFDIR"

# SDL2 Controller mapping with H700/RG34XX fallback (Knulli may leave $sdl_controllerconfig empty)
[ -f "$GAMEDIR/gamecontrollerdb.txt" ] && export SDL_GAMECONTROLLERCONFIG_FILE="$GAMEDIR/gamecontrollerdb.txt"
if [ -n "$sdl_controllerconfig" ]; then
  export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"
fi
if [ -z "$SDL_GAMECONTROLLERCONFIG" ]; then
  export SDL_GAMECONTROLLERCONFIG="19000000010000000100000000010000,Anbernic RG34XX Controller,platform:Linux,b:b3,a:b4,dpdown:h0.4,leftx:a0,lefty:a1,lefttrigger:b12,dpleft:h0.8,rightshoulder:b8,leftshoulder:b7,righttrigger:b13,dpright:h0.2,back:b9,start:b10,dpup:h0.1,y:b6,x:b5,guide:b11,"
fi

# Mount PortMaster Weston + Godot 4 runtime (lightweight GL Compatibility / OpenGL ES 3.0)
weston_dir=/tmp/weston
$ESUDO mkdir -p "${weston_dir}"
weston_runtime="weston_pkg_0.2"
if [ ! -f "$controlfolder/libs/${weston_runtime}.squashfs" ]; then
  if [ ! -f "$controlfolder/harbourmaster" ]; then
    pm_message "This port requires PortMaster runtimes (weston_pkg_0.2 & godot_4.3)."
    sleep 5
    exit 1
  fi
  $ESUDO $controlfolder/harbourmaster --quiet --no-check runtime_check "${weston_runtime}.squashfs"
fi
if [[ "$PM_CAN_MOUNT" != "N" ]]; then
  $ESUDO umount "${weston_dir}" 2>/dev/null || true
fi
$ESUDO mount "$controlfolder/libs/${weston_runtime}.squashfs" "${weston_dir}"

godot_dir=/tmp/godot
$ESUDO mkdir -p "${godot_dir}"
godot_runtime="godot_4.3"
if [ ! -f "$controlfolder/libs/${godot_runtime}.squashfs" ]; then
  $ESUDO $controlfolder/harbourmaster --quiet --no-check runtime_check "${godot_runtime}.squashfs"
fi
if [[ "$PM_CAN_MOUNT" != "N" ]]; then
  $ESUDO umount "${godot_dir}" 2>/dev/null || true
fi
$ESUDO mount "$controlfolder/libs/${godot_runtime}.squashfs" "${godot_dir}"

# SDL2 gamepad-to-keyboard fallback + native joypad support
$GPTOKEYB "godot" -c "$GAMEDIR/abyssalwing.gptk" &
pm_platform_helper "$godot_dir/godot"

# Run Abyssal Wing at native H700 4:3 display size using GLES3 (gl_compatibility)
$ESUDO env CRUSTY_BLOCK_INPUT=1 $weston_dir/westonwrap.sh headless noop kiosk crusty_glx_gl4es \
  PATH="$godot_dir:$PATH" \
  XDG_DATA_HOME="$CONFDIR" \
  XDG_CONFIG_HOME="$CONFDIR" \
  SDL_GAMECONTROLLERCONFIG="$SDL_GAMECONTROLLERCONFIG" \
  godot --main-pack "$GAMEDIR/abyssalwing.pck" \
    --rendering-driver opengl3_es \
    --resolution "${DISPLAY_WIDTH:-640}x${DISPLAY_HEIGHT:-480}" \
    --audio-driver ALSA

$ESUDO $weston_dir/westonwrap.sh cleanup
if [[ "$PM_CAN_MOUNT" != "N" ]]; then
  $ESUDO umount "${weston_dir}" 2>/dev/null || true
  $ESUDO umount "${godot_dir}" 2>/dev/null || true
fi
pm_finish 2>/dev/null
