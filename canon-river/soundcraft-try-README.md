# SoundCraft (`storytold/soundcraft`) 实测试用记录

- **测试日期**：2026-12-21
- **安装版本**：`soundcraft-cli 0.21.0 (linux aarch64)`（官方预编译 Release，SHA-256 校验通过）
- **安装路径**（未写入仓库）：`/home/ubuntu/.local/opt/soundcraft/v0.21.0/`
- **命令软链**：
  - `/home/ubuntu/.local/bin/soundcraft-cli`（9.3 MB，仅依赖 `libgcc_s.so.1`、`libm.so.6`、`libc.so.6`，**无需 ALSA/GUI**）
  - `/home/ubuntu/.local/bin/soundcraft`（52 MB，桌面 GUI，本次在无头云主机未启动图形界面）

## 1. 能力盘点与 MCP 冒烟测试

- **内置插件 / 乐器**：共 **31 个**（含 `eq_1band`、`eq_7band`、`compressor`、`expander_gate`、`de_esser`、`maximizer`、`channel_strip`、`room_reverb`、`plate_reverb`、`mod_delay`、`chorus`、`flanger`、`phaser`、`saturator`、`lofi`、`pitch_shifter`、`time_shift`、`dither` 等，以及 3 个内置乐器：`subtractive_synth`、`drum_synth`、`sampler`）。
- **引擎命令**：`485` 条（`parity` 报告：`397 / 512` = `77.5%` 菜单项由引擎实现；AudioSuite 在引擎层统计为 `0 / 28`）。
- **MCP（stdio）**：已实测通过（`protocolVersion: 2024-11-05`），暴露 `list_commands`、`execute`、`batch`、`inspect_session`、`new_session`、`open_session`、`save_session`、`import_audio`、`bounce_mix`、`parity` 等工具（另有 `screenshot`/`ui_inspect` 等 `APP_ONLY` 工具）。
  - 注意：`v0.21.0` 发布版 CLI 尚无 `--when-closed` 参数（`main` 分支文档更新较新），无头调用示例：
    ```bash
    soundcraft-cli mcp \
      --automation-read-root /home/ubuntu/music/canon-river \
      --automation-write-root /home/ubuntu/music/canon-river/soundcraft-try
    ```

## 2. 试用 #1：内置 9 轨 Demo 曲（`Midnight Groove`）

```bash
SOUNDCRAFT_NO_PREFS=1 /home/ubuntu/.local/bin/soundcraft-cli run --demo \
  --bounce /home/ubuntu/music/canon-river/soundcraft-try/demo.wav
```

- 9 轨（Kick / Snare / Hats / Bass / Pad / Keys / Lead / Verb Aux / Master 1），104 BPM，48 kHz / 24-bit，55.884s
- 渲染耗时：**3.91s**（wall-clock）
- 响度校验：SoundCraft 报告 `-19.37 LUFS` / True Peak `-4.32 dBFS`；FFmpeg `ebur128` 实测 `I: -19.4 LUFS` / `LRA: 14.8 LU` / `Peak: -4.3 dBFS`
- 产出：`demo.wav`（16 MB）、`demo.mp3`（1.3 MB）

## 3. 试用 #2：`canon-river` 多轨工程（基于 `v3-dj` 分轨）

未修改 `v3-dj/` 下任何原始分轨，使用 [`build_session.txt`](build_session.txt) 创建 48 kHz / 24-bit / 80 BPM / 4/4 的独立 DAW 工程 [`canon-river.scraft`](canon-river.scraft) 并离线 Bounce。

### 工程结构与插件链

