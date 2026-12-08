# Isaac Sim 6.2 强化学习动作库（16 动作）

DGX `spark-a8d2` 上用 **Isaac Sim 6.2 + PhysX** 驱动官方 Pollen Robotics ONNX 策略的真实仿真记录。

## 实测环境
- Isaac Sim 6.2.0 / Isaac Lab 3.0.0 · NVIDIA GB10 (sm_121) · 驱动 580.159.03
- 鸭子本体：MuJoCo MJCF → USD 转换（`convert_assets.py`，8 个模型）
- 策略：`pollen-robotics/microduck-policies` 官方 10 个 ONNX（61 obs → 14 action，50Hz）

## 16 动作结果（summary.json）
- **15/16 末态站立、16/16 数值稳定**
- 行走最大倾角 0.063 rad（3.6°）、快走 0.072 rad（4.1°）
- sitstand 末态 False 是"坐下"姿态；roulade tilt 3.1 rad 是前滚翻正常翻转
- 说明：MuJoCo 低重心步态 + 观测构造差异是之前"摇晃/摔倒观感"的根因，Isaac Sim 正确构造 61 维观测后鸭子稳定

## 文件
- `summary.json` — 16 动作完整指标（upright/finite/tilt/min_z/displacement）
- `isaac_batch.sh` — 批量仿真脚本（DGX）
- `build_duck_care_isaac.py` — 展示页生成器
- `run_isaac_policy_video.py` — 带视频录制扩展的策略回放脚本

## 边界
- 这是**回放官方已训练策略**，不是从零训练新策略（官方权重在 HF）
- USD 资产来自 `5usu/IsaacLab` microduck-port 分支（上游缺 `__init__.py`，注册层已本地重建）
