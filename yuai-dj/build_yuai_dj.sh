#!/usr/bin/env bash
# 《雨爱》（杨丞琳）DJ 混音测试复现脚本（cuebox + PikPak）
# 本地 WAV 成品按仓库 .gitignore 约定不进 git，归档在 PikPak Music 文件夹。
set -euo pipefail

CUE=/home/ubuntu/cuebox/.venv/bin/cue
OUT=/home/ubuntu/music/yuai-dj
PIKPAK_FOLDER_ID=VP9N-1MuHtiLQJVNNmCSGU2Ho2   # Music 文件夹（与 timian-dj 共用）
mkdir -p "$OUT"

echo "== 搜索变体 =="
"$CUE" search "雨爱" --limit 10
"$CUE" search "雨爱 DJ" --limit 10
"$CUE" versions soundcloud:2260423682

echo "== 导入候选轨道（下载到 ~/.cuebox/media 并分析） =="
"$CUE" import soundcloud:2304871802 "$OUT"  # dj降调（胜出版本）
"$CUE" import soundcloud:2260423682 "$OUT"  # Qunn Remix
"$CUE" import soundcloud:2255672810 "$OUT"  # 雨爱DJ（审计 REJECT，仅备选）
"$CUE" import soundcloud:1187831326 "$OUT"  # 原曲

echo "== 分析 =="
"$CUE" analyze soundcloud:2304871802
"$CUE" analyze soundcloud:2260423682
"$CUE" analyze soundcloud:2255672810
"$CUE" analyze soundcloud:1187831326

echo "== 剪辑成品（hook/高光 + 拍对齐 + -14 LUFS） =="
"$CUE" clip soundcloud:2304871802 -o "$OUT/yuai-dj-hook15.wav" \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat
"$CUE" clip soundcloud:2304871802 -o "$OUT/yuai-dj-hook30.wav" \
  --hook --duration 30 --fade-in 0.5 --fade-out 2.0 --lufs -14 --align-beat
"$CUE" clip soundcloud:2304871802 -o "$OUT/yuai-dj-highlight60.wav" \
  --start 27 --duration 60 --fade-in 1.0 --fade-out 3.0 --lufs -14 --align-beat
"$CUE" clip soundcloud:2260423682 -o "$OUT/yuai-qunn-remix-hook15.wav" \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat
"$CUE" clip soundcloud:1187831326 -o "$OUT/yuai-original-hook15.wav" \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat

echo "== 原创混音版（原曲变速 80->122 BPM + 合成鼓组/侧链/riser） =="
/home/ubuntu/music/.venv/bin/python "$OUT/build_yuai_dj_mix.py"

echo "== Synkopa 渲染（分轨进混音台 + 自动母带） =="
SYN=/home/ubuntu/.local/bin/synkopa
"$SYN" new "$OUT/yuai-djmix.synkopa" --template empty --force
"$SYN" -p "$OUT/yuai-djmix.synkopa" script "$OUT/build_yuai_synkopa.txt"
"$SYN" -p "$OUT/yuai-djmix.synkopa" render --out "$OUT/yuai-synkopa.wav" \
  --from 0 --to 256 --tail 0 --rate 48000 --wav-bits 24
"$SYN" -p "$OUT/yuai-djmix.synkopa" render --out "$OUT/yuai-synkopa.mp3" \
  --from 0 --to 256 --tail 0 --rate 48000 --kbps 192

echo "== 校验（时长 + EBU R128 响度） =="
for f in "$OUT"/*.wav; do
  echo "-- $f"
  ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"
  ffmpeg -nostdin -i "$f" -filter_complex ebur128 -f null - 2>&1 \
    | grep -A1 'Integrated loudness' | tail -1
done

echo "== 上传到 PikPak Music（同名已存在则跳过；README 用项目名上传避免与 timian-dj 的同名冲突） =="
if ! pikpak ls -p "$PIKPAK_FOLDER_ID" -F json 2>/dev/null | grep -q '"yuai-dj-README.md"'; then
  pikpak upload "$OUT/README.md" -p "$PIKPAK_FOLDER_ID" -n "yuai-dj-README.md" -w -F json
fi
for f in "$OUT"/*.wav "$OUT"/*.mp3 "$OUT/build_yuai_dj.sh" "$OUT/build_yuai_synkopa.txt" "$OUT/yuai-djmix.synkopa"; do
  name=$(basename "$f")
  if pikpak ls -p "$PIKPAK_FOLDER_ID" -F json 2>/dev/null | grep -q "\"$name\""; then
    echo "skip (already in Music): $name"
  else
    pikpak upload "$f" -p "$PIKPAK_FOLDER_ID" -w -F json
  fi
done
pikpak ls -p "$PIKPAK_FOLDER_ID" -F json
