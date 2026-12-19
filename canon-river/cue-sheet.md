# 卡农 + River Flows in You — 混剪 Cue Sheet

- 制作日期：2026-12-19
- 工具：cuebox（`cue` CLI）检索/导入/分析/剪辑 + FFmpeg 交叉淡化拼接
- 形式：顺序组曲混剪（Canon 开场 → River 主段 → Canon 高潮收尾），非同时叠化
- 成品：`canon-river-cue.wav` / `canon-river-cue.mp3`，总长 72.0s，48 kHz 立体声
- 母线校验（cuebox analyze）：-14.6 LUFS，峰值 -1.0 dBFS，audit PASS

## Cue 表（成品时间轴）

| Cue | 成品时间 | 内容 | 素材源段 |
|---|---|---|---|
| Cue 01 | 0:00–0:18.5（与 Cue 02 交叉淡化 18.5–20.0） | Canon in D 开场（钢琴独奏，渐进进入） | audius:wyX3p，0.0–20.0s，淡入 0.5s |
| Cue 02 | 0:18.5–0:52.0 | River Flows in You 主段（钢琴 cover，hook 窗口） | audius:qGjQB，107.0–142.0s，beat 对齐 |
| Cue 03 | 0:52.0–1:12.0 | Canon in D 高潮段收尾（淡出 2.5s） | audius:wyX3p，217.6–237.6s，beat 对齐 |

转场和声逻辑：Canon（D 大调）→ River（A 大调）以 1.5s 等功率交叉淡化衔接；River（A）→ Canon（D）为 V–I 属到主音过渡。

## 素材来源与权利

| ID | 标题 / 作者 | 来源 | cuebox license_note |
|---|---|---|---|
| audius:wyX3p | Canon In D, Pachelbel — Pian Oclassi | Audius | Audius UGC (verify creator rights before commercial distribution) |
| audius:qGjQB | River Flows In You (Cover) — Ricky Estévez | Audius | Audius UGC (verify creator rights before commercial distribution) |

注：卡农作品本身为公版；《River Flows in You》作曲版权属 Yiruma。为个人演示/剪辑练习而作；公开或商用发布（尤其视频配乐）需另行取得录音与词曲授权。

## 淘汰候选

- openverse Canon and Gigue in D（Jeffrey C. Hall，Wikimedia）：管弦编制与 River 钢琴段音色不连贯，且 beat 检出 200 BPM 并有相位漂移备注。
- openverse River flows in you（Carlos Guerra，Jamendo）：audit WARN，动态平坦（LRA 1.5 LU），无呼吸感。

## 处理链

1. `cue search` 跨源检索两首曲的变体（lineage/变体分类先行筛选 piano/instrumental）。
2. `cue import + analyze`：下载到 ~/.cuebox/media，测 LUFS/BPM/hook 窗口/loudness。
3. `cue clip --lufs -14 --align-beat`：按上表源段剪出三条 cue（静态增益分别为 +10.1 / +4.2 / -0.8 dB）。
4. FFmpeg `acrossfade`（tri，1.5s ×2）拼接，母线 volume -1.0 dB 安全余量。
5. 导出 WAV（母带）与 MP3（libmp3lame q2）；cuebox analyze 复检。

## 备注

- cuebox 的 vocal 检出对本素材不可靠：两首钢琴独奏/cover 均报 vocal_score 1.0「likely vocal」，系古典/钢琴素材的误报，以变体类型与人声试听为准。
- 段落 cue wav（cue01–cue03）保留同目录，可单独用作视频剪辑素材。
