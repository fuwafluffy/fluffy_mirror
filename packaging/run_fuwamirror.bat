@echo off
rem ============================================================
rem  FuwaMirror 起動バッチ（組み立て済みパッケージ用）
rem  uxplay.exe と同じフォルダに置いて使う前提のレイアウト:
rem    FuwaMirror\
rem      uxplay.exe            本体
rem      run_fuwamirror.bat    このファイル
rem      *.dll                 本体が必要な DLL 一式
rem      lib\gstreamer-1.0\    GStreamer プラグイン (DLL)
rem      libexec\gstreamer-1.0\gst-plugin-scanner.exe (あれば)
rem  iPhone のコントロールセンター → 画面ミラーリング に
rem  「FuwaMirror」と表示される。
rem ============================================================
setlocal
cd /d %~dp0

if not exist "%~dp0uxplay.exe" (
  echo uxplay.exe が見つからないよ。
  echo このバッチは uxplay.exe と同じフォルダに置いてね。
  pause
  exit /b 1
)

rem 同じフォルダの DLL を最優先で読ませる
set "PATH=%~dp0;%PATH%"
rem GStreamer プラグインの場所を教える（映像・音声のデコード用）
if exist "%~dp0lib\gstreamer-1.0" set "GST_PLUGIN_PATH=%~dp0lib\gstreamer-1.0"
if exist "%~dp0libexec\gstreamer-1.0\gst-plugin-scanner.exe" set "GST_PLUGIN_SCANNER=%~dp0libexec\gstreamer-1.0\gst-plugin-scanner.exe"
rem プラグイン一覧のキャッシュはパッケージ内に作る（書き込み権限対策）
set "GST_REGISTRY=%~dp0gst-registry.bin"

echo FuwaMirror を起動するよ。
echo iPhone の画面ミラーリングから「FuwaMirror」を選んでね。
echo 止めるときは Ctrl+C。
echo.
"%~dp0uxplay.exe" -n FuwaMirror -vsync no
pause
endlocal
