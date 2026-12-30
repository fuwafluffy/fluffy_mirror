#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
検証用の合成テスト動画を作る。

内容（640x360, 30fps, 5秒）:
  - 背景: 上部は空色のグラデーション（ゆっくり流れる薄い雲つき）、
          下部は動くボールとスクロールする帯のある「ゲームっぽい画面」。
  - 1.0秒〜3.5秒: 上部に iOS 通知風バナー（明るいグレーの角丸矩形＋
    アイコン＋テキスト風の線）がスライドインして滞在し、スライドアウトする。

使い方:
  python make_synthetic.py synthetic.mp4
"""

import sys

import cv2
import numpy as np

W, H, FPS, SECONDS = 640, 360, 30, 5
BANNER_W, BANNER_H = 576, 56          # x: 32..608, 最終 y: 12
BANNER_X = (W - BANNER_W) // 2
BANNER_Y = 12
IN_START, IN_END = 1.0, 1.3           # スライドイン区間
OUT_START, OUT_END = 3.5, 3.8         # スライドアウト区間


def banner_top(t):
    """時刻 t におけるバナーの上端 y。画面外は -BANNER_H。"""
    if t < IN_START:
        return -BANNER_H - 4
    if t < IN_END:
        p = (t - IN_START) / (IN_END - IN_START)
        return int(-BANNER_H - 4 + (BANNER_Y + BANNER_H + 4) * p)
    if t < OUT_START:
        return BANNER_Y
    if t < OUT_END:
        p = (t - OUT_START) / (OUT_END - OUT_START)
        return int(BANNER_Y - (BANNER_Y + BANNER_H + 4) * p)
    return -BANNER_H - 4


def draw_frame(t, idx):
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    # 上部: 空色グラデーション
    for y in range(0, 150):
        frame[y, :] = (200 - y // 3, 160 - y // 5, 110)
    # 薄い雲（ゆっくり移動、低コントラスト）
    cx = int((idx * 1.5) % (W + 160)) - 80
    cv2.ellipse(frame, (cx, 55), (60, 14), 0, 0, 360, (205, 175, 125), -1)
    # 下部: 地面
    frame[150:, :] = (70, 120, 70)
    # スクロールする帯
    off = (idx * 4) % 80
    for x in range(-80 + off, W, 80):
        cv2.rectangle(frame, (x, 300), (x + 40, 360), (60, 100, 60), -1)
    # 跳ねるボール
    bx = int(90 + 60 * np.sin(t * 2.0))
    by = int(250 - abs(np.sin(t * 3.0)) * 60)
    cv2.circle(frame, (bx, by), 18, (40, 40, 220), -1)
    # スコア風テキスト
    cv2.putText(frame, "SCORE 012340", (16, 335),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # 通知バナー
    top = banner_top(t)
    if top > -BANNER_H:
        y1 = max(0, top)
        y2 = min(H, top + BANNER_H)
        if y2 > y1:
            cv2.rectangle(frame, (BANNER_X, y1), (BANNER_X + BANNER_W, y2),
                          (235, 235, 235), -1)
            if top >= 0:
                # アイコン
                cv2.rectangle(frame, (BANNER_X + 14, top + 10),
                              (BANNER_X + 50, top + 46), (90, 190, 90), -1)
                # テキスト風の線（太字＝タイトル、細字＝本文）
                cv2.rectangle(frame, (BANNER_X + 64, top + 12),
                              (BANNER_X + 240, top + 24), (60, 60, 60), -1)
                cv2.rectangle(frame, (BANNER_X + 64, top + 32),
                              (BANNER_X + 470, top + 41), (130, 130, 130), -1)
    return frame


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "synthetic.mp4"
    writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    if not writer.isOpened():
        raise RuntimeError(f"cannot open output: {out}")
    for idx in range(FPS * SECONDS):
        writer.write(draw_frame(idx / FPS, idx))
    writer.release()
    print(f"wrote {out} ({W}x{H}, {FPS}fps, {SECONDS}s)")


if __name__ == "__main__":
    main()
