#!/usr/bin/env bash
# Build DFY_BlueWhale.dll against a local Cities: Skylines II install.
# One mod carries both local buildings: BlueWhalePavilionPark (8x8 landmark) and
# WhaleBayCity (40x40 station model). The game ships its own Mono profile in
# Cities2_Data/Managed, so the mod is compiled with the SDK Roslyn csc against
# those assemblies instead of a .NET targeting pack.
# Usage: ./build/build.sh ["D:/steam/steamapps/common/Cities Skylines II"]
set -euo pipefail

if [ -n "${BASH_SOURCE[0]:-}" ]; then
  root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
else
  root="$(cd "$(dirname "$0")/.." && pwd)"
fi
game="${1:-D:/steam/steamapps/common/Cities Skylines II}"
managed="$game/Cities2_Data/Managed"
[ -d "$managed" ] || { echo "Managed folder not found: $managed" >&2; exit 1; }

dotnet_root="$(dirname "$(command -v dotnet)")"
csc="$(ls "$dotnet_root"/sdk/*/Roslyn/bincore/csc.dll 2>/dev/null | tail -1)"
[ -n "$csc" ] || { echo "csc.dll not found next to the dotnet host" >&2; exit 1; }

# Native Windows path for a file, so the response file needs no cygpath.
wfile() { printf '%s/%s' "$(cd "$(dirname "$1")" && pwd -W)" "$(basename "$1")"; }

node "$root/build/versions.cjs" "$root"

out="$root/dist/DFY_BlueWhale"
stage="$root/dist/DFY.PavilionSetup"
rm -rf "$stage"
mkdir -p "$out" "$root/build/obj" "$stage/Art/BlueWhalePavilionPark" "$stage/Art/WhaleBayCity"
rsp="$root/build/obj/DFY_BlueWhale.rsp"

{
  printf '%s\n' -nologo -nostdlib+ -target:library -langversion:latest -unsafe+ -optimize+ -deterministic+ -debug:portable
  printf -- '-out:"%s"\n' "$(wfile "$out/DFY_BlueWhale.dll")"
  for f in "$managed"/*.dll; do printf -- '-r:"%s"\n' "$(wfile "$f")"; done
  for f in "$root"/source/*.cs; do printf '"%s"\n' "$(wfile "$f")"; done
} > "$rsp"

dotnet exec "$csc" "@$(wfile "$rsp")"
[ -f "$out/DFY_BlueWhale.dll" ] || { echo "Compilation produced no DLL" >&2; exit 1; }

cp "$root/mod.json" "$root/DFY_BlueWhale.mjs" "$root/payload.sha256" "$out/"
cp "$root"/Art/BlueWhalePavilionPark/* "$stage/Art/BlueWhalePavilionPark/"
cp "$root"/Art/WhaleBayCity/* "$stage/Art/WhaleBayCity/"
cp "$root/Menu/BlueWhalePavilionPark_Icon.png" "$root/Menu/WhaleBayCity_Icon.png" "$stage/"
node "$root/build/package.cjs" "$root" "$out"

echo "Built: $out/DFY_BlueWhale.dll"
echo "Mod folder: $out"
echo "Staging data: $stage"
