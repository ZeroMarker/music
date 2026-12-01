# ambient — Nocturne in A Minor (90 BPM Prototype)

基于路线 A（`score.json` + `score.mid` + 纯离线渲染）构建的首个原创氛围电子乐原型，对应 [CODE_TO_MUSIC_COMPARISON.md](../CODE_TO_MUSIC_COMPARISON.md) 中的 90 BPM 规格。

## 结构与参数

- **默认参数**：`90 BPM`、`4/4`、`A_minor`、`seed=42`
- **时长**：22 小节 = 88 拍（演奏窗口 `58.67 s` + 混响尾音 `1.33 s` = `60.0 s`）
- **四段式**：`intro`（1–4 小节）→ `development`（5–12 小节）→ `climax`（13–18 小节）→ `outro`（19–22 小节，以 `E7 → Am` 收束）

## 生成与渲染

```bash
# 1. 生成 score.json（可调 --bpm / --key / --seed）
python3 ambient/compose.py

# 2. 从 score.json 生成标准 MIDI（供 FluidSynth 与 DAW 使用）
npm run score:midi -- ambient

# 3. 使用共享 Python DSP 离线渲染 44.1 kHz 立体声 WAV
.venv/bin/python scripts/render_python.py --project ambient

# 4. 使用 FluidSynth 渲染参考版（需安装 fluidsynth 与 fluid-soundfont-gm）
MUSIC_PROJECT_DIR=ambient npm run render:fluidsynth
```
