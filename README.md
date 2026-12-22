# music

个人音乐混剪与 DJ 融合工作区。

> **路线变更（2026-12-19）：** 原有的**代码生成音乐（Code to Music）**路线已物理归档至 [`archive/`](archive/README.md)，不再新增作品或渲染引擎；GitHub Actions 工作流亦已移入 `archive/workflows/` 停用。已发布的 GitHub Release 保持不动。

## 目录结构

```text
.
├── canon-river/      # 当前主线：《卡农》×《River Flows in You》混剪与 DJ 融合
│   ├── README.md     # 版本对比（v1 / v2 / v3）、DAW 选型与版权边界
│   ├── cue-sheet.md  # v1 顺序组曲（72s）
│   ├── mashup-plan.md # v2 双钢琴叠化（已归档 / 被 v3 替代）
│   ├── agent-toolchain.md # For Agent / MCP / GitHub 新项目工具链调研
│   └── v3-dj/        # v3 DJ 融合版（120s / 80 BPM / C 大调，当前主推）
├── timian-dj/        # 《体面》（于文文）DJ 混音测试（cuebox 选源/剪辑，见 timian-dj/README.md）
├── yuai-dj/          # 《雨爱》（杨丞琳）DJ 混音（Synkopa 原生版，见 yuai-dj/README.md）
├── archive/          # 已归档：原代码生成音乐路线
│   ├── README.md     # 原仓库完整说明
│   ├── canon/        # 《D 大调卡农》历史工程
│   ├── liangzhu/     # 《梁祝》历史工程
│   ├── ambient/      # 90 BPM Ambient 原型
│   ├── scripts/      # 历史校验与渲染脚本
│   ├── workflows/    # 已停用的 GitHub Actions 工作流
│   └── CODE_TO_MUSIC_COMPARISON.md
├── .gitignore        # 忽略 *.wav / *.mp3 等本地音频产物
└── LICENSE
```

## 存储与交付规范（所有项目通用）

- **Git**：代码、脚本、文档、Synkopa 工程文件（`.synkopa`）进 git；渲染音频（`*.wav` / `*.mp3` / `*.webm`，见 `.gitignore`）不进 git。
- **PikPak**：成品存云端 `Music/<项目>/`，按项目分组子文件夹（与本地项目目录对应，如 `Music/timian-dj/`、`Music/yuai-dj/`）。
- **PikPak 只上传音频成品**（WAV / MP3）；文档（README）、脚本（`build_*.sh` / `*.txt`）与 Syn 工程文件（`.synkopa` 本质也是脚本数据）**不上传 PikPak**，只保留在本地/git。
- 每个项目目录须有 `README.md`（来源、参数、校验指标、复现命令、云端文件清单），成品文件名用 `<项目>-<来源>-<段落><时长>.wav` 规范（如 `timian-dj-remix-hook15.wav`）。

## 快速入口

- **当前推荐成品说明**：[canon-river/v3-dj/README.md](canon-river/v3-dj/README.md)
- **混剪总览**：[canon-river/README.md](canon-river/README.md)
- **Agent / MCP 音乐工具链调研**：[canon-river/agent-toolchain.md](canon-river/agent-toolchain.md)
- **《体面》DJ 测试**：[timian-dj/README.md](timian-dj/README.md)
- **《雨爱》DJ 混音（Synkopa 原生版）**：[yuai-dj/README.md](yuai-dj/README.md)
- **历史代码生成路线归档**：[archive/README.md](archive/README.md)
