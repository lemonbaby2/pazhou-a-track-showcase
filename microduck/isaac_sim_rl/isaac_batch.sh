#!/bin/bash
# 批量跑 Isaac Sim RL 策略，生成真实仿真 trace 证据
# 每个策略 10 秒，输出 JSON 到 /home/nvidia/duck-isaac-videos/traces/
set -u
source /home/nvidia/isaac-env/bin/activate
export LD_PRELOAD=/lib/aarch64-linux-gnu/libgomp.so.1
export OMNI_KIT_ACCEPT_EULA=YES
export PYTHONUNBUFFERED=1
export PYTHONPATH="/home/nvidia/isaaclab-microduck/source/isaaclab_microduck:/home/nvidia/isaaclab-microduck/source/isaaclab:${PYTHONPATH:-}"
cd /home/nvidia/osrbot-isaac
TRACES=/home/nvidia/duck-isaac-videos/traces
mkdir -p "$TRACES"
USD=/home/nvidia/osrbot-isaac/assets/isaac/robot_allcollisions/robot_allcollisions.usda
POL=/home/nvidia/microduck-policies

# name|policy|vx|vy|yaw|action_scale|duration
RUNS=(
  "01_stand|alpha_stand.onnx|0|0|0|0.9|8"
  "02_walk|alpha_walking.onnx|0.3|0|0|0.9|8"
  "03_walk_fast|alpha_walking.onnx|0.4|0|0|0.9|8"
  "04_turn_left|alpha_walking.onnx|0|0|0.6|0.9|8"
  "05_turn_right|alpha_walking.onnx|0|0|-0.6|0.9|8"
  "06_walk_back|alpha_walking.onnx|-0.2|0|0|0.9|8"
  "07_strafe_left|alpha_walking.onnx|0|0.2|0|0.9|8"
  "08_strafe_right|alpha_walking.onnx|0|-0.2|0|0.9|8"
  "09_velstand|velstand.onnx|0.15|0|0|0.9|8"
  "10_sitstand|alpha_sitstand.onnx|1|0|0|0.9|8"
  "11_ground_pick|alpha_ground_pick.onnx|0|0|0|0.9|8"
  "12_kick_left|ball_kick_left.onnx|0|0|0|0.9|8"
  "13_kick_right|ball_kick_right.onnx|0|0|0|0.9|8"
  "14_roulade|roulade.onnx|0|0|0|0.9|8"
  "15_roller|roller.onnx|0.3|0|0|0.8|8"
  "16_roller_crouch|roller_crouch.onnx|0|0|0|0.8|8"
)

echo "=== ISAAC_BATCH START $(date '+%F %T') ==="
for entry in "${RUNS[@]}"; do
  IFS='|' read -r name pol vx vy yaw scale dur <<< "$entry"
  echo "--- [$name] $pol vx=$vx vy=$vy yaw=$yaw ---"
  timeout 120 python -u scripts/run_isaac_policy.py \
    --usd "$USD" --policy "$POL/$pol" \
    --duration "$dur" --vx "$vx" --vy "$vy" --yaw-rate "$yaw" \
    --action-scale "$scale" --follow-camera \
    --output "$TRACES/$name.json" > "$TRACES/$name.log" 2>&1
  RC=$?
  if [ -f "$TRACES/$name.json" ]; then
    python -c "
import json
d=json.load(open('$TRACES/$name.json'))
s=d['summary']
print('  RESULT upright=%s finite=%s tilt=%.3f minZ=%.3f dx=%.3f' % (
    s.get('upright_at_end'), s.get('finite'), s.get('max_tilt_rad',0),
    s.get('min_root_z_m',0), s.get('final_root_xyz_m',[0,0,0])[0]))
" 2>/dev/null || echo "  PARSE_FAIL"
  else
    echo "  FAIL rc=$RC (see $TRACES/$name.log)"
  fi
done
echo "=== ISAAC_BATCH DONE $(date '+%F %T') ==="
python -c "
import json,glob,os
rows=[]
for f in sorted(glob.glob('$TRACES/*.json')):
    d=json.load(open(f)); s=d['summary']
    rows.append(dict(name=os.path.basename(f)[:-5], **s))
json.dump(rows, open('$TRACES/summary.json','w'), indent=2)
print('SUMMARY', len(rows), 'traces')
"
