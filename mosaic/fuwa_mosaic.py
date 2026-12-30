#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FuwaMirror 通知モザイクモジュール (v0.1 prototype)

AirPlayミラーリングの映像は「画面全体の映像」として届くため、
iPhoneの通知だけを別情報として受け取ることはできない。
このモジュールは映像フレームを画像として解析し、画面上部に
スライドインしてくる iOS 通知バナーらしい領域を検知して、
その領域だけにモザイク（ピクセレーション）をかける。

モード:
  on     : バナーを検知したときだけ、その領域にモザイクをかける。
           表示を約300ms遅らせるバッファを使い、検知より前に
           バナーの最初のフレームが表示されてしまう「漏れ」を防ぐ。
  always : 画面上部の固定領域（既定では上から16%）に常時モザイク。
  off    : 何もしない（素通し）。

使い方（ファイル処理）:
  python fuwa_mosaic.py input.mp4 output.mp4 --mosaic on
  python fuwa_mosaic.py input.mp4 output.mp4 --mosaic off
  python fuwa_mosaic.py input.mp4 output.mp4 --mosaic always

使い方（カメラ/画面プレビュー等のライブ表示）:
  python fuwa_mosaic.py --live 0 --mosaic on
  キー操作: [m] モード切替 on -> always -> off, [q] 終了

制限（正直なところ）:
  - 検知は画像ベースのヒューリスティクスなので、実機の本物の通知での
    検知精度は未検証。ゲーム側の演出など、バナーに似た表示を
    誤検知する可能性はある。
  - バッファ分の遅延（既定300ms）が映像表示に加わる。
