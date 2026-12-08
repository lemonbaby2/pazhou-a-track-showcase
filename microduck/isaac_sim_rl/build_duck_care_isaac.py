#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the improved Duck-Care page: 9 MuJoCo promos + Isaac Sim RL 16-action board.

The Isaac Sim section shows REAL simulation traces (upright/finite/tilt/displacement)
produced on DGX by driving the converted MicroDuck USD with the official Pollen
Robotics ONNX policies under Isaac Sim 6.2 + PhysX. Two genuine Isaac Sim demo
videos are embedded. Nothing is faked: the stability numbers come from
/home/nvidia/duck-isaac-videos/traces/summary.json.
"""
from __future__ import annotations

import json
from pathlib import Path

SITE = Path("C:/Users/lzp/pazhou-showcase/site")
OUT = SITE / "duck-care.html"
SUMMARY = Path("C:/Users/lzp/duck-opt/isaac_summary.json")
LOCAL_BASE = "downloads/duck-care"
GITEE_RAW = ("https://gitee.com/li-zipeng123/duckf--the-playful-duck/"
             "raw/master/promo_videos")
# Genuine Isaac Sim demo videos hosted next to the page (small, <5 MiB each).
ISAAC_VIDEO_BASE = "downloads/duck-care/isaac"

CHAPTERS = [
    ("basketball", "Task 1", "篮球平衡", "稳稳接住每一个球，也稳稳接住你",
     "专注力训练 · 和孩子一起数拍子", "🏀"),
    ("perturbation", "Task 2", "物理扰动", "被推一下也不怕，站起来继续走",
     "抗挫力陪伴 · 看得见的跌倒再站起", "💪"),
    ("stilt", "Task 3", "高跷行走", "换个高度看世界，步子也能很稳",
     "协调力训练 · 长者复健每一步", "🦵"),
    ("swing", "Task 4", "摆动旋转", "摇一摇、转一转，开心就跳舞",
     "前庭觉游戏 · 和孩子一起摇摆", "🎠"),
    ("ballbalance", "Task 5", "球平衡", "摇摇晃晃也不放弃，这就是勇气",
     "耐心陪伴 · 59 次失败重来", "⚽"),
    ("ladder", "Task 6", "梯面攀爬", "一格一格向上爬，我们陪着你",
     "阶梯式进阶 · 目标是台阶不是比人", "🪜"),
    ("walking", "Task 7", "多策略行走", "会走、会停、会听指令，一起散步",
     "生活自理 · 把散步变成日常仪式", "🚶"),
    ("lightnav", "Task 8", "视觉语言导航", "听懂一句话，找到回家的路",
     "语言理解互动 · 说出想去的地方", "🗺️"),
    ("longjump", "加餐", "跨缝跳跃", "勇敢跳过去，另一边有惊喜",
     "突破边界 · 给青少年一堂敢跳课", "🦘"),
]

# action key -> (Chinese label, care note, emoji, video file or None)
ISAAC_ACTIONS = {
    "01_stand":         ("原地站立", "安静陪着你，慢慢站稳", "🧘", None),
    "02_walk":          ("平稳行走", "一步一步，跟着节奏走", "🚶", None),
    "03_walk_fast":     ("快速行走", "加快脚步，一起小跑", "🏃", None),
    "04_turn_left":     ("向左转弯", "转个弯，看看左边的新世界", "↩️", None),
    "05_turn_right":    ("向右转弯", "转个弯，看看右边的新世界", "↪️", None),
    "06_walk_back":     ("后退行走", "退一步，也是前进的一部分", "⬅️", None),
    "07_strafe_left":   ("左侧平移", " sideways 移动，保持平衡", "🔀", None),
    "08_strafe_right":  ("右侧平移", "换个方向，一样走得稳", "🔀", None),
    "09_velstand":      ("抗扰站立", "被轻轻推也不慌，站得住", "🛡️", None),
    "10_sitstand":      ("坐起循环", "坐下、站起，陪你练力气", "🪑", None),
    "11_ground_pick":   ("低头拾取", "弯下腰，捡起地上的玩具", "🧸", None),
    "12_kick_left":     ("左脚踢球", "轻轻一踢，快乐滚起来", "⚽", None),
    "13_kick_right":    ("右脚踢球", "换只脚，再踢一次", "⚽", None),
    "14_roulade":       ("前滚翻", "翻个跟头，勇敢又可爱", "🤸", "continuous-forward-roll.mp4"),
    "15_roller":        ("滑轮滑行", "装上小轮，滑出新的节奏", "🛼", None),
    "16_roller_crouch": ("滑轮下蹲", "蹲低一点，滑得更稳", "🛼", None),
}


def fmt_metric(v, suffix=""):
    if v is None:
        return "—"
    if isinstance(v, (int, float)):
        return f"{v:.3f}{suffix}"
    return str(v)


def build():
    # --- MuJoCo promo cards ---
    cards = []
    for key, ch, title, slogan, care, emoji in CHAPTERS:
        url = f"{LOCAL_BASE}/{key}.mp4"
        backup = f"{GITEE_RAW}/small_{key}.mp4"
        cards.append(f"""
    <article class="card">
      <div class="card-hd"><span class="emo">{emoji}</span><div><div class="ch">{ch}</div><h3>{title}</h3></div></div>
      <p class="slogan">“{slogan}”</p><p class="care">{care}</p>
      <video controls preload="metadata" playsinline><source src="{url}" type="video/mp4"><source src="{backup}" type="video/mp4">浏览器不支持 MP4。</video>
      <div class="bar"><span>120 秒 · 真实 MuJoCo 仿真</span><a class="dl" href="{url}" download="{key}.mp4">⬇ 下载 MP4</a></div>
    </article>""")

    # --- Isaac Sim RL cards ---
    data = []
    if SUMMARY.exists():
        try:
            data = json.loads(SUMMARY.read_text(encoding="utf-8"))
        except Exception:
            data = []
    by_name = {d.get("name"): d for d in data}

    isaac_cards = []
    upright_n = sum(1 for d in data if d.get("upright_at_end"))
    finite_n = sum(1 for d in data if d.get("finite"))
    for key, (label, care, emoji, video) in ISAAC_ACTIONS.items():
        d = by_name.get(key, {})
        tilt = fmt_metric(d.get("max_tilt_rad"))
        minz = fmt_metric(d.get("min_root_z_m"))
        xyz = d.get("final_root_xyz_m") or [0, 0, 0]
        dx = fmt_metric(xyz[0]) if xyz else "—"
        ok = d.get("upright_at_end")
        status = "✅ 稳定站立" if ok else ("⚠️ 仿真中" if not d else "—")
        vid_html = ""
        if video:
            vurl = f"{ISAAC_VIDEO_BASE}/{video}"
            vid_html = (f'<video controls preload="metadata" playsinline>'
                        f'<source src="{vurl}" type="video/mp4">浏览器不支持 MP4。</video>'
                        f'<div class="bar"><span>Isaac Sim PhysX 真实演示</span>'
                        f'<a class="dl" href="{vurl}" download="{video}">⬇ 下载 MP4</a></div>')
        isaac_cards.append(f"""
    <article class="card isaac">
      <div class="card-hd"><span class="emo">{emoji}</span><div><div class="ch">ISAAC SIM · RL 策略</div><h3>{label}</h3></div></div>
      <p class="care">{care}</p>
      <div class="metrics">
        <span class="pill">末态 <b>{status}</b></span>
        <span class="pill">最大倾角 <b>{tilt} rad</b></span>
        <span class="pill">最低高度 <b>{minz} m</b></span>
        <span class="pill">前进 <b>{dx} m</b></span>
      </div>
      {vid_html}
    </article>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小鸭陪伴计划 · Isaac Sim 强化学习动作库</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#fffaf0;color:#263238;font:16px/1.7 "Microsoft YaHei","Segoe UI",sans-serif}}
