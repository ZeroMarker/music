# 《雨爱》（杨丞琳）DJ 混音测试 — yuai-dj

用本地工具 [cuebox](https://github.com/ZeroMarker/cuebox)（`/home/ubuntu/cuebox/.venv/bin/cue`）完成：多来源搜索变体 → 导入候选 DJ 版本 → 分析 BPM/hook/响度 → 横向选优 → 剪辑测试段并校验 → 上传成品到 PikPak `Music` 文件夹。

## 来源轨道（cuebox 导入）

| 代号 | cuebox ID | 标题 / 作者 | 时长 | 检测 BPM | Hook 窗口 | 响度 / 峰值 | 审计 |
|---|---|---|---|---|---|---|---|
| `dj` | `soundcloud:2304871802` | 杨丞琳 - 雨爱 dj降调 — MinhNhatz | 197.0s | 121.6（offset 0.413s，drift 0.0s） | 27–42s | -9.8 LUFS / +0.4 dBFS，LRA 3.8 | WARN（峰值风险、动态偏紧）✅ 胜出 |
| `qunn-remix` | `soundcloud:2260423682` | 雨爱 \| Mưa Tình Yêu x Lightning Moment Remix \| Hot TikTok Douyin DJ — Qunn ♪ | 197.2s | 140.8（offset 0.04s，drift +0.208s） | 112–127s | -7.6 LUFS / +2.6 dBFS，LRA 2.1 | WARN（削波风险、平坦动态） |
| `danh-dj` | `soundcloud:2255672810` | 雨爱《雨爱DJ》 — DanhTaiRaXiu， Rainie Yang | 197.1s | 140.8（offset 0.03s，drift -0.208s） | 29–44s | -7.3 LUFS / +1.1 dBFS，LRA 2.2 | REJECT（brickwall） |
| `original` | `soundcloud:1187831326` | 雨爱 — eugenecrh | 234.1s | 160（双倍拍感，offset 0.227s，drift 0.0s） | 163–178s（建议高光 44–212s） | -9.4 LUFS / +1.1 dBFS，LRA 7.9 | WARN |

选优结论：三个约 197s 的 DJ 上传疑似同一 DJ 编辑的流传版本，其中“dj降调”版峰值最低（+0.4 dBFS）、动态范围最好（LRA 3.8）、拍漂移为 0，作为胜出来源；其余两版母带削波更重。

- 源文件缓存于 `~/.cuebox/media/`；分析结果持久化在 `~/.cuebox/library.db`。
- 变体谱系（`versions soundcloud:2260423682`）关联原曲上传 `soundcloud:1187831326`（234.1s）与短版 `soundcloud:2237494481`（118.0s）。
- 版权：均为 SoundCloud UGC 上传，cuebox 记录的 license_note 同《体面》项目（商业分发前需核实作者权利）。

## 成品（本目录，命名规范 `yuai-<来源>-<段落><时长>.wav`）

全部为 PCM s16le / 44.1kHz 立体声，单遍静态增益归一化到 -14 LUFS；时长与响度已用 ffprobe + ffmpeg ebur128 实测。

| 文件 | 来源 | 起点 | 时长 | 淡入/淡出 | 增益 | 实测 |
|---|---|---|---|---|---|---|
| `yuai-dj-hook15.wav` | dj | 27.058s（hook+拍对齐） | 15.000s | 0.3 / 1.5s | -4.8 dB | -14.0 LUFS |
| `yuai-dj-hook30.wav` | dj | 27.058s（hook+拍对齐） | 30.000s | 0.5 / 2.0s | -4.7 dB | -14.0 LUFS |
| `yuai-dj-highlight60.wav` | dj | 27.058s（--start 27 +拍对齐） | 60.000s | 1.0 / 3.0s | -4.7 dB | -14.0 LUFS |
| `yuai-qunn-remix-hook15.wav` | qunn-remix | 112.114s（hook+拍对齐） | 15.000s | 0.3 / 1.5s | -7.2 dB | -14.0 LUFS |
| `yuai-original-hook15.wav` | original | 162.977s（hook+拍对齐） | 15.000s | 0.3 / 1.5s | -6.5 dB | -14.0 LUFS |

## 原创混音版（在原曲上重混，非现成 Remix 剪辑）

`build_yuai_dj_mix.py`（numpy 合成鼓组）：原曲按 80→122 BPM 不变调变速（rubberband，cuebox 160 为双倍频检测折半）→ 截取原 40s 起的高光段，做 64 小节编排：Intro（LP 渐开）→ Build（镲+riser）→ Drop1（四拍鼓+拍手+开镲+侧链呼吸）→ Break（鼓退、人声段）→ Final Drop（+16分沙锤）→ Outro（滤波关闭淡出）→ 两遍 loudnorm 母带。分轨在 `stems/`（`yuai_music.wav` / `yuai_drums.wav` / `yuai_fx.wav`，及变速原曲 `yuai_original_122.wav`、未归一化预混 `yuai_premix.wav`）。

| 文件 | 说明 | 实测 |
|---|---|---|
| `yuai-djmix-full.wav` | 125.9s，64 小节 @122 BPM，48kHz/24bit | -14.0 LUFS，峰值 -1.4 dBFS；cuebox 复检 BPM 122.0、漂移 0.0、审计 PASS |
| `yuai-djmix-full.mp3` | 同上试听版（libmp3lame -q:a 2） | 2.8 MB |

分轨 RMS（dB）：intro 音乐 -15.8 / 鼓组无；build -13.5 / -17.3；drop1 -14.9 / -12.9；break -13.5 / 无；final -13.5 / -12.9；outro -19.5 / -19.6。

### Synkopa 渲染版（同分轨经 Synkopa 混音台）

把上述 python 分轨放进 Synkopa 工程再混一版（流程同 `canon-river/synkopa-try`）：`synkopa new --template empty` → `script build_yuai_synkopa.txt`（122 BPM、3 轨导入、Strip EQ + 鼓组 comp/sat + Reverb Aux 发送、Master 自动母带）→ `render --from 0 --to 256`。工程 `yuai-djmix.synkopa`（28 KB，仅引用分轨路径）。

| 文件 | 说明 | 实测 |
|---|---|---|
| `yuai-synkopa.wav` | Synkopa 渲染，125.9016s，48kHz/24bit | -13.4 LUFS（master-listen 预测值一致），峰值 -1.5 dBFS，cuebox 复检 BPM 122.0、漂移 0.0、审计 PASS |
| `yuai-synkopa.mp3` | 同上试听版（192 kbps） | 2.9 MB |

注：Synkopa 版比 python 版（-14.0 LUFS）响 0.6 LU，两者峰值均安全。

## 复现方式

```bash
cd /home/ubuntu/cuebox

# 搜索与变体
.venv/bin/cue search "雨爱" --limit 10
.venv/bin/cue search "雨爱 DJ" --limit 10
.venv/bin/cue versions soundcloud:2260423682

# 导入与分析
.venv/bin/cue import soundcloud:2304871802 /home/ubuntu/music/yuai-dj
.venv/bin/cue import soundcloud:2260423682 /home/ubuntu/music/yuai-dj
.venv/bin/cue import soundcloud:2255672810 /home/ubuntu/music/yuai-dj
.venv/bin/cue import soundcloud:1187831326 /home/ubuntu/music/yuai-dj
.venv/bin/cue analyze soundcloud:2304871802

# 剪辑（示例：降调版 15s hook）
.venv/bin/cue clip soundcloud:2304871802 \
  -o /home/ubuntu/music/yuai-dj/yuai-dj-hook15.wav \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat

# 校验
ffprobe -v error -show_entries format=duration,size <file.wav>
ffmpeg -nostdin -i <file.wav> -filter_complex ebur128 -f null -
```

一键脚本：`build_yuai_dj.sh`（含 PikPak 上传，同名跳过）。

## PikPak 上传

- 文件夹：`Music`（根目录，ID `VP9N-1MuHtiLQJVNNmCSGU2Ho2`，与 `timian-dj` 共用）
- 上传方式：`pikpak upload <file> -p <folderID> -w -F json`，本目录与云端文件名一一对应。
