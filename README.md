# FuwaMirror（ふわミラー）v0.1 試作

Windows パソコンを AirPlay の受け側にして、iPhone の画面を
パソコンに映すための試作プロジェクトだよ。
X で見た「AI に iPhone ミラーリングアプリを作らせた」投稿と
同じ仕組みを目指して作り始めたもの。

## できること（目標仕様）

- iPhone のコントロールセンター →「画面ミラーリング」で
  このパソコン（FuwaMirror）を選ぶと、映像と音声がパソコンに出る
- 映像ウィンドウをダブルクリックで全画面⇔通常表示の切り替え
  （これは土台の UxPlay 側の表示機能に依存する。下の「現状」参照）
- 右下の小さなステータス表示で接続状態を確認
  （v0.1 では起動したコンソール画面がステータス表示の代わり）
- **通知モザイク機能（このプロジェクト独自の追加分）**
  - iPhone の通知バナーが画面上部に出たら、その部分だけを
    自動でモザイクにして、消えたら元に戻す
  - ON / OFF の切り替えができる（あとから「上部常時モザイク」も選べる）
  - 最初の1フレームが映ってしまうのを防ぐため、モザイク ON の
    ときは表示を約300ms遅らせる仕組みを入れてある

## 現状（正直なところ）

- **AirPlay 受信の土台**には、実績のあるオープンソース
  **UxPlay**（FDH2/UxPlay、GPLv3）を使う設計にした。
  AirPlay の通信や FairPlay ハンドシェイクをゼロから作るのは
  現実的じゃないので、そこは既存の実装に乗る。
- **通知モザイク**は Python + OpenCV のモジュールとして
  実装済みで、合成テスト動画での動作検証まで終わっている
  （下の「検証結果」参照）。
- **ただし、AirPlay ミラーリング全体の実機確認はまだできていない。**
  この開発環境（Linux の仮想マシン）には Windows パソコンも
  iPhone も同じ Wi-Fi にいないため、ここでは Windows 用 .exe の
  ビルドも、iPhone との接続確認もできない。
  **実際に動くかどうかは、ふわっちの Windows パソコンで
  ビルドして試す段階で初めて分かる。** 分からないことを
  「できた」とは言わない方針で進めているよ。
- UxPlay 本体とモザイクモジュールの接続（UxPlay の映像出力を
  GStreamer パイプライン経由でモザイク処理に通す配線）は
  設計メモまでで、実装は次の段階（v0.2 予定）。
  v0.1 のモザイクは「動画ファイル／ライブ入力に対しての
  単体モジュール」として動く状態。

## 既知の制限

- **Netflix など DRM（著作権保護）つき動画は黒画面になることがある。**
  これは AirPlay ミラーリング自体の仕様で、このアプリの不具合ではない。
- 通知モザイクの検知は映像の画像解析なので、本物の iPhone 通知での
  検知精度は未検証。ゲームの演出などバナーに似た表示を
  誤ってモザイクする可能性もある。検知領域は実際のバナーより
  少し大きめになることがある（合成テストでもそうなった）。
- モザイクをかけても、通知アイコンの「色味」までは消えない。
  文字などの中身は読めなくなる。
- モザイク ON のときは約300msぶん映像が遅れる。
- 同じ Wi-Fi（ローカルネットワーク）に iPhone とパソコンが
  両方つながっていることが前提。会社のネットワークなど、
  機器同士の通信が遮断される環境では見つからないことがある。
- Windows ファイアウォールの許可ダイアログが出たら許可が必要。

## Windows でのビルド手順（UxPlay 本体）

前提: Windows 10 / 11（64bit）、iPhone と同じ Wi-Fi。

1. **MSYS2 をインストール**する（https://www.msys2.org/）。
2. 「MSYS2 MinGW x64」のターミナルを開いて、依存パッケージを入れる:

   ```bash
   pacman -Syu
   pacman -S git mingw-w64-x86_64-gcc mingw-w64-x86_64-cmake \
             mingw-w64-x86_64-ninja mingw-w64-x86_64-pkgconf \
             mingw-w64-x86_64-openssl mingw-w64-x86_64-libplist \
             mingw-w64-x86_64-gstreamer \
             mingw-w64-x86_64-gst-plugins-base \
             mingw-w64-x86_64-gst-plugins-good \
             mingw-w64-x86_64-gst-plugins-bad \
             mingw-w64-x86_64-gst-libav
   ```

