# 卡农 × River Flows in You — v2 双钢琴同时叠化 Mashup 方案

> **状态：已渲染归档 / 被 [v3-dj](v3-dj/README.md) 替代。**
> 实际成品 `v2-mashup/canon-river-v2-mashup.{wav,mp3}`：`111.26s`、`-13.9 LUFS`、`LRA 4.9 LU`、True Peak `-1.0 dBFS`。试听反馈为两首钢琴全频段长时间互叠偏乱，后续改用 v3 DJ 交替融合架构。

- 规划日期：2026-12-19
- 目标时长：**~112 秒**（情绪完整弧线，适配短视频 / B 站）
- 混音形态：**同时叠化 Mashup**（统一调性 + 统一速度 + 声像/EQ 分工 + 轻度 sidechain 避让）
- 输出目录：`/home/ubuntu/music/canon-river/v2-mashup/`（完全不触碰 `~/cuebox` 及其主库）

## 1. 源素材实测诊断

| 文件 | 有效区间 | 时长 | 实测调性特征 | 速度 | Peak / Clipping | LRA |
|---|---|---:|---|---|---|---|
| `cue01-canon-intro.wav` | `2.08s – 20.00s`（前 2.08s 静音） | 20.0s | D 大调（含 A/C#/F#/D） | ~81.6 BPM | `0.0 dBFS`（24 处削波） | 2.7 LU |
| `cue02-river-main.wav` | `0.02s – 35.00s`（30s 后自然衰减） | 35.0s | A 大调（含 A/B/G#/E/C#） | ~74–76 BPM | `-1.5 dBFS`（0 削波） | 7.9 LU |
| `cue03-canon-climax.wav` | `0.02s – 19.94s` | 20.0s | D 大调（0.792 匹配） | ~81.1 BPM | `-1.54 dBFS`（0 削波） | 2.9 LU |

## 2. 调性与速度对齐参数（方案 A：折中 C 大调）

| 轨道 | 原调 → 目标调 | 半音偏移 | `rubberband` pitch 系数 | 速度系数 (`tempo`) | 目标速度 |
|---|---|---:|---:|---:|---:|
| Canon (`cue01`, `cue03`) | D → C | **−2** | `0.8908987` | `0.955882`（慢 4.4%） | 78.0 BPM |
| River (`cue02`) | A → C | **+3** | `1.1892071` | `1.040000`（快 4.0%） | ~78.0 BPM |

> 双向折中让两首钢琴的变调幅度都控制在 **±3 半音以内**，大幅降低 `rubberband` 的金属感与瞬态涂抹。

## 3. 声像、EQ 与动态分工

- **Canon 层（低音根基与和声骨架）**：
  - 声像微偏左（`pan` ≈ `-0.28`），保留 `80–250 Hz` 厚度；
  - `1.5–4 kHz` 轻挖 `-2.5 dB` 给 River 高音旋律让位；
  - `cue01` 取消原 `+10.1 dB` 推顶观感，开场回落 `-4.5 dB` 恢复渐进空间。
- **River 层（高音流水主旋律）**：
  - 声像微偏右（`pan` ≈ `+0.28`），高通 `150 Hz` 避免低频浑浊；
  - `2.5–5 kHz` 轻微提亮 `+1.5 dB` 增强颗粒感。
- **动态融合**：
  - 使用 River 主旋律作为侧链（`sidechaincompress`），温和压低 Canon 的中频/能量（`threshold=0.08`, `ratio=2.2`, `attack=40ms`, `release=320ms`）；
  - 结尾加入轻度双声道自然大厅尾韵（`aecho` 极轻反射），让双钢琴处于同一声场。

## 4. 112 秒结构时间轴

| 时间 | 段落 | 轨道编排 |
|---|---|---|
| `0:00 – 0:18.5` | 序幕 · 卡农铺底 | `canon_intro`（去静音、−2st、78 BPM）淡入 1.5s 独奏 |
| `0:18.5 – 0:39.0` | 引子 · 旋律浮现 | `canon_intro` 衔接 `canon_climax` 铺底，同时 `river_main` 从右侧 4s 淡入交织 |
| `0:39.0 – 1:06.0` | **主高潮 · 双曲交织** | `canon_climax` 完整叠加 `river_main`（声像分离 + EQ 分工 + 轻度 sidechain） |
| `1:06.0 – 1:28.0` | 延展 · 呼吸留白 | `river_main` 第二轮主导，Canon 退为低通柔化踏板音（`lowpass=1200Hz`, `-5 dB`） |
| `1:28.0 – 1:44.0` | 终章 · 合流冲顶 | `canon_climax` 恢复全频，与 River 尾句合流收束 |
| `1:44.0 – 1:52.0` | 尾声 · 自然消散 | 终止式余韵 + `exp` 曲线淡出 6s |

## 5. 母线目标与校验

- 目标响度：**−14.0 LUFS**（EBU R128 两遍 `loudnorm`）
- True Peak：**≤ −1.0 dBFS**
- 输出文件：
  - `canon-river-v2-mashup.wav`（48 kHz / 24-bit 立体声母带）
  - `canon-river-v2-mashup.mp3`（48 kHz 立体声试听版，`libmp3lame -q:a 2`）
  - `stems/`：`canon_intro_C_78.wav`、`canon_climax_C_78.wav`、`river_main_C_78.wav`