"""

import argparse
import sys
from collections import deque

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# バナー検知
# ---------------------------------------------------------------------------
class BannerDetector:
    """画面上部に現れる横長のバナー領域を、背景差分で検知する。

    考え方:
      - 画面上部30%を監視領域にする。
      - バナーが写っていないときの監視領域を「背景モデル」として保持する。
      - 背景と大きく違う横長の塊（幅が画面の50%以上、高さが画面の
        3〜22%、上端が画面上端付近）が現れたらバナーとみなす。
      - 一度検知したら、その領域が背景に戻るまで検知状態を維持する。
    """

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.roi_h = int(height * 0.30)          # 監視領域の高さ
        self.bg = None                            # 背景モデル (float32, gray)
        self.active_bbox = None                   # (x, y, w, h) or None
        self._miss_frames = 0
        self._release_after = 5                   # 背景に戻って5フレームで解除

    # -- 内部 ------------------------------------------------------------
    def _prep(self, frame_gray):
        roi = frame_gray[: self.roi_h, :]
        return cv2.GaussianBlur(roi, (5, 5), 0)

    def _largest_banner_candidate(self, diff_mask):
        contours, _ = cv2.findContours(
            diff_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        best = None
        best_area = 0
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            area = cv2.contourArea(cnt)
            if area < best_area:
                continue
            # バナーらしさの条件
            if w < 0.50 * self.w:                 # 横長で幅広い
                continue
            if not (0.03 * self.h <= h <= 0.24 * self.h):
                continue
            if y > 0.05 * self.h:                 # 上端付近から始まる
                continue
            if area < 0.45 * w * h:               # 塊として詰まっている
                continue
            best = (x, y, w, h)
            best_area = area
        return best

    # -- 公開 ------------------------------------------------------------
    def update(self, frame_bgr):
        """フレームを1枚解析し、現在のバナー領域 (x, y, w, h) か None を返す。"""
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        roi = self._prep(gray)

        if self.bg is None:
            self.bg = roi.astype(np.float32)
            return None

        diff = cv2.absdiff(roi, cv2.convertScaleAbs(self.bg))
        _, mask = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        candidate = self._largest_banner_candidate(mask)

        if candidate is not None:
            if self.active_bbox is None:
                self.active_bbox = candidate
            else:
                # 既存の検知領域との和集合で安定させる（バラつき防止）
                x1 = min(self.active_bbox[0], candidate[0])
                y1 = min(self.active_bbox[1], candidate[1])
                x2 = max(
                    self.active_bbox[0] + self.active_bbox[2],
                    candidate[0] + candidate[2],
                )
                y2 = max(
                    self.active_bbox[1] + self.active_bbox[3],
                    candidate[1] + candidate[3],
                )
                self.active_bbox = (x1, y1, x2 - x1, y2 - y1)
            self._miss_frames = 0
        elif self.active_bbox is not None:
            # 検知領域の中が背景に戻ったか確認する
            x, y, w, h = self.active_bbox
            region_diff = diff[y : y + h, x : x + w]
            if region_diff.size and float(region_diff.mean()) < 8.0:
                self._miss_frames += 1
                if self._miss_frames >= self._release_after:
                    self.active_bbox = None
                    self._miss_frames = 0
            else:
                self._miss_frames = 0

        # バナーが無いときだけ背景モデルをゆっくり追随させる
        if self.active_bbox is None:
            cv2.accumulateWeighted(roi, self.bg, 0.02)

        if self.active_bbox is None:
            return None
        # 少しだけ余白を付けて返す
        x, y, w, h = self.active_bbox
        pad = 6
        x = max(0, x - pad)
        y = max(0, y - pad)
        w = min(self.w - x, w + 2 * pad)
        h = min(self.roi_h - y, h + 2 * pad)
        return (x, y, w, h)


# ---------------------------------------------------------------------------
# モザイク適用
# ---------------------------------------------------------------------------
def pixelate(frame, bbox, block=None):
    """bbox 領域だけをピクセレーション（モザイク）する。フレームは書き換えられる。

    block=None のときは領域の高さの約1/3をブロックサイズにする
    （縦3セル程度まで潰すので、文字のような細かい内容は読めなくなる）。
    """
    x, y, w, h = bbox
    if w <= 0 or h <= 0:
        return frame
    if block is None:
        block = max(10, h // 3)
    roi = frame[y : y + h, x : x + w]
    small_w = max(1, w // block)
    small_h = max(1, h // block)
    small = cv2.resize(roi, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
    frame[y : y + h, x : x + w] = cv2.resize(
        small, (w, h), interpolation=cv2.INTER_NEAREST
    )
    return frame


# ---------------------------------------------------------------------------
# プロセッサ（検知 + 遅延バッファ + モード切替）
# ---------------------------------------------------------------------------
class MosaicProcessor:
    """フレームを1枚ずつ受け取り、モザイク処理後のフレームを返す。

    mode='on' のときは delay_ms 分のフレームをバッファに溜めてから
    出力する。これにより「バナーが到着した瞬間には検知が完了して
    いて、表示される頃にはモザイクが間に合う」状態を作る。
    process() はバッファが溜まるまで None を返すことがある。
    入力終了時は flush() で残りを全て取り出す。
    """

    MODES = ("on", "always", "off")

    def __init__(self, width, height, fps=30.0, mode="on", delay_ms=300,
                 always_fraction=0.16, block=None):
        if mode not in self.MODES:
            raise ValueError(f"unknown mode: {mode}")
        self.w = width
        self.h = height
        self.fps = fps if fps and fps > 0 else 30.0
        self.mode = mode
        self.delay_frames = int(round(self.fps * delay_ms / 1000.0)) \
            if mode == "on" else 0
        self.always_fraction = always_fraction
        self.block = block
        self.detector = BannerDetector(width, height)
        self._buffer = deque()  # (frame, bbox_at_arrival)

    def set_mode(self, mode):
        if mode not in self.MODES:
            raise ValueError(f"unknown mode: {mode}")
        self.mode = mode
        # モード変更時はバッファと検知状態をリセットして素直に振る舞う
        self._buffer.clear()
        self.detector = BannerDetector(self.w, self.h)
        self.delay_frames = int(round(self.fps * 0.300)) if mode == "on" else 0

    def cycle_mode(self):
        order = ["on", "always", "off"]
        self.set_mode(order[(order.index(self.mode) + 1) % len(order)])
        return self.mode

    def _apply(self, frame, bbox):
        out = frame.copy()
        if self.mode == "off":
            return out
        if self.mode == "always":
            ah = int(self.h * self.always_fraction)
            return pixelate(out, (0, 0, self.w, ah), self.block)
        # mode == 'on'
        if bbox is not None:
            return pixelate(out, bbox, self.block)
        return out

    def process(self, frame):
        bbox = self.detector.update(frame) if self.mode == "on" else None
        self._buffer.append((frame, bbox))
        if len(self._buffer) > self.delay_frames:
            old_frame, old_bbox = self._buffer.popleft()
            return self._apply(old_frame, old_bbox)
        return None

    def flush(self):
        results = []
        while self._buffer:
            frame, bbox = self._buffer.popleft()
            results.append(self._apply(frame, bbox))
        return results


# ---------------------------------------------------------------------------
# ファイル処理 / ライブ表示
# ---------------------------------------------------------------------------
def process_file(input_path, output_path, mode="on", delay_ms=300):
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError(f"cannot open input: {input_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    writer = cv2.VideoWriter(
        output_path,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        raise RuntimeError(f"cannot open output: {output_path}")

    proc = MosaicProcessor(width, height, fps=fps, mode=mode, delay_ms=delay_ms)
    written = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        out = proc.process(frame)
        if out is not None:
            writer.write(out)
            written += 1
    for out in proc.flush():
        writer.write(out)
        written += 1
    cap.release()
    writer.release()
    return written


def run_live(source, mode="on", delay_ms=300):
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"cannot open source: {source}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    proc = MosaicProcessor(width, height, fps=fps, mode=mode, delay_ms=delay_ms)
    print("[m] モード切替 (on -> always -> off) / [q] 終了")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        out = proc.process(frame)
        if out is None:
            continue
        label = f"FuwaMirror mosaic: {proc.mode}"
        cv2.putText(out, label, (10, height - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow("FuwaMirror - mosaic preview", out)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("m"):
            print("mode ->", proc.cycle_mode())
    cap.release()
    cv2.destroyAllWindows()


def main(argv=None):
    ap = argparse.ArgumentParser(description="FuwaMirror notification mosaic")
    ap.add_argument("input", nargs="?", help="入力動画ファイル")
    ap.add_argument("output", nargs="?", help="出力動画ファイル")
    ap.add_argument("--mosaic", choices=["on", "off", "always"], default="on",
                    help="モザイクモード (既定: on)")
    ap.add_argument("--delay-ms", type=int, default=300,
                    help="on モードの表示遅延バッファ (既定: 300ms)")
    ap.add_argument("--live", metavar="SOURCE",
                    help="ライブ表示する入力 (カメラ番号など)")
    args = ap.parse_args(argv)

    if args.live is not None:
        src = int(args.live) if args.live.isdigit() else args.live
        run_live(src, mode=args.mosaic, delay_ms=args.delay_ms)
        return 0
    if not args.input or not args.output:
        ap.error("input と output を指定してください（または --live）")
    n = process_file(args.input, args.output,
                     mode=args.mosaic, delay_ms=args.delay_ms)
    print(f"wrote {n} frames -> {args.output} (mode={args.mosaic})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
