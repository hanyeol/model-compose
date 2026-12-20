# `talking-head`

Animate a single portrait image to speak along with a driving audio clip (optionally with a text/emotion prompt). Custom families: `sadtalker`, `hallo2`, `hallo3`, `echomimic`, `float`, `sonic`. **All six require `runtime: virtualenv`**.

---

### SadTalker

Tencent's 2023 GAN + 3DMM talking-head pipeline (`vinthony/SadTalker`). Pick it when you want the fastest, lightest baseline — small, well-studied, reliable on a single 24 GB card. `preprocess: full` + `still: true` animates only the mouth and freezes head pose.

- **Checkpoints**: `vinthony/SadTalker` (preset `v0.0.2-256`; switch to `v0.0.2-512` for a 512×512 render at ~4× the VRAM/latency).
- **Format / Driver**: `safetensors` / `custom` (`sadtalker`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~6-8 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: talking-head
    driver: custom
    family: sadtalker
    preset: v0.0.2-256
    preprocess: full
    model: vinthony/SadTalker
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      audio: ${input.audio as audio}
      params:
        still: ${input.still as boolean | true}
        enhancer: ${input.enhancer as select/gfpgan,RestoreFormer | gfpgan}
        expression_scale: ${input.expression_scale as number | 1.0}
        pose_style: ${input.pose_style as integer | 0}
  ```

---

### Hallo2

Fudan's diffusion-based long-form talking-head pipeline, bundling SD 1.5 base + motion module + wav2vec + face analysis + audio separator inside the single `fudan-generative-ai/hallo2` snapshot. Pick it when you need higher-resolution, longer clips than SadTalker, with explicit pose/face/lip conditioning weights.

- **Checkpoints**: `fudan-generative-ai/hallo2`
- **Format / Driver**: `safetensors` / `custom` (`hallo2`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~8-10 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: talking-head
    driver: custom
    family: hallo2
    model: fudan-generative-ai/hallo2
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      audio: ${input.audio as audio}
      params:
        pose_weight: ${input.pose_weight as number | 1.1}
        face_weight: ${input.face_weight as number | 1.1}
        lip_weight: ${input.lip_weight as number | 1.1}
        face_expand_ratio: ${input.face_expand_ratio as number | 1.2}
        inference_steps: ${input.inference_steps as integer | 40}
        cfg_scale: ${input.cfg_scale as number | 3.5}
  ```

---

### Hallo3

Fudan's DiT-based talking-head on top of the CogVideoX SAT weights, bundled in `fudan-generative-ai/hallo3`. Supports an optional text prompt for scene/style guidance on top of the audio conditioning. Pick it over Hallo2 when you want DiT-grade quality and a text channel — the trade-off is a heavier diffusion stack.

- **Checkpoints**: `fudan-generative-ai/hallo3`
- **Format / Driver**: `safetensors` / `custom` (`hallo3`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~8-10 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: talking-head
    driver: custom
    family: hallo3
    model: fudan-generative-ai/hallo3
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      audio: ${input.audio as audio}
      params:
        prompt: ${input.prompt | ""}              # optional text guidance
        inference_steps: ${input.inference_steps as integer | 50}
        guidance_scale: ${input.guidance_scale as number | 6.0}
        audio_guidance_scale: ${input.audio_guidance_scale as number | 3.0}
        resolution: ${input.resolution as integer | 480}
  ```

---

### EchoMimic

Alibaba / Ant Group's diffusion-based portrait pipeline conditioned on audio + face mask (`BadToBest/EchoMimic`). `v1` is portrait-only; `v2` switches to the half-body EchoMimicV2 bundle. Pick it when you want an SD 1.5-backed talking-head model with configurable context chunking.

- **Checkpoints**: `BadToBest/EchoMimic` (preset `v1`), `BadToBest/EchoMimicV2` (preset `v2`)
- **Format / Driver**: `safetensors` / `custom` (`echomimic`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv` (upstream expects `src/`-layout imports; the install step rewrites this in place).
- **Demands (estimated)**: ~8-10 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: talking-head
    driver: custom
    family: echomimic
    preset: v1   # or `v2` for half-body EchoMimicV2
    model: BadToBest/EchoMimic
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      audio: ${input.audio as audio}
      params:
        width: ${input.width as integer | 512}
        height: ${input.height as integer | 512}
        inference_steps: ${input.inference_steps as integer | 30}
        cfg_scale: ${input.cfg_scale as number | 2.5}
        context_frames: ${input.context_frames as integer | 12}
        context_overlap: ${input.context_overlap as integer | 3}
  ```

---

### FLOAT

DeepBrain AI's flow-matching talking-head model (`yuvraj108c/float`) with explicit emotion labels. The `S2E` sentinel runs upstream's speech-to-emotion head; otherwise force an emotion from the fixed label set. Pick it when you need emotion-aware output on top of audio conditioning.

- **Checkpoints**: `yuvraj108c/float` (mirrors DeepBrain AI weights alongside wav2vec2-base-960h and the S2E emotion head).
- **Format / Driver**: `safetensors` / `custom` (`float`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv` (setup step wraps `models/` + `options/` + `generate.py` into a `float_talker` package).
- **Demands (estimated)**: ~6-8 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: talking-head
    driver: custom
    family: float
    model: yuvraj108c/float
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      audio: ${input.audio as audio}
      params:
        emotion: ${input.emotion as select/S2E,happy,sad,angry,fear,disgust,surprise,neutral | S2E}
        inference_steps: ${input.inference_steps as integer | 10}
        cfg_scale: ${input.cfg_scale as number | 2.0}
        a_cfg_scale: ${input.a_cfg_scale as number | 2.0}
        e_cfg_scale: ${input.e_cfg_scale as number | 1.0}
        crop: ${input.crop as boolean | true}
  ```

---

### Sonic

Tencent's SVD-based talking-head pipeline (`LeonJoe13/Sonic`) with global audio perception on top of the Stable Video Diffusion backbone, fast inference at ~25 steps. Pick it when you want SVD-grade motion quality; the repo ships only Sonic's weights, and the service fetches SVD-XT and whisper-tiny on first run.

- **Checkpoints**: `LeonJoe13/Sonic` (+ SVD-XT base + whisper-tiny, auto-fetched on first run).
- **Format / Driver**: `safetensors` / `custom` (`sonic`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv` (upstream mixes a root-level `sonic.py` with a `src/` package; install-time rewrites must not leak into the controller).
- **Demands (estimated)**: ~8-10 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: talking-head
    driver: custom
    family: sonic
    model: LeonJoe13/Sonic
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      audio: ${input.audio as audio}
      params:
        dynamic_scale: ${input.dynamic_scale as number | 1.0}
        inference_steps: ${input.inference_steps as integer | 25}
        min_resolution: ${input.min_resolution as integer | 512}
        keep_resolution: ${input.keep_resolution as boolean | false}
  ```
