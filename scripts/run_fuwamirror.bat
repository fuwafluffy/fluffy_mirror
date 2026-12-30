@echo off
rem FuwaMirror 起動バッチ (Windows)
rem build_windows_msys2.sh でビルドした uxplay.exe を
rem 「FuwaMirror」という名前で AirPlay 受信開始する。
rem iPhone のコントロールセンター → 画面ミラーリング に
rem 「FuwaMirror」と表示される。
setlocal
cd /d %~dp0..
if not exist build-uxplay\uxplay.exe (
  echo uxplay.exe が見つからないよ。先に MSYS2 で
  echo scripts\build_windows_msys2.sh を実行してビルドしてね。
  pause
  exit /b 1
)
echo FuwaMirror を起動するよ。iPhone の画面ミラーリングから
echo 「FuwaMirror」を選んでね。止めるときは Ctrl+C。
build-uxplay\uxplay.exe -n FuwaMirror -vsync no
pause
