# 卡农 × River Flows in You — v3 DJ 融合版

针对 v2“两首钢琴裸叠很乱”的问题，v3 改为 **Deck A / Deck B 一主一辅交替**，加入 **80 BPM 完整 DJ 律动、暖 Pad/Sub-bass 和声粘合层、转场 Riser 与时间渐变 FFT 滤波扫频**。

## 成品与校验指标

- **成品母带**：`canon-river-v3-dj.wav`（33 MB，48 kHz / 24-bit PCM 立体声）
- **试听版本**：`canon-river-v3-dj.mp3`（2.6 MB，`libmp3lame -q:a 2`）
- **总时长**：`120.000s`（40 小节 @ `80.0 BPM`，1 拍 = `0.75s`，1 小节 = `3.00s`）
- **母线响度（FFmpeg `ebur128`）**：
  - Integrated Loudness：**`-13.9 LUFS`**
  - Loudness Range (LRA)：**`4.9 LU`**（`-17.1 ~ -12.1 LUFS`）
  - True Peak：**`-1.5 dBFS`**（零削波）

## 对齐参数（折中 C 大调 / 80 BPM）

| 轨道 | 源切片 | 预处理 | `rubberband` 变调 | `rubberband` 变速 | 输出分轨 |
|---|---|---|---|---|---|
| Deck A Intro | `cue01-canon-intro.wav` | 裁剪前 `2.05s` 静音，`-4.5 dB` | `−2 st`（D→C） | `0.980392`（81.6→80） | `stems/deckA_canon_intro.wav`（18.31s） |
| Deck A Climax | `cue03-canon-climax.wav` | `-2.0 dB` 余量 | `−2 st`（D→C） | `0.980392`（81.6→80） | `stems/deckA_canon_climax.wav`（20.40s） |
| Deck B Main | `cue02-river-main.wav` | 截取 `0..33.0s`，`-2.0 dB` | `+3 st`（A→C） | `1.066667`（~75→80） | `stems/deckB_river_main.wav`（30.94s） |

## 40 小节结构与电平平衡（RMS）

| 时间 | 小节 | 段落 | 编排与处理 | `pianos` | `drums` | `pad_bass` | `fx` |
|---|---|---|---|---:|---:|---:|---:|
| `0:00–0:15` | 0–5 | Intro · Deck A | Canon 低通渐开 + 暖 Pad（C–G–Am–F）+ 轻踩镲 | `-24.1 dB` | `-67.5 dB` | `-25.8 dB` | — |
| `0:15–0:24` | 5–8 | Build-Up #1 | 白噪 Riser + 拍击滚动 | `-21.7 dB` | `-52.1 dB` | `-25.7 dB` | `-33.5 dB` |
| `0:24–0:45` | 8–15 | **Drop 1 · Canon** | 4/4 底鼓 + 拍手 + 反拍开镲 + Sub + 侧链 Pad | `-19.8 dB` | `-23.9 dB` | `-21.5 dB` | — |
| `0:45–0:57` | 15–19 | **换轨 #1 → River** | Canon HPF 扫出+混响尾韵；River LPF 打开切入 | `-22.8 dB` | `-24.2 dB` | `-21.5 dB` | `-37.3 dB` |
| `0:57–1:21` | 19–27 | **Drop 2 · River** | 纯净 River 主导 + Am–F–C–G 和声底 | `-22.3 dB` | `-23.9 dB` | `-21.5 dB` | — |
| `1:21–1:30` | 27–30 | **换轨 #2 → Canon** | River 淡出，底鼓收束留白，Riser 蓄力 | `-22.5 dB` | `-29.9 dB` | `-22.2 dB` | `-32.9 dB` |
| `1:30–1:48` | 30–36 | **Final Drop · Canon** | 满血律动 + 16 分沙锤 + 明亮 Pad | `-19.9 dB` | `-23.0 dB` | `-21.5 dB` | — |
| `1:48–2:00` | 36–40 | Outro | 底鼓退场，滤波渐关并自然淡出 | `-23.7 dB` | `-68.5 dB` | `-25.8 dB` | — |

## 分轨说明（`stems/`）

- `v3_pianos.wav`：经 FFT 滤波扫频、混响尾韵与轻度侧链呼吸后的 Deck A/B 钢琴总线
- `v3_drums.wav`：底鼓、拍手、闭镲/开镲、16 分沙锤与转场 Crash
- `v3_pad_bass.wav`：侧链呼吸的暖 Pad 与单声道 Sub-bass
- `v3_fx.wav`：三段带通白噪扫频 Riser

## 复现方式

```bash
# 1. 运行混音引擎生成分轨与 premaster.wav（依赖 .venv 中的 numpy）
/home/ubuntu/music/.venv/bin/python /home/ubuntu/music/canon-river/v3-dj/build_dj_mix.py

# 2. 两遍 EBU R128 loudnorm（目标 I=-14 / TP=-1.0）导出 WAV 与 MP3
#    可按需调整 build_dj_mix.py 末尾的混音系数：
#    pianos_pumped * 0.90 + drums * 0.68 + pad_pumped * 0.92 + bass_pumped * 0.82 + fx * 0.78
```
