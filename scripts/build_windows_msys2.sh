#!/usr/bin/env bash
# FuwaMirror: Windows (MSYS2 MinGW x64) で UxPlay をビルドするスクリプト
#
# 前提:
#   - Windows 10/11 64bit に MSYS2 をインストール済み
#   - 「MSYS2 MinGW x64」ターミナルで実行すること
#   - README.md の手順2の pacman パッケージをインストール済み
#
# やること:
#   1. FDH2/UxPlay のソースを取得（既にあれば git pull）
#   2. CMake + Ninja でビルド
#   3. build-uxplay/uxplay.exe ができる
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
SRC="$ROOT/third_party/UxPlay"
BUILD="$ROOT/build-uxplay"

if [ ! -d "$SRC/.git" ]; then
  mkdir -p "$ROOT/third_party"
  git clone https://github.com/FDH2/UxPlay "$SRC"
else
  git -C "$SRC" pull --ff-only || true
fi

mkdir -p "$BUILD"
cd "$SRC"
cmake -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release -DNO_X11_DEPS=ON .
cmake --build "$BUILD"

echo ""
echo "ビルド完了: $BUILD/uxplay.exe"
echo "起動は scripts/run_fuwamirror.bat からどうぞ"