3. このフォルダでビルドスクリプトを実行する:

   ```bash
   bash scripts/build_windows_msys2.sh
   ```

   中で UxPlay のソースを取得してビルドし、
   `build-uxplay/uxplay.exe` ができる。

4. 起動する:

   ```bash
   scripts/run_fuwamirror.bat
   ```

   （中身は `uxplay.exe -n FuwaMirror -vsync no` 相当。
   `-n FuwaMirror` が iPhone 側に表示される名前になる）

5. iPhone のコントロールセンター →「画面ミラーリング」→
   **FuwaMirror** を選ぶ。映像が出れば成功。

うまくいかないとき:
- iPhone 側に FuwaMirror が出てこない → 同じ Wi-Fi か、
  ファイアウォール許可、ルーターの「端末間通信を遮断」設定を確認。
- 映像が出ない・真っ黒 → GStreamer プラグイン不足のことが多い。
  手順2のパッケージを入れ直してみる。

## 通知モザイクモジュール（単体で試せる）

Python 3 と OpenCV があれば、どの OS でも単体で試せる。

```bash
cd mosaic
python -m venv .venv && .venv/Scripts/activate   # Windows の場合
pip install -r requirements.txt

# 合成テスト動画を作って、モザイクをかけてみる
python make_synthetic.py sample.mp4
python fuwa_mosaic.py sample.mp4 sample_mosaic.mp4 --mosaic on

# 自動検証（8項目）
python verify_mosaic.py
```

- `--mosaic on` : バナー検知でモザイク（+約300ms遅延バッファ）
- `--mosaic always` : 画面上部16%に常時モザイク
- `--mosaic off` : 素通し
- ライブ表示: `python fuwa_mosaic.py --live 0 --mosaic on`
  （キー `m` でモード切替、`q` で終了）

## 検証結果（2026-12-30、この開発環境で実施）

合成テスト動画（640x360 / 30fps / 5秒、動く背景＋上部に
スライドインする通知風バナー）で `verify_mosaic.py` を実行:

- **8/8 項目パス**
  - ON: バナー領域は元と大きく変化（モザイク適用、平均差分 27.85）
  - ON: バナー領域の外（画面下部）は元と完全一致
  - ON: バナーが無い時刻は全体が元と完全一致
  - ON: 出力フレーム数＝入力フレーム数（150）、遅延は 9 フレーム
    ＝約300ms で効いている
  - OFF: バナー滞在中でも全体が元と完全一致（素通し）
  - ALWAYS: バナー無しでも上部固定領域にモザイク、下部は一致
- 証拠フレーム画像と出力動画は `mosaic/tests/` にある
  （`frame_t2.0_mosaic_on.png` など）。
- 目視でも、ON のフレームではバナーの文字部分が読めなくなって
  いることを確認した（アイコンの色味は残る）。

**未検証のまま残っているもの:**
- Windows での UxPlay ビルド（.exe 化）
- iPhone 実機との AirPlay 接続（映像・音声・遅延）
- 本物の iPhone 通知バナーに対するモザイク検知の精度
- UxPlay の映像出力とモザイクモジュールの接続（GStreamer 配線）

## フォルダ構成

```
airplay-mirror/
  README.md                  このファイル
  LICENSE-NOTES.md           使っているOSSのライセンス整理
  THIRD_PARTY.md             土台に選んだ UxPlay 等の調査メモ
  scripts/
    build_windows_msys2.sh   Windows(MSYS2)でUxPlayをビルドする
    run_fuwamirror.bat       起動用バッチ（名前 FuwaMirror で起動）
  mosaic/
    fuwa_mosaic.py           通知モザイク本体（検知+モザイク+遅延バッファ）
    make_synthetic.py        検証用 合成テスト動画ジェネレータ
    verify_mosaic.py         自動検証スクリプト（8項目）
    requirements.txt
    tests/                   証拠フレーム・出力動画
```

## 次の一手（ふわっち側）

0. **自分でビルドしたくない場合は `PREBUILT.md` の方法**:
   GitHub Actions（無料）に自動ビルドさせて、出来上がった
   ZIP をダウンロードして解凍 → バッチをダブルクリック、
   という形も用意した（要 GitHub アカウント）。
1. Windows パソコンで MSYS2 を入れて、上記の手順でビルドしてみる
   （詰まったら、エラーの画面をそのまま見せてくれれば一緒に直す）
2. ビルドできたら iPhone から FuwaMirror に接続してみる
3. 映像が出たら、次の段階でモザイクモジュールの接続に進む
