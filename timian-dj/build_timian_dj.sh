#!/usr/bin/env bash
# 《体面》（于文文）DJ 混音测试复现脚本（cuebox + PikPak）
# 本地 WAV 成品按仓库 .gitignore 约定不进 git，归档在 PikPak Music 文件夹。
set -euo pipefail

CUE=/home/ubuntu/cuebox/.venv/bin/cue
OUT=/home/ubuntu/music/timian-dj
PIKPAK_FOLDER_ID=VP9N-1MuHtiLQJVNNmCSGU2Ho2   # Music 文件夹
mkdir -p "$OUT"

echo "== 搜索变体 =="
"$CUE" search "体面 于文文" --limit 10
"$CUE" search "体面 DJ" --variant remix --limit 10
"$CUE" versions soundcloud:557650143

echo "== 导入候选轨道（下载到 ~/.cuebox/media 并分析） =="
# DJ.Lee 版 soundcloud:2289680024 与原曲 soundcloud:1703564052 为 DRM，导入会失败，以下为可导入来源
"$CUE" import soundcloud:557650143 "$OUT"   # Breakbeat DJ Remix（胜出版本）
"$CUE" import soundcloud:2121465234 "$OUT"  # Atomix & ElvisK Remix
"$CUE" import soundcloud:378597521  "$OUT"  # 原曲

echo "== 分析 =="
"$CUE" analyze soundcloud:557650143
"$CUE" analyze soundcloud:2121465234
"$CUE" analyze soundcloud:378597521

echo "== 剪辑成品（hook/高光 + 拍对齐 + -14 LUFS） =="
"$CUE" clip soundcloud:557650143 -o "$OUT/timian-dj-remix-hook15.wav" \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat
"$CUE" clip soundcloud:557650143 -o "$OUT/timian-dj-remix-hook30.wav" \
  --hook --duration 30 --fade-in 0.5 --fade-out 2.0 --lufs -14 --align-beat
"$CUE" clip soundcloud:557650143 -o "$OUT/timian-dj-remix-highlight60.wav" \
  --start 52 --duration 60 --fade-in 1.0 --fade-out 3.0 --lufs -14 --align-beat
"$CUE" clip soundcloud:2121465234 -o "$OUT/timian-atomix-remix-hook15.wav" \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat
"$CUE" clip soundcloud:378597521 -o "$OUT/timian-original-hook15.wav" \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat

echo "== 校验（时长 + EBU R128 响度） =="
for f in "$OUT"/*.wav; do
  echo "-- $f"
  ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"
  ffmpeg -nostdin -i "$f" -filter_complex ebur128 -f null - 2>&1 \
    | grep -A1 'Integrated loudness' | tail -1
done

echo "== 上传到 PikPak Music（同名已存在则跳过） =="
for f in "$OUT"/*.wav "$OUT/README.md"; do
  name=$(basename "$f")
  if pikpak ls -p "$PIKPAK_FOLDER_ID" -F json 2>/dev/null | grep -q "\"$name\""; then
    echo "skip (already in Music): $name"
  else
    pikpak upload "$f" -p "$PIKPAK_FOLDER_ID" -w -F json
  fi
done
pikpak ls -p "$PIKPAK_FOLDER_ID" -F json
