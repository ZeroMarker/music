# For Agent 音乐混剪与 DJ 融合工具链调研

- 整理日期：2026-12-19
- 适用环境：Linux + AI Agent / MCP 工作流（素材检索 → 分轨 → 混音/滤波/母带 → 人工试听反馈迭代）

## 1. 人机协同 DAW（MCP 原生）

| 项目 | 形态 | Linux | 核心亮点 | 适用定位 |
|---|---|:---:|---|---|
| [Open-Cosmic-Software/nyxmix](https://github.com/Open-Cosmic-Software/nyxmix) | 浏览器多轨 DAW + 内置 MCP | ✅ | 面向**人与 AI Agent 协作**设计；内置剪辑、混音、频谱修复、EBU R128 母带 MCP 工具，支持撤销与变更归属追踪 | **首选尝鲜**：零重型 DAW 门槛，时间轴可视化协同 |
| [xDarkzx/Reaper-MCP](https://github.com/xDarkzx/Reaper-MCP) | REAPER + Lua IPC MCP | ✅ | 150–180+ 工具，覆盖轨道、FX 参数、侧链路由、风格化混音/母带模板与 Render | 长期主力，上限最高 |
| [shiehn/total-reaper-mcp](https://github.com/shiehn/total-reaper-mcp) | REAPER + MCP | ✅ | 偏完整覆盖 ReaScript：Loop 点、量化、总线/侧链路由、渲染导出 | 精细编排与复杂总线 |
| [jxstanford/bitwig-mcp-server](https://github.com/jxstanford/bitwig-mcp-server) | Bitwig Studio + MCP | ✅ | 基于 DrivenByMoss / OSC，控制传输、混音台与设备参数 | 电子编曲 / Clip 触发 |
| [ptaczek/daw-mcp](https://github.com/ptaczek/daw-mcp) | Bitwig + Ableton 统一 MCP | ✅ (Bitwig) | 侧重 Session/Launcher View Clip 创建、音符写入与网格控制 | 偏好 FL/Ableton 式编排 |

## 2. Agent 专用 DSP / 分轨 / 自动混音底座

| 项目 | 核心能力 | 对 Agent 的价值 |
|---|---|---|
| [spotify/pedalboard](https://github.com/spotify/pedalboard) | Python 封装 JUCE C++：EQ / 压缩 / 混响 / 限幅 + **VST3 插件托管** | 显著提升脚本化混音音质，替代手写基础 DSP |
| [facebookresearch/demucs](https://github.com/facebookresearch/demucs) | HTDemucs 音频分轨（仓库自带 `tools/automix.py`） | 拆分干声/乐器/鼓/贝斯；可参考 `automix.py` 实现 BPM 与和声自动对齐 |
| [python-audio-separator](https://github.com/search?q=python-audio-separator&type=repositories) | 统一封装 Demucs 与 BS-RoFormer / Mel-Band-RoFormer | API 简洁，便于混音前自动分轨清洗 |
| [kajisho5/audio-production-skill](https://github.com/kajisho5/audio-production-skill) | 类型化音频操作图 + FFmpeg 确定性执行引擎 | 适合参考规范化的裁剪、响度与动态 Skill 设计 |

## 3. 推荐落地组合

1. **轻量尝鲜组合（推荐先试）**：
   `cuebox`（隔离 `--db`/`--media-dir` 检索） → `spotify/pedalboard`（效果链 / VST3） → `nyxmix`（浏览器时间轴 + MCP 人机精修）
2. **长期专业组合**：
   `REAPER`（Linux 原生） + `xDarkzx/Reaper-MCP`，导入 [v3-dj/stems/](v3-dj/README.md) 进行精细混音与母线处理

## 4. Agent 闭环工作流与避坑提示

绝大多数 DAW MCP 只能**操作工程数据与参数**，**无法实时“听见”音频流**。推荐闭环：

```text
Agent 修改参数 / 渲染成品
  → 客观指标复检（LUFS / LRA / True Peak / 分段 RMS）
  → 人工试听给出简短反馈（如“太乱 / 鼓点过重 / 换轨生硬”）
  → Agent 定点调整脚本或 MCP 参数并重出版本
```
