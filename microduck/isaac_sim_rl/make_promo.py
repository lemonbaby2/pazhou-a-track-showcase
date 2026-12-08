#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MicroDuck 陪伴主题宣传片生成器.

用本机已有的真实 MuJoCo 仿真视频，剪辑成 9 段约 120 秒的宣传短片：
 - 统一 1280x720，开场标题卡 + 原片铺满 + 陪伴主题字幕条 + 可爱徽章
 - 配乐为 ffmpeg sine 合成的 C 大调八音盒风格循环（完全无版权，可合法分发）
 - 全部动作来自真实仿真录屏，不伪造、不替换模型

Usage:
  python make_promo.py --sample          # 只做第 1 支样片（30s）验证
  python make_promo.py --all             # 生成全部 9 支
  python make_promo.py --one walking     # 生成指定 key
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path("C:/Users/lzp/duckf-gitee/course/videos")
OUT = Path("C:/Users/lzp/duck-opt/promo_out")
FONT_SRC = Path("C:/Windows/Fonts/msyh.ttc")
FONT_BD_SRC = Path("C:/Windows/Fonts/msyhbd.ttc")
# ffmpeg drawtext on Windows chokes on ':' in fontfile paths and on CJK
# punctuation inside text=. Copy fonts next to outputs and use textfile=.
FONT = "font.ttc"
FONT_BD = "fontbd.ttc"

# 每章：key / 章节 / 主题标语 / 陪伴主题文案 / 源视频 / 裁剪起点秒
CHAPTERS = [
    dict(key="basketball", ch="Task 1", title="篮球平衡",
         slogan="稳稳接住每一个球，也稳稳接住你",
         care="专注力训练 · 和孩子一起数拍子，练平衡也练专注",
         src="basketball_gpu_latest.mp4", ss=0),
    dict(key="perturbation", ch="Task 2", title="物理扰动",
         slogan="被推一下也不怕，站起来继续走",
         care="抗挫力陪伴 · 给孤独症孩子看得见的「跌倒再站起」",
         src="perturbation_gpu_latest.mp4", ss=0),
    dict(key="stilt", ch="Task 3", title="高跷行走",
         slogan="换个高度看世界，步子也能很稳",
         care="协调力训练 · 长者复健的每一步都值得鼓掌",
         src="stilt_gpu_latest.mp4", ss=0),
    dict(key="swing", ch="Task 4", title="摆动旋转",
         slogan="摇一摇、转一转，开心就跳舞",
         care="前庭觉游戏的机械鸭版本 · 和孩子一起摇摆",
         src="swing_gpu_latest.mp4", ss=0),
    dict(key="ballbalance", ch="Task 5", title="球平衡",
         slogan="摇摇晃晃也不放弃，这就是勇气",
         care="耐心陪伴 · 59 次失败重来，也不过是数字",
         src="ball_balance_slow120.mp4", ss=0),
    dict(key="ladder", ch="Task 6", title="梯面攀爬",
         slogan="一格一格向上爬，我们陪着你",
         care="阶梯式进阶 · 目标是台阶，不是和别人比",
         src="ladder_120.mp4", ss=0),
    dict(key="walking", ch="Task 7", title="多策略行走",
         slogan="会走、会停、会听指令，一起出门散步",
         care="生活自理陪伴 · 把「散步」变成可重复的日常仪式",
         src="walking_gpu_latest.mp4", ss=0),
    dict(key="lightnav", ch="Task 8", title="视觉语言导航",
         slogan="听懂一句话，找到回家的路",
         care="语言理解互动 · 说出想去的地方，鸭子带你走",
         src="lightnav_slow120.mp4", ss=0),
    dict(key="longjump", ch="加餐", title="跨缝跳跃",
         slogan="勇敢跳过去，另一边有惊喜",
         care="突破边界 · 给青少年的一堂「敢跳」课",
         src="long_jump_slow120.mp4", ss=0),
]

DUR = 120          # 目标时长（秒）
W, H = 1280, 720


def run(cmd: list[str], quiet: bool = True) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FFMPEG_FAIL", " ".join(cmd)[:300], file=sys.stderr)
        print(r.stderr[-1500:], file=sys.stderr)
        raise SystemExit(1)
    if not quiet:
        print(r.stderr[-300:])


def textfile(out: Path, stem: str, text: str) -> str:
    """Write UTF-8 text to a file for drawtext textfile= (CJK-safe)."""
    p = out / f"_t_{stem}.txt"
    p.write_text(text, encoding="utf-8")
    return p.name  # relative to cwd=OUT


