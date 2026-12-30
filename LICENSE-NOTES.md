# ライセンスメモ

このプロジェクト自体は試作（v0.1）で、まだ配布はしていない。
配布する段階になったら、以下を守る必要がある。

| もの | ライセンス | 扱い |
|---|---|---|
| UxPlay (FDH2/UxPlay) | GPLv3 | 土台として利用。**FuwaMirror を配布する場合、全体を GPLv3 条件（ソースコード公開など）に従わせる必要がある** |
| RPiPlay 由来のコード（UxPlay 内に含まれる） | GPLv3 | UxPlay 側の表示に従う |
| playfair（FairPlay ハンドシェイク、UxPlay/RPiPlay 内） | GPLv3 | 同上。FairPlay の法的な位置づけは各プロジェクトの README にも注記がある |
| GStreamer 本体・プラグイン | LGPL-2.1 以降（プラグインにより異なる） | 動的リンクでの利用が前提。プラグイン単位で要再確認 |
| OpenCV (opencv-python-headless) | Apache 2.0 | モザイクモジュールで利用 |
| NumPy | BSD 3-Clause | モザイクモジュールで利用 |
| このリポジトリの独自コード（mosaic/ など） | 未定（配布時に決める） | UxPlay と組み合わせて配布する場合は GPLv3 互換にするのが安全 |

注意:
- このプロジェクトは Apple とは無関係の非公式実装であり、
  AirPlay / iPhone は Apple Inc. の商標。
- DRM で保護されたコンテンツの再生は目的にも範囲にも含めない。
