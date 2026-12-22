# 《雨爱》（杨丞琳）DJ 混音 — Synkopa 原生版

用 Synkopa（本机无头 CLI：`/home/ubuntu/.local/bin/synkopa` → `wave-app --cli`）原生工程制作：原曲音频条 + 内置 808 鼓组 Pattern + 混音台效果链/侧链 + 自动母带，无 python 分轨混音。

## 原曲来源（cuebox 仅用于找源/导入）

| cuebox ID | 标题 / 作者 | 时长 | 检测 BPM | Hook 窗口 | 响度 / 峰值 | 审计 |
|---|---|---|---|---|---|---|
| `soundcloud:1187831326` | 雨爱 — eugenecrh | 234.1s | 160（双倍频检测，实际 80 BPM） | 163–178s（建议高光 44–212s） | -9.4 LUFS / +1.1 dBFS，LRA 7.9 | WARN |

- 源文件：`~/.cuebox/media/soundcloud_1187831326.mp3`（cuebox 导入缓存，Synkopa 工程按绝对路径引用，不复制音频）。
- 候选 DJ 版本（仅作市场参考，未用作混音源）：`soundcloud:2304871802`《雨爱 dj降调》（121.6 BPM、峰值 +0.4 dBFS）、`soundcloud:2260423682` Qunn Remix（140.8 BPM、峰值 +2.6 dBFS）、`soundcloud:2255672810`《雨爱DJ》（审计 REJECT）。早期另有 cuebox 剪辑产生的 5 个 hook 片段，已按“移除脚本路线”删除（本地与 PikPak 均已移入回收站）。

## Synkopa 工程（yuai-syn.synkopa）

- 48 kHz / **80 BPM** / 48 小节 = 144.0s；DSL 脚本 `build_yuai_syn.txt`（从空模板一键复现；Pattern 2 用 `--new` 创建，ID 1010）。
- 原曲音频条：Track 1，`offset=81.333` 拍（原曲 61s 处）、长 192 拍、尾部 3s 淡出，路由到 Insert 5（Music，Strip EQ：HP 65Hz / 中频 -1.5dB@280Hz / 高频 +1.2dB@4.5kHz）。
- 鼓组（Channel Rack 原生 808，无外部采样）：Pattern 1 `YuAi Build`（四拍 Kick、2&4 Clap、8 分 Hat、尾棒 Snare fill，swing 8 + hat humanize）与 Pattern 2 `YuAi Drop`（同 Kick/Clap、16 分驱动 Hat、Snare fill，swing 6），经通道默认插入 1–4 输出。
- 编排（每小节 4 拍）：Bars 0–3 纯原曲 Intro → 4–7 Build（Pattern 1，-6dB）→ 8–15 Drop1（Pattern 2）→ 16–23 Break（无鼓）→ 24–31 Build2（Pattern 1，-4dB）→ 32–47 Final Drop（Pattern 2；原曲 hook 约落在第 34 小节）。
- 混音：Music → Reverb Aux（Insert 6，Plate 混响）发送 0.20；FX 轨已并入鼓组通道无单独轨；真实侧链 `sidechain --from 1 --to 5`（Kick 压 Music）；Master 自动母带（`master-listen --target 1`，ceil -1.5）。

## 成品（渲染输出，命名规范 `yuai-syn.*`）

| 文件 | 说明 | 实测 |
|---|---|---|
| `yuai-syn.wav` | Synkopa 渲染，48kHz/24bit | 144.000s；**-12.9 LUFS**（master-listen 预测一致，目标 -14），True Peak -1.5 dBFS，零削波；cuebox 复检 BPM 80.0、漂移 0.0、审计 PASS |
| `yuai-syn.mp3` | 同上试听版（192 kbps） | 144.0s |

注：Synkopa 自动母带实测 -12.9 LUFS，比 -14 目标响 1.1 LU（其 listen 统计同步为 out -12.9），峰值安全。

## 复现方式

```bash
# 找源/导入原曲（cuebox）
/home/ubuntu/cuebox/.venv/bin/cue search "雨爱" --limit 10
/home/ubuntu/cuebox/.venv/bin/cue import soundcloud:1187831326 /home/ubuntu/music/yuai-dj

# Synkopa 原生工程：新建并执行 DSL 脚本
/home/ubuntu/.local/bin/synkopa new /home/ubuntu/music/yuai-dj/yuai-syn.synkopa --template empty --force
/home/ubuntu/.local/bin/synkopa -p /home/ubuntu/music/yuai-dj/yuai-syn.synkopa \
  script /home/ubuntu/music/yuai-dj/build_yuai_syn.txt

# 渲染（--to 为拍数：48 小节 × 4 = 192 拍）
/home/ubuntu/.local/bin/synkopa -p /home/ubuntu/music/yuai-dj/yuai-syn.synkopa \
  render --out /home/ubuntu/music/yuai-dj/yuai-syn.wav --from 0 --to 192 --tail 0 --rate 48000 --wav-bits 24
/home/ubuntu/.local/bin/synkopa -p /home/ubuntu/music/yuai-dj/yuai-syn.synkopa \
  render --out /home/ubuntu/music/yuai-dj/yuai-syn.mp3 --from 0 --to 192 --tail 0 --rate 48000 --kbps 192

# 校验
ffprobe -v error -show_entries format=duration,size yuai-syn.wav
ffmpeg -nostdin -i yuai-syn.wav -filter_complex ebur128 -f null -
/home/ubuntu/cuebox/.venv/bin/cue analyze /home/ubuntu/music/yuai-dj/yuai-syn.wav
```

## PikPak 上传

- 文件夹：`Music/yuai-dj`（ID `VP9QRvOaD1CSPol1_rmYMfbGo2`，按项目分组，与 `timian-dj` 并列）
- 本项目云端文件：`yuai-syn.wav`、`yuai-syn.mp3`、`yuai-syn.synkopa`、`build_yuai_syn.txt`、`README.md`（本文件）
- 上传方式：`pikpak upload <file> -p <folderID> -w -F json`