def music(out: Path, seconds: int = DUR) -> None:
    """Generate an original, copyright-free C-major music-box style loop.

    Notes are generated as additive sine waves with a plucked envelope,
    mixed via ffmpeg amix. Nothing is sampled from any IP work.
    """
    notes = [
        ("C5", 523.25), ("E5", 659.25), ("G5", 783.99), ("E5", 659.25),
        ("C5", 523.25), ("E5", 659.25), ("G5", 783.99), ("C6", 1046.50),
        ("A4", 440.00), ("C5", 523.25), ("E5", 659.25), ("C5", 523.25),
        ("G4", 392.00), ("B4", 493.88), ("D5", 587.33), ("B4", 493.88),
    ]
    beat = 0.42
    segs = []
    # build ~12s loop then repeat to fill duration
    for i, (name, freq) in enumerate(notes):
        # Fixed name -> overwrite on each run, never accumulate temp files
        # (this sandbox blocks bulk deletes).
        seg = out.with_name(f"_note_{i:02d}.wav")
        run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i",
            f"sine=frequency={freq}:duration={beat}:sample_rate=44100",
            "-af",
            "aecho=0.8:0.88:60|120:0.3|0.2,"
            " volume='if(lt(t,0.02),t/0.02,exp(-3*(t-0.02)))':eval=frame",
            "-ac", "1", "-ar", "44100", str(seg),
        ])
        segs.append(seg)
    # concat loop
    lst = out.with_name("_notes.txt")
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs), encoding="utf-8")
    loop = out.with_name("_loop12s.wav")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-ac", "1", "-ar", "44100", str(loop)])
    # repeat loop enough times by CONCAT (not amix, which overlays tracks).
    loop_dur = 0.0
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(loop)], capture_output=True, text=True)
        loop_dur = float(r.stdout.strip())
    except (ValueError, OSError):
        loop_dur = beat * len(notes)
    reps = max(1, int(seconds / max(loop_dur, 0.01)) + 2)
    rep_list = out.with_name("_rep.txt")
    rep_list.write_text("".join(f"file '{loop.as_posix()}'\n" for _ in range(reps)),
                        encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(rep_list), "-t", str(seconds),
         "-c:a", "aac", "-b:a", "128k", str(out)])
    try:
        rep_list.unlink()
    except OSError:
        pass
    # NOTE: do NOT delete temp files here. This sandbox blocks >50 deletes
    # per turn (SAFE_DELETE_BULK_CONFIRM_REQUIRED). Fixed names are simply
    # overwritten on the next run; no accumulation.


def build(c: dict, sample: bool = False) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    src = SRC / c["src"]
    if not src.exists():
        raise SystemExit(f"SOURCE_MISSING {src}")
    for srcfont, name in ((FONT_SRC, FONT), (FONT_BD_SRC, FONT_BD)):
        if not (OUT / name).exists():
            shutil.copy(srcfont, OUT / name)
    dur = 30 if sample else DUR
    music_path = OUT / f"_music_{dur}s.m4a"
    if not music_path.exists():
        print(f"[music] generating C-major music-box loop ({dur}s) ...")
        music(music_path, dur)

    dst = OUT / f"{c['key']}.mp4"
    t_title = textfile(OUT, c["key"] + "_title", f"{c['ch']}  {c['title']}")
    t_slogan = textfile(OUT, c["key"] + "_slogan", c["slogan"])
    t_care = textfile(OUT, c["key"] + "_care", c["care"])
    # drawtext via textfile= avoids CJK punctuation / colon parsing issues.
    vf = (
        f"scale={W}:{H}:force_original_aspect_ratio=increase,"
        f"crop={W}:{H},"
        f"drawtext=fontfile={FONT_BD}:textfile={t_title}:"
        f"fontcolor=white:fontsize=64:x=(w-text_w)/2:y=h*0.32:"
        f"box=1:boxcolor=black@0.55:boxborderw=24:"
        f"enable='between(t,0,5)',"
        f"drawtext=fontfile={FONT_BD}:textfile={t_slogan}:"
        f"fontcolor=white:fontsize=44:x=(w-text_w)/2:y=h*0.55:"
        f"box=1:boxcolor=black@0.5:boxborderw=18:"
        f"enable='between(t,0,7)',"
        f"drawtext=fontfile={FONT}:textfile={t_care}:"
        f"fontcolor=white:fontsize=30:x=(w-text_w)/2:y=h-72:"
        f"box=1:boxcolor=black@0.55:boxborderw=14,"
        f"drawtext=fontfile={FONT_BD}:text=DUCK CARE:"
        f"fontcolor=0xFFD54A:fontsize=28:x=w-text_w-28:y=24:"
        f"box=1:boxcolor=black@0.45:boxborderw=10"
    )
    # loop source to fill duration; seek start; keep original motion
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-stream_loop", "-1", "-ss", str(c["ss"]), "-i", str(src),
        "-i", str(music_path),
        "-t", str(dur),
        "-vf", vf,
        "-af", "volume=0.5",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-r", "25",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        str(dst),
    ]
    print(f"[render] {c['key']:12s} -> {dst.name} ({dur}s)")
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=OUT)
    if r.returncode != 0:
        print("FFMPEG_FAIL", r.stderr[-1800:], file=sys.stderr)
        raise SystemExit(1)
    return dst


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="30s sample of chapter 1")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--one", choices=[c["key"] for c in CHAPTERS])
    args = ap.parse_args()
    if args.sample:
        build(CHAPTERS[0], sample=True)
    elif args.one:
        build(next(c for c in CHAPTERS if c["key"] == args.one))
    elif args.all:
        for c in CHAPTERS:
            build(c)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