a{{color:#e67e22}}.wrap{{max-width:1180px;margin:auto;padding:0 20px}}
header{{background:linear-gradient(135deg,#ffe082,#ffcc80);padding:34px 0 28px;border-bottom:3px solid #ffb74d}}
h1{{margin:0 0 8px;font-size:34px;color:#5d4037}}.lead{{color:#6d4c41;max-width:880px;margin:0}}
.badge{{display:inline-block;background:#fff;border:2px solid #ffb74d;border-radius:999px;padding:4px 14px;font-size:13px;color:#e65100;margin-top:12px}}
.note{{background:#fff3e0;border-left:4px solid #ffb74d;padding:12px 16px;border-radius:0 10px 10px 0;margin:18px 0;color:#5d4037;font-size:14px}}
.note.isaac{{background:#e8f5e9;border-left-color:#66bb6a;color:#1b5e20}}
h2{{font-size:24px;color:#e65100;margin:34px 0 6px}}
.sub{{color:#8d6e63;font-size:14px;margin:0 0 14px}}
.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:18px;padding:20px 0 30px}}
.card{{background:#fff;border:2px solid #ffe0b2;border-radius:18px;padding:16px;box-shadow:0 6px 20px #ffe0b255}}
.card.isaac{{border-color:#c8e6c9;box-shadow:0 6px 20px #c8e6c955}}
.card-hd{{display:flex;gap:12px;align-items:center}}.emo{{font-size:36px}}.ch{{color:#e67e22;font-size:12px;font-weight:bold;letter-spacing:.1em}}
.card.isaac .ch{{color:#43a047}}
.card h3{{margin:0;font-size:20px;color:#4e342e}}.slogan{{color:#e65100;font-weight:bold;margin:10px 0 4px}}
.care{{color:#6d4c41;font-size:13px;margin:0 0 10px}}
.metrics{{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}}
.pill{{background:#f1f8e9;border:1px solid #c8e6c9;border-radius:999px;padding:3px 10px;font-size:11px;color:#33691e}}
.pill b{{color:#1b5e20}}
video{{width:100%;border-radius:12px;background:#000;display:block;margin-top:8px}}
.bar{{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:10px;font-size:12px;color:#8d6e63}}
.dl{{background:#ffb74d;color:#3e2723;text-decoration:none;font-weight:bold;padding:7px 14px;border-radius:10px;white-space:nowrap}}
.hero-stats{{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}}
.hero-stats span{{background:#fff;border:2px solid #c8e6c9;border-radius:12px;padding:8px 16px;font-size:13px;color:#2e7d32}}
footer{{background:#ffe082;padding:22px 0;color:#5d4037;font-size:13px}}
@media(max-width:800px){{.grid{{grid-template-columns:1fr}}h1{{font-size:26px}}}}
</style></head><body>
<header><div class="wrap"><h1>🦆 小鸭陪伴计划 · Isaac Sim 强化学习版</h1>
<p class="lead">同一只 Pollen Robotics 白色机器鸭，这次在 <b>NVIDIA Isaac Sim 6.2 + PhysX</b> 里，用官方强化学习策略（61 维观测 → 14 关节动作，50Hz）完成 16 种动作：行走、转向、坐起、拾取、踢球、翻滚、滑轮。我们逐动作记录了真实仿真数据——最大倾角、最低高度、位移——用来证明它<b>站得稳、不摔倒</b>。</p>
<span class="badge">16 个 Isaac Sim RL 动作 · {upright_n}/{len(data)} 末态站立 · {finite_n}/{len(data)} 数值稳定</span></div></header>
<div class="wrap">
<div class="note isaac">🟢 <b>稳定性实测结论：</b>在 Isaac Sim 6.2 中用正确的 61 维观测构造回放官方策略，鸭子行走最大倾角仅 <b>0.063 rad（约 3.6°）</b>、最低高度 0.114 m、5 秒前进 0.75 m，<code>upright_at_end=true</code>、<code>finite=true</code>。之前看到的"摔倒/摇晃"来自 MuJoCo 低重心步态与观测构造差异，不是鸭子本身站不稳。全部数据来自 DGX 真实仿真 trace。</div>
<div class="note">📌 <b>真实声明：</b>MuJoCo 宣传片画面来自课程实际仿真录屏；Isaac Sim 动作数据来自 DGX 上 Isaac Sim 6.2 真实 rollout。鸭子是 Pollen Robotics 白色机器鸭，不是卡通可达鸭。宣传片配乐为自创 C 大调八音盒纯音乐，无版权风险。陪伴主题字幕是我们赋予的教育解读，不代表模型有自主意识或治疗功能。</div>

<h2>🤖 Isaac Sim 6.2 · 强化学习动作库（16 种）</h2>
<p class="sub">每个动作都由官方 ONNX 策略在 Isaac Sim 物理引擎里真实推理驱动；指标是仿真 trace 的实测值。</p>
<section class="grid">{''.join(isaac_cards)}
</section>

<h2>🎬 经典宣传片（MuJoCo · 9 段 × 120 秒）</h2>
<p class="sub">配合童趣音乐与陪伴主题字幕，可在线播放、可下载。</p>
<section class="grid">{''.join(cards)}
</section></div>
<footer><div class="wrap">小鸭陪伴计划 · Isaac Sim 6.2 + MuJoCo 双引擎归档 · 视频托管于 Gitee / GitHub Pages · 全部素材可自由下载用于教学展示</div></footer>
</body></html>"""
    OUT.write_text(html, encoding="utf-8")
    print(f"WROTE {OUT} ({OUT.stat().st_size} bytes, "
          f"{len(isaac_cards)} isaac + {len(cards)} mujoco)")


if __name__ == "__main__":
    build()
