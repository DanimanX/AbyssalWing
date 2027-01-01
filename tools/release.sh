#!/usr/bin/env bash
set -euo pipefail
root=$PWD
work=$(mktemp -d)
out=$root/build/dist
mkdir -p "$out" "$work"/{desktop,switch/AbyssalWing,ports}
cp -R portmaster/. "$work/ports/"
fetch() {
  curl --fail --location --silent --show-error --retry 4 "$1" -o "$2"
  printf '%s  %s\n' "$3" "$2" | "sha${4:-256}sum" -c -
}
engine() {
  local version=$1 file=Godot_v$1-stable_linux.x86_64
  fetch "https://github.com/godotengine/godot-builds/releases/download/$version-stable/$file.zip" "$work/$file.zip" "$2" "${3:-256}"
  unzip -q "$work/$file.zip" -d "$work"
  godot=$work/$file
}
run() { "$godot" --headless --path "$root" "$@"; }
# Isolate the two import caches and keep generated builds outside res://.
touch build/.gdignore
engine 4.3 fd52bb4ba8acc30ca5accd1c566d470ad7282f891ccc0995dfafabcf92bcf76280ce182bf9d80ebd885f3ed2165d01e1fc3f2928436b15498dfbd98656c2a45a 512
run --import
run --quit-after 900 tools/SoakTest.tscn 2>&1 | tee "$work/tests"
grep -q '^PASS:' "$work/tests"
! grep -q 'SCRIPT ERROR' "$work/tests" || exit 1
run --export-pack 'PortMaster ARM64 PCK (H700)' "$work/ports/abyssalwing/abyssalwing.pck"
(cd "$work/ports" && zip -qr "$out/abyssalwing.zip" AbyssalWing.sh abyssalwing)
mv .godot "$work/cache43"
engine 4.7.2 cadd3204e728a35d3f13adb7fd0d7902636b79f6b95c40c265eb73b6c35329e4
fetch https://github.com/godotengine/godot-builds/releases/download/4.7.2-stable/Godot_v4.7.2-stable_export_templates.tpz "$work/templates.tpz" f298490b8d44d934be425a5a65a51bf15f422428b229a06a6e11d9ffea248011
templates=$HOME/.local/share/godot/export_templates/4.7.2.stable
mkdir -p "$templates"
unzip -qj "$work/templates.tpz" 'templates/*release*' 'templates/macos.zip' 'templates/version.txt' 'templates/android_debug.apk' -d "$templates"
run --import
web=$root/build/web
mkdir -p "$web"
run --export-release Web "$web/index.html"
(
  cd "$web"
  for f in index.html index.js index.wasm index.pck; do test -s "$f"; done
  zip -qr "$out/AbyssalWing-Web.zip" .
)
run --export-release 'Linux x86_64 Desktop' "$work/desktop/AbyssalWing.x86_64"
run --export-release 'Linux ARM64' "$work/desktop/AbyssalWing.arm64"
run --export-release 'Windows x86_64' "$work/desktop/AbyssalWing.exe"
mac="$out/AbyssalWing-macOS-universal.zip"
run --export-release 'macOS Universal' "$mac"
unzip -p "$mac" '*/Contents/MacOS/*' > "$work/mac-bin"
file "$work/mac-bin" | tee "$work/mac-arch"
grep -q x86_64 "$work/mac-arch"
cd "$work/desktop"
file AbyssalWing.*
chmod +x AbyssalWing.{arm64,x86_64}
zip -q "$out/AbyssalWing-Windows-x86_64.zip" AbyssalWing.exe
zip -q "$out/AbyssalWing-Linux-x86_64.zip" AbyssalWing.x86_64
zip -q "$out/AbyssalWing-Linux-arm64.zip" AbyssalWing.arm64
cd "$root"

nx=$work/switch/AbyssalWing
fetch https://github.com/bavvtm/godot-platform-switch/releases/download/v0.4.6-dev/Godot_4.7.2-stable_switch.release.nro "$nx/AbyssalWing.nro" 3ad2ce1460df732610184552c1818acb83c52b141d7b1e3a516f4cc3bab3a4ab
curl -fsSL --retry 3 https://raw.githubusercontent.com/bavvtm/godot-platform-switch/v0.4.6-dev/LICENSE -o "$nx/LICENSE-switch.txt"
run --export-pack 'Switch ARM64 PCK' "$nx/AbyssalWing.pck"
(cd "$work" && zip -qr "$out/AbyssalWing-Switch-arm64-homebrew.zip" switch)

cat > "$out/release-notes.md" <<'EOF'
[Jugar en el navegador](https://danimanx.github.io/AbyssalWing/) · Para usar el ZIP web, extrae los archivos y sirve la carpeta por HTTP.

FM Metal Edition • 42 composiciones originales (53 min 28 s). Cada una de las 28 zonas y los siete tipos de jefe tiene su propio tema. Pulsa arriba en el título para escuchar la banda sonora en Sound Test.

- PortMaster H700: extrae abyssalwing.zip en ports/.
- Nintendo Switch ARM64: homebrew experimental con [godot-platform-switch](https://github.com/bavvtm/godot-platform-switch/releases/tag/v0.4.6-dev). Copia la carpeta switch/ a la raíz de la SD. Conserva juntos el NRO y el PCK.
- Windows, macOS y Linux: descomprime el ZIP correspondiente. macOS sin notarización.
- Android ARM64: APK para instalación directa. Usa un mando.
EOF
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$work/release.jks"
if [[ -n ${ANDROID_KEYSTORE_BASE64:-} ]]; then
  printf '%s' "$ANDROID_KEYSTORE_BASE64" | base64 -d > "$GODOT_ANDROID_KEYSTORE_RELEASE_PATH"
else
  ANDROID_KEY_ALIAS=abyssalwing
  ANDROID_KEY_PASSWORD=$(openssl rand -hex 24)
  keytool -genkeypair -keystore "$GODOT_ANDROID_KEYSTORE_RELEASE_PATH" -storetype JKS \
    -alias "$ANDROID_KEY_ALIAS" -storepass "$ANDROID_KEY_PASSWORD" -keypass "$ANDROID_KEY_PASSWORD" \
    -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Abyssal Wing"
  echo 'El APK usa una firma temporal. Una versión posterior puede requerir desinstalar la anterior y perder los datos locales.' >> "$out/release-notes.md"
fi
export GODOT_ANDROID_KEYSTORE_RELEASE_USER=${ANDROID_KEY_ALIAS:?}
export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=${ANDROID_KEY_PASSWORD:?}
cfg=$HOME/.config/godot/editor_settings-4.7.tres
if [[ ! -f $cfg ]]; then
  mkdir -p "$(dirname "$cfg")"
  printf '[gd_resource type="EditorSettings" format=3]\n\n[resource]\n' > "$cfg"
fi
sed -i '/^export\/android\/\(android_sdk_path\|java_sdk_path\) =/d' "$cfg"
printf '\nexport/android/android_sdk_path = "%s"\nexport/android/java_sdk_path = "%s"\n' "$ANDROID_HOME" "$JAVA_HOME" >> "$cfg"
apk=$out/AbyssalWing-Android-arm64.apk
run --export-release 'Android ARM64' "$apk"
"$(find "$ANDROID_HOME/build-tools" -name apksigner | sort -V | tail -1)" verify "$apk"
cd "$out"
for archive in *.zip; do unzip -tq "$archive"; done
sha256sum *.zip *.apk > SHA256SUMS
