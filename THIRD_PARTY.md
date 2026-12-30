# 土台の調査メモ（2026-12-30 ウェブ調査）

AirPlay ミラーリング受信のオープンソース実装を比較した記録。
AirPlay プロトコル／FairPlay ハンドシェイクは自作しない方針。

## 採用: UxPlay（FDH2/UxPlay）

- 概要: AirPlay ミラー＋オーディオ受信サーバー。Apple TV のように
  振る舞い、iPhone / iPad / Mac の画面ミラーリング（映像＋音声）を
  ホスト側で表示する。
- ライセンス: **GPLv3**（再配布可。ただし配布時はソース公開など
  GPL の条件が全体にかかる）
- Windows: 公式にサポートあり。**MSYS2 + MinGW-64** でビルドする
  方式で、Windows 10 / 11（64bit）での動作実績が README にある。
  通常のインストーラ形式ではないのが難点。
- 映像: H.264 を GStreamer プラグインでデコード（GPU ハードウェア
  デコードがあれば使用、無ければソフトウェア）。H.265 も実験的に対応。
- 音声: AAC / ALAC 系を GStreamer 経由で再生。
- 遅延: GStreamer パイプライン次第で調整可能（`-vsync no` 等）。
  実機での遅延実測は未実施。
- 備考: RPiPlay の後継的な位置づけで、現在も活発に更新されている
  （調査時点で v1.73〜1.74 系）。これが採用理由として一番大きい。

## 不採用: RPiPlay（FD-/RPiPlay）

- ライセンス: GPLv3
- Raspberry Pi 向けに最適化（OpenMAX 等）で、Windows 移植は
  別プロジェクト（WinAirPlay 等）が非公式に試みた段階。
  本家の更新も止まり気味。Windows の土台にはしない。

## 不採用: Shairport Sync

- 音声専用（ミラーリング映像なし）。今回の目的に合わない。

## 参考にした新しめの Windows ネイティブ実装

- AirPlay-Windows（moieric11、GPLv3、UxPlay ベース）や
  AirBridge（Rust、GPLv3）など、Windows ネイティブな実装も
  見つかったが、いずれも新しく実績が浅い。v0.1 の土台は
  実績のある UxPlay に寄せ、必要なら後で比較する。

## GStreamer

- ライセンス: LGPL-2.1 以降（コアと多くのプラグイン）。
  プラグインごとにライセンスが異なる場合があるので、
  配布形態を決める段階で再確認すること。