| 轨道 | 类型 | 电平 | 输入 / 输出 | 插件链 / 发送 |
|---|---|---:|---|---|
| `Pianos` | Stereo Audio | `0.0 dB` | `v3_pianos.wav` → Main | `eq_7band`（65 Hz HPF、280 Hz -1.5 dB、3.8 kHz +1.2 dB、9.5 kHz +1.0 dB）+ Send `Verb` @ `-14.0 dB` |
| `Drums` | Stereo Audio | `-0.5 dB` | `v3_drums.wav` → Main | `compressor`（SC HPF 100 Hz，阈值 -18 dB，ratio 3:1，mix 65%）+ `saturator`（drive 2.5，mix 28%） |
| `PadBass` | Stereo Audio | `-0.5 dB` | `v3_pad_bass.wav` → Main | `eq_7band`（32 Hz HPF、240 Hz -1.5 dB、8 kHz -1.0 dB） |
| `FX` | Stereo Audio | `-1.0 dB` | `v3_fx.wav` → Main | Send `Verb` @ `-9.0 dB` |
| `Reverb Aux` | Stereo Aux | `-6.0 dB` | Bus `Verb` → Main | `plate_reverb`（100% wet，decay 2.8s，low_cut 180 Hz，pre_delay 24 ms） |
| `Master 1` | Stereo Master | `0.0 dB` | Main → Main | `compressor`（温和总线胶合，ratio 1.8:1，mix 45%）+ `maximizer`（threshold -2.0 dB，ceiling -1.5 dBFS） |

> 实测小发现：`v0.21.0` 中 `track.new` 创建 `master` 轨时忽略传入的 `name` 字段，始终命名为 `Master 1`；此外 `session.save` 会将 4 条分轨拷贝写入同级 `Audio Files/` 目录以便自包含。

### 复现命令

```bash
SOUNDCRAFT_NO_PREFS=1 /home/ubuntu/.local/bin/soundcraft-cli script \
  /home/ubuntu/music/canon-river/soundcraft-try/build_session.txt \
  --save /home/ubuntu/music/canon-river/soundcraft-try/canon-river.scraft \
  --bounce /home/ubuntu/music/canon-river/soundcraft-try/canon-river-soundcraft.wav \
  --inspect
```

### 客观指标对比（`v3-dj` vs `soundcraft-try`）

| 指标 | `v3-dj/canon-river-v3-dj.wav`（NumPy + FFmpeg） | `soundcraft-try/canon-river-soundcraft.wav`（SoundCraft v0.21.0） |
|---|---:|---:|
| 时长 / 格式 | 120.00s / 48 kHz / 24-bit 立体声 | 120.00s / 48 kHz / 24-bit 立体声 |
| 离线渲染耗时 | — | **7.99s**（含导入、保存、混音、Bounce） |
| Integrated Loudness（FFmpeg `ebur128`） | `-13.9 LUFS` | `-14.9 LUFS`（SoundCraft 内置报告 `-14.87 LUFS`） |
| Loudness Range（LRA） | `4.9 LU` | `5.2 LU` |
| True Peak | `-1.5 dBFS` | `-1.4 dBFS`（零削波；SoundCraft 报告 `-1.38 dBFS`） |
| `session.audio_health` | — | `healthy: true`, `issue_count: 0`, `4 clips` |

## 4. 对照“类似 FL Studio 的成熟方案”的坦诚评估

- **优势（明显优于手搓 NumPy DSP）**：
  - 官方原生提供 **Linux `aarch64` 零依赖 CLI**、桌面 GUI 及 **WebAssembly 浏览器版**（`soundcraft-web-0.21.0.zip`）。
  - 485 条命令 + 原生 MCP + 可复现 `.scraft` 文本工程，非常契合 AI Agent 无头混音/母带工作流。
  - 31 个内置 DSP 插件与真实总线/Aux/Master 路由可用，120s 多轨 Bounce 仅需 ~8s，响度计量与 FFmpeg `ebur128` 高度一致。
- **局限（与成熟 FL Studio 的差距）**：
  - 状态仍为 **pre-alpha**，界面与工作流模仿的是 **Pro Tools（Edit/Mix 双窗口）**，**并非 FL Studio 的 Pattern / Step Sequencer 范式**。
  - 若想看 ArtCraft 同家族里真正面向 **Beats / Pattern / Song**（更接近 FL Studio）的开源纯 Rust 兄弟项目，可关注 [`storytold/loopcraft`](https://github.com/storytold/loopcraft)。
  - 若追求工业级成熟度、商业音色库与插件生态，主力制作仍建议桌面版 **FL Studio / Ableton Live**（Win/macOS），或在本机 Linux ARM64 上配合 **REAPER (`aarch64`) + 原生 VST3（如 `lsp-plugins-vst3` / `dragonfly-reverb-vst3`）**。
