#!/usr/bin/env bash
# Usage: bash tools/check.sh <file or folder>...   (type-check and lint only the given paths)
cd "$(dirname "$0")/.." || exit 1
map="build/sourcemap-$$.json"; mkdir -p build
rojo sourcemap default.project.json --include-non-scripts -o "$map" || exit 1
luau-lsp analyze --definitions:@roblox=tools/globalTypes.d.luau --sourcemap="$map" --base-luaurc=.luaurc "$@"; a=$?
selene "$@"; b=$?
rm -f "$map"
[ $a -eq 0 ] && [ $b -eq 0 ]
