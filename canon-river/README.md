# 卡农 × River Flows in You — 混剪与 DJ 融合文档

本目录存放《D 大调卡农》与《River Flows in You》的三个迭代版本、对齐分轨与可复现混音脚本。
**说明**：仓库 `.gitignore` 忽略 `*.wav` / `*.mp3`，音频文件仅保留在本地；文档与脚本可纳入版本管理。

## 版本对比与索引

| 版本 | 路径 | 形态 | 调性 / 速度 | 时长 | 响度 / True Peak | 状态与评价 |
|---|---|---|---|---:|---|---|
| **v1 顺序组曲** | [cue-sheet.md](cue-sheet.md) | Canon 开场 → River 主段 → Canon 高潮（线性交叉淡化） | 原调 D/A，变速未对齐 | 72.0s | `-14.6 LUFS` / `-1.0 dBFS` | 基线归档（`cue01` 含 `+10.1 dB` 推顶削波） |
| **v2 双钢琴叠化** | [mashup-plan.md](mashup-plan.md) | 双向变调/变速 + 双钢琴同时叠加 | C 大调 / 78 BPM | 111.26s | `-13.9 LUFS` / `-1.0 dBFS` | 已弃用（双钢琴全频段长时间互叠偏乱） |
| **v3 DJ 融合版** | [v3-dj/README.md](v3-dj/README.md) | **一主一辅交替** + 滤波换轨 + 80 BPM DJ 律动 + 侧链 Pad/Sub | C 大调 / **80 BPM** | **120.00s** | **`-13.9 LUFS` / `-1.5 dBFS`** | **当前主推版本** |

## 目录结构

```text
canon-river/
├── README.md                    # 本总览文档
├── cue-sheet.md                 # v1 顺序组曲说明与素材来源
├── mashup-plan.md               # v2 双钢琴叠化方案与实测记录
├── agent-toolchain.md           # For Agent / MCP / GitHub 新项目工具链调研
├── cue01-canon-intro.wav        # 原始切片：Canon 开场（20.0s，前 2.08s 静音，0.0 dBFS）
├── cue02-river-main.wav         # 原始切片：River 主段（35.0s）
├── cue03-canon-climax.wav       # 原始切片：Canon 高潮（20.0s）
├── canon-river-cue.{wav,mp3}    # v1 成品
├── v2-mashup/                   # v2 成品与对齐分轨（canon_*_C_78.wav, river_main_C_78.wav）
└── v3-dj/
    ├── README.md                # v3 DJ 融合版完整规格与复现说明
    ├── build_dj_mix.py          # v3 可复现 DSP 混音脚本（NumPy + FFmpeg）
    ├── canon-river-v3-dj.{wav,mp3}
    └── stems/                   # Deck A/B 对齐分轨 + 4 条合成/混音总线分轨
```

## 后续 DAW 与 Agent 工具链

- 面向 AI Agent / MCP 的 GitHub 新项目调研（`nyxmix`、`Reaper-MCP`、`bitwig-mcp-server`、`pedalboard`、`demucs` 等）见 [agent-toolchain.md](agent-toolchain.md)。
- 如果想把 `v3-dj/stems/` 导入图形化 DAW 继续精修编曲、滤波自动化或换鼓组音色：

| 场景 | 推荐软件 | Linux 原生 | 说明 |
|---|---|:---:|---|
| 电子 / DJ Mashup（首选） | **Bitwig Studio** | ✅ | 现代电子工作流、Clip 编排与调制极强 |
| 轻量音频剪辑与混音 | **REAPER** | ✅ | 稳定轻量，拍点拉伸、多轨包络与 VST 支持强 |
| 类似早期 FL Pattern 体验 | **LMMS** | ✅ | 开源免费，步进音序器与钢琴窗上手快 |
| 免费完整多轨 DAW | **Waveform Free** | ✅ | 无音轨限制，支持 VST 插件 |
| Win/macOS 行业标杆 | **Ableton Live / FL Studio** | ❌ | Audio Warp 与电子编曲生态最成熟 |

## 素材权利与工作边界

- **来源**：`cue01`/`cue03` 来自 Audius `audius:wyX3p`（Pian Oclassi）；`cue02` 来自 Audius `audius:qGjQB`（Ricky Estévez）。
- **版权提示**：《卡农》曲目为公版；《River Flows in You》作曲版权属 Yiruma。本项目仅作个人混剪与学习演示，公开或商用发布前需另行取得录音与词曲授权。
- **工具边界**：`~/cuebox` 仅作为素材检索工具参考，本项目所有文档、中间分轨与成品均严格落盘在 `/home/ubuntu/music/canon-river/` 内，不向 `~/cuebox` 仓库或 `~/.cuebox/library.db` 写入。
