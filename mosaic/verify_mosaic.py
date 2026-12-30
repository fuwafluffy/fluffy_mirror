#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
モザイクモジュールの検証スクリプト。

合成動画のフレームをメモリ上で直接 MosaicProcessor に通し
（動画コーデックのノイズを避けるため）、次を確認する:

  1. mosaic ON : バナー滞在中のフレームで、バナー領域は元と大きく
                 異なる（＝モザイクがかかっている）こと。
  2. mosaic ON : バナー領域の外（画面下部）は元と完全一致すること。
  3. mosaic ON : バナーが出ていない時刻では全体が元と一致すること。
  4. mosaic OFF: バナー滞在中でも全体が元と完全一致すること。
  5. mosaic ALWAYS: バナー無しでも上部固定領域にモザイクがかかり、
                 下部は一致すること。
  6. 遅延バッファ: ON の出力フレーム数は入力と同数で、出力は
                 約300ms分遅れて出てくること（先頭フレームの時刻差で確認）。

さらに証拠として、ON/OFF の代表フレームを PNG で tests/ に保存する。

使い方:
  python verify_mosaic.py            # tests/ に証拠画像も出す
終了コード: 全て合格なら 0、失敗があれば 1。
"""

import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuwa_mosaic import MosaicProcessor, pixelate  # noqa: E402
from make_synthetic import draw_frame, FPS, W, H, BANNER_X, BANNER_Y, BANNER_W, BANNER_H  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
EVIDENCE = os.path.join(HERE, "tests")
os.makedirs(EVIDENCE, exist_ok=True)

BANNER_ROI = (slice(BANNER_Y, BANNER_Y + BANNER_H), slice(BANNER_X, BANNER_X + BANNER_W))
LOWER_ROI = (slice(280, 360), slice(0, W))   # バナーと無関係な下部
TOTAL = FPS * 5
AT_BANNER = int(2.0 * FPS)                   # バナー滞在中 (t=2.0s)
AT_CLEAR = int(0.5 * FPS)                    # バナー無し (t=0.5s)

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def run_processor(mode):
    proc = MosaicProcessor(W, H, fps=FPS, mode=mode, delay_ms=300)
    outputs = {}   # 入力フレーム番号 -> 出力フレーム
    first_out_at = None
    for idx in range(TOTAL):
        out = proc.process(draw_frame(idx / FPS, idx))
        if out is not None:
            if first_out_at is None:
                first_out_at = idx
            # 遅延分だけ前の入力フレームが出力される
            outputs[idx - proc.delay_frames if mode == "on" else idx] = out
    for j, out in enumerate(proc.flush()):
        src_idx = TOTAL - proc.delay_frames + j if mode == "on" else TOTAL + j
        outputs[src_idx] = out
    return outputs, first_out_at, proc.delay_frames


def main():
    originals = {idx: draw_frame(idx / FPS, idx) for idx in (AT_BANNER, AT_CLEAR)}

    # --- ON -------------------------------------------------------------
    on, first_out_at, delay = run_processor("on")
    check("ON: 出力フレーム数が入力と同数", len(on) == TOTAL,
          f"(in={TOTAL}, out={len(on)})")
    check("ON: 遅延バッファが効いている (約300ms)",
          delay == int(round(FPS * 0.300)) and first_out_at == delay,
          f"(delay_frames={delay}, first_output_input_idx={first_out_at})")

    out_banner = on[AT_BANNER]
    orig_banner = originals[AT_BANNER]
    diff_banner = float(np.abs(
        out_banner[BANNER_ROI].astype(int) - orig_banner[BANNER_ROI].astype(int)
    ).mean())
    check("ON: バナー領域が元と大きく異なる（モザイクあり）",
          diff_banner > 5.0, f"(mean|diff|={diff_banner:.2f})")
    lower_same = np.array_equal(out_banner[LOWER_ROI], orig_banner[LOWER_ROI])
    check("ON: バナー領域外（下部）は元と完全一致", lower_same)

    out_clear = on[AT_CLEAR]
    check("ON: バナー無しの時刻は全体が元と一致",
          np.array_equal(out_clear, originals[AT_CLEAR]))

    # --- OFF ------------------------------------------------------------
    off, _, _ = run_processor("off")
    check("OFF: バナー滞在中でも全体が元と完全一致",
          np.array_equal(off[AT_BANNER], originals[AT_BANNER]))

    # --- ALWAYS ---------------------------------------------------------
    alw, _, _ = run_processor("always")
    out_alw = alw[AT_CLEAR]
    # 上部は平らなグラデーションで平均差分が小さく出るため、
    # 「固定領域に pixelate がそのまま適用されているか」で判定する
    expected = pixelate(originals[AT_CLEAR].copy(), (0, 0, W, int(H * 0.16)))
    top_same_as_pixelated = np.array_equal(out_alw[0:int(H * 0.16), :],
                                           expected[0:int(H * 0.16), :])
    top_differs = not np.array_equal(out_alw[0:int(H * 0.16), :],
                                     originals[AT_CLEAR][0:int(H * 0.16), :])
    check("ALWAYS: バナー無しでも上部固定領域にモザイク",
          top_same_as_pixelated and top_differs)
    check("ALWAYS: 下部は元と完全一致",
          np.array_equal(out_alw[LOWER_ROI], originals[AT_CLEAR][LOWER_ROI]))

    # --- 証拠画像 -------------------------------------------------------
    cv2.imwrite(os.path.join(EVIDENCE, "frame_t2.0_original.png"), orig_banner)
    cv2.imwrite(os.path.join(EVIDENCE, "frame_t2.0_mosaic_on.png"), out_banner)
    cv2.imwrite(os.path.join(EVIDENCE, "frame_t2.0_mosaic_off.png"), off[AT_BANNER])
    cv2.imwrite(os.path.join(EVIDENCE, "frame_t0.5_mosaic_always.png"), out_alw)
    print(f"evidence frames -> {EVIDENCE}")

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
