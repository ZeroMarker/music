# 《体面》（于文文）DJ 混音测试 — timian-dj

用本地工具 [cuebox](https://github.com/ZeroMarker/cuebox)（`/home/ubuntu/cuebox/.venv/bin/cue`）完成：多来源搜索变体 → 导入候选 DJ 版本 → 分析 BPM/hook/响度 → 剪辑测试段并校验 → 上传成品到 PikPak `Music` 文件夹。

## 来源轨道（cuebox 导入）

| 代号 | cuebox ID | 标题 / 作者 | 时长 | 检测 BPM | Hook 窗口 | 响度 / 峰值 | 审计 |
|---|---|---|---|---|---|---|---|
| `dj-remix` | `soundcloud:557650143` | 于文文 Kelly Yu - 体面DJ Remix (Breakbeat）— Handoko limz | 280.9s | 74.07（kick_180hz，offset 0.38s，drift -0.29s） | 56–71s（建议高光 52–220s） | -9.8 LUFS / +0.8 dBFS，LRA 2.0 | WARN（削波风险、动态紧） |
| `atomix-remix` | `soundcloud:2121465234` | Kelly Yu - Ti Mian 体面 (Atomix & ElvisK Remix) | 141.2s | 170（offset 0.02s，drift +0.03s） | 95–110s | -5.4 LUFS / +2.9 dBFS，LRA 7.8 | REJECT（严重削波/brickwall） |
| `original` | `soundcloud:378597521` | Ti Mian - 体面 - 于文文 — Trường. | 282.8s | 170（双倍拍感，offset 0.111s，drift 0.0s） | 212–227s（建议高光 64–232s） | -10.5 LUFS / +1.1 dBFS | WARN |

- 源文件缓存于 `~/.cuebox/media/`；分析结果持久化在 `~/.cuebox/library.db`。
- 未能导入的候选：`soundcloud:1703564052` 与 `soundcloud:2289680024`（DJ.Lee 版）为 DRM 保护；`youtube:nKvSbBXNSTs`（DJ版）被 yt-dlp 机器人验证拦截。
- `dj-remix` 与 `soundcloud:869538133` 为同 `work_id`、同长度，判断为同一录音转载。
- 版权：均为 SoundCloud UGC 上传，cuebox 记录的 license_note 为“商业分发前需核实作者权利”。

## 成品（本目录，命名规范 `timian-<来源>-<段落><时长>.wav`）

全部为 PCM s16le / 44.1kHz 立体声，单遍静态增益归一化到 -14 LUFS；时长与响度已用 ffprobe + ffmpeg ebur128 实测。

| 文件 | 来源 | 起点 | 时长 | 淡入/淡出 | 增益 | 实测 |
|---|---|---|---|---|---|---|
| `timian-dj-remix-hook15.wav` | dj-remix | 56.273s（hook+拍对齐） | 15.000s | 0.3 / 1.5s | -4.3 dB | -14.0 LUFS |
| `timian-dj-remix-hook30.wav` | dj-remix | 56.273s（hook+拍对齐） | 30.000s | 0.5 / 2.0s | -4.2 dB | -14.0 LUFS |
| `timian-dj-remix-highlight60.wav` | dj-remix | 52.223s（高光起点+拍对齐） | 60.000s | 1.0 / 3.0s | -4.3 dB | -14.0 LUFS |
| `timian-atomix-remix-hook15.wav` | atomix-remix | 94.961s（hook+拍对齐） | 15.000s | 0.3 / 1.5s | -9.5 dB | -14.0 LUFS |
| `timian-original-hook15.wav` | original | 211.876s（hook+拍对齐） | 15.000s | 0.3 / 1.5s | -5.8 dB | -14.0 LUFS |

备注：`atomix-remix` 源母带已严重削波，归一化只能降低电平，音质劣于 `dj-remix`，仅作对照。

## 复现方式

```bash
cd /home/ubuntu/cuebox

# 搜索与变体
.venv/bin/cue search "体面 于文文" --limit 10
.venv/bin/cue search "体面 DJ" --variant remix --limit 10
.venv/bin/cue versions soundcloud:557650143

# 导入与分析
.venv/bin/cue import soundcloud:557650143 /home/ubuntu/music/timian-dj
.venv/bin/cue import soundcloud:2121465234 /home/ubuntu/music/timian-dj
.venv/bin/cue import soundcloud:378597521  /home/ubuntu/music/timian-dj
.venv/bin/cue analyze soundcloud:557650143

# 剪辑（示例：DJ 版 15s hook）
.venv/bin/cue clip soundcloud:557650143 \
  -o /home/ubuntu/music/timian-dj/timian-dj-remix-hook15.wav \
  --hook --duration 15 --fade-in 0.3 --fade-out 1.5 --lufs -14 --align-beat

# 校验
ffprobe -v error -show_entries format=duration,size <file.wav>
ffmpeg -nostdin -i <file.wav> -filter_complex ebur128 -f null -
```

## PikPak 上传

- 文件夹：`Music/timian-dj`（ID `VP9QRvMjidOGruz9yUQ0cfXBo2`，按项目分组，与 `yuai-dj` 并列）
- 上传方式：`pikpak upload <file> -p <folderID> -w -F json`。云端只存音频成品（5 个 WAV），文档与脚本只保留在本地/git，不上传 PikPak。
