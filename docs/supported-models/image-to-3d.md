# `image-to-3d`

Custom families: `anigen`, `pixal3d`, `pixal3d-mv`, `world-mirror`, `map-anything`, `hi3d`, `triposplat`, `idol`. **All eight require `runtime: virtualenv`**. Pick `anigen` for rigged characters, `pixal3d` / `pixal3d-mv` for PBR meshes (single-view or posed multi-view), `world-mirror` for scene-scale Gaussian-splat reconstruction, `map-anything` for metric point-cloud + camera reconstruction, `triposplat` or `idol` for 3DGS, and `hi3d` to refine a coarse mesh another component produced.

---

### AniGen

VAST-AI's SIGGRAPH 2026 model that generates a rigged, animation-ready 3D asset (mesh + skeleton + skin weights) from a single image via unified "S^3 Fields". Pick it when you need an asset you can drop into an animation pipeline, not just a static mesh.

- **Checkpoints**: `VAST-AI/AniGen`
- **Format / Driver**: `safetensors` / `custom` (`anigen`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~12-16 GB VRAM
- **License**: MIT (repo may be gated - accept the license on HuggingFace first)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: anigen
    model: VAST-AI/AniGen
    device: cuda
    runtime: virtualenv
    ss_variant: solo    # solo | epic | duet
    slat_variant: auto  # auto | control
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      seed: ${input.seed as integer}
      return_mesh: ${input.return_mesh as boolean | true}
      return_skeleton: ${input.return_skeleton as boolean | true}
      params:
        cfg_scale_ss: ${input.cfg_scale_ss as number | 7.5}
        cfg_scale_slat: ${input.cfg_scale_slat as number | 3.0}
        ss_steps: ${input.ss_steps as integer | 25}
        slat_steps: ${input.slat_steps as integer | 25}
        texture_size: ${input.texture_size as integer | 1024}
  ```

---

### Pixal3D

TencentARC's SIGGRAPH 2026 pixel-aligned image-to-3D model. Back-projects the input image into 3D so the front of the mesh matches the photo 1:1, with full PBR materials in the output GLB. `low_vram: true` offloads stage models to CPU and pulls peak VRAM from ~18 GB down to ~10-12 GB at the cost of latency.

- **Checkpoints**: `TencentARC/Pixal3D`
- **Format / Driver**: `safetensors` / `custom` (`pixal3d`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~18 GB VRAM default, ~10-12 GB with `low_vram: true`
- **License**: Apache-2.0 (rembg step pulls gated `briaai/RMBG-2.0` - accept its license first)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: pixal3d
    model: TencentARC/Pixal3D
    device: cuda
    runtime: virtualenv
    low_vram: false
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      seed: ${input.seed as integer}
      params:
        mesh_scale: ${input.mesh_scale as number | 1.0}
        ss_sampling_steps: ${input.ss_sampling_steps as integer | 12}
        shape_slat_sampling_steps: ${input.shape_slat_sampling_steps as integer | 12}
        tex_slat_sampling_steps: ${input.tex_slat_sampling_steps as integer | 12}
        texture_size: ${input.texture_size as integer | 4096}
  ```

---

### Pixal3D MV

Multi-view variant of Pixal3D loaded from the same `TencentARC/Pixal3D` repo via `pipeline_mv.json`. Takes a posed image array plus a transform matrix per view and fuses them into a single GLB mesh. Frame 0 defines the canonical frame (camera at `(0, -d, 0)` looking at origin, world +Z up); other views pose relative to it.

- **Checkpoints**: `TencentARC/Pixal3D` (multi-view variant via `pipeline_mv.json`)
- **Format / Driver**: `safetensors` / `custom` (`pixal3d-mv`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~18 GB VRAM default, ~10-12 GB with `low_vram: true`
- **License**: Apache-2.0 (same gated `briaai/RMBG-2.0` dependency)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: pixal3d-mv
    model: TencentARC/Pixal3D
    device: cuda
    runtime: virtualenv
    low_vram: false
    max_concurrent_count: 1
    action:
      image: ${input.image as image[]}
      transform_matrix: ${input.transform_matrix}
      camera_angle_x: ${input.camera_angle_x as number}
      params:
        ss_sampling_steps: ${input.ss_sampling_steps as integer | 12}
        shape_slat_sampling_steps: ${input.shape_slat_sampling_steps as integer | 12}
        tex_slat_sampling_steps: ${input.tex_slat_sampling_steps as integer | 12}
        texture_size: ${input.texture_size as integer | 4096}
  ```

---

### WorldMirror 2.0

Tencent HY-World 2.0's feed-forward reconstruction head (ICML 2026). Takes multi-view images (or a video) and predicts 3D Gaussian splats, point cloud, cameras, depth, and normals in a single pass. Scene-scale, not object-scale - use this when you want a full 3D scene, not a mesh. Casting `precision: bfloat16` is recommended on 24 GB consumer GPUs.

- **Checkpoints**: `tencent/HY-World-2.0` (narrowed to `HY-WorldMirror-2.0` subfolder automatically)
- **Format / Driver**: `safetensors` / `custom` (`world-mirror`)
- **Devices**: CUDA (RTX 4090 at bf16; H100/A100 at fp32)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~20 GB VRAM at bf16, higher at fp32 or many input views
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: world-mirror
    model: tencent/HY-World-2.0
    device: cuda
    runtime: virtualenv
    # precision: bfloat16
    disable_heads: []
    max_concurrent_count: 1
    action:
      image: ${input.image as image[]}
      return_gaussians: ${input.return_gaussians as boolean | true}
      return_points: ${input.return_points as boolean | true}
      return_cameras: ${input.return_cameras as boolean | true}
      params:
        target_size: ${input.target_size as integer | 952}
        apply_sky_mask: ${input.apply_sky_mask as boolean | true}
        compress_pts_max_points: ${input.compress_pts_max_points as integer | 2000000}
        compress_gs_max_points: ${input.compress_gs_max_points as integer | 5000000}
  ```

---

### MapAnything

Meta's feed-forward metric 3D reconstructor. One transformer forward pass over a set of unposed images regresses world-frame pointmaps, intrinsics, cam2world poses, Z-depth, and pixel confidence — all at real-world scale. Scene-scale like WorldMirror, but biased to **metric point cloud + cameras** rather than Gaussian splats; ideal when downstream steps want measurements or alignment across scenes. Default repo is the Apache-2.0 variant; swap to `facebook/map-anything` for the headline CC-BY-NC checkpoint.

- **Checkpoints**: `facebook/map-anything-apache` (default), `facebook/map-anything`, `-v1` variants
- **Format / Driver**: `safetensors` / `custom` (`map-anything`)
- **Devices**: CUDA (Ampere+ recommended for bf16)
- **Runtime**: `virtualenv` (installs `mapanything` from the GitHub repo via `pip install -e .`)
- **Demands (estimated)**: ~12-16 GB VRAM for 4-8 views at default resolution with `memory_efficient_inference: true` and `amp_dtype: bf16`
- **License**: Apache-2.0 (`-apache` checkpoints); CC-BY-NC-4.0 (headline checkpoints)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: map-anything
    model: facebook/map-anything-apache  # or facebook/map-anything (CC-BY-NC)
    device: cuda
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image[]}
      return_points: ${input.return_points as boolean | true}
      return_cameras: ${input.return_cameras as boolean | true}
      return_depth: ${input.return_depth as boolean | false}
      return_confidence: ${input.return_confidence as boolean | false}
      params:
        amp_dtype: ${input.amp_dtype as string | bf16}  # bf16 | fp16 | fp32
        memory_efficient_inference: ${input.memory_efficient_inference as boolean | true}
        apply_confidence_mask: ${input.apply_confidence_mask as boolean | false}
        confidence_percentile: ${input.confidence_percentile as number | 10.0}
  ```

---

### Hi3D v1.0

Hi3D v1.0 (formerly Sparc3D) is a **refinement** model, not a generator. Takes a reference image plus a coarse mesh and sharpens it through successive sparse levels (512 -> 1024 -> 1536). Wire it after another image-to-3d component (`pixal3d`, `anigen`, etc.) that supplies the mesh input.

- **Checkpoints**: `hi3d-official/Hi3Dv1.0`
- **Format / Driver**: `safetensors` / `custom` (`hi3d`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~12-20 GB VRAM depending on `resolution` (512 / 1024 / 1536)
- **License**: Hi3D Open License - MAU 200k/month and revenue $1M/year cap; above that requires a commercial license
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: hi3d
    model: hi3d-official/Hi3Dv1.0
    device: cuda
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      mesh: ${input.mesh as model-3d}  # from another i2.3D component
      seed: ${input.seed as integer}
      params:
        resolution: ${input.resolution as integer | 1024}  # 512 | 1024 | 1536
        num_inference_steps: ${input.num_inference_steps as integer | 25}
  ```

---

### TripoSplat

VAST-AI's single-image to 3D Gaussian splat model (SIGGRAPH 2026). Uses a Density-Sampled Gaussian representation with a user-chosen count up to 262,144. Writes `.ply` (SparkJS / SuperSplat / Three.js compatible) or `.splat` (compact binary). BiRefNet background removal is built in.

- **Checkpoints**: `VAST-AI/TripoSplat`
- **Format / Driver**: `ply` / `splat` / `custom` (`triposplat`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv` (drops two bare top-level inference files next to `mindor` as `triposplat_pipeline/`, isolated to avoid path collisions)
- **Demands (estimated)**: ~8-12 GB VRAM at 262k Gaussians
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: triposplat
    model: VAST-AI/TripoSplat
    device: cuda
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      seed: ${input.seed as integer}
      format: ${input.format as string | ply}  # ply | splat
      params:
        steps: ${input.steps as integer | 20}
        guidance_scale: ${input.guidance_scale as number | 3.0}
        num_gaussians: ${input.num_gaussians as integer | 262144}
        erode_radius: ${input.erode_radius as integer | 1}
  ```

---

### Idol

speridlabs's single-image to 3D Gaussian splat model. Flow-matching DiT + octree + Gaussian decoders with a user-chosen count up to 1,048,576 — the 1M ceiling is useful for hair, foliage, and soft silhouettes. Writes `.ply` (SparkJS / SuperSplat / Three.js compatible); BiRefNet background removal is built in. `fast: true` swaps in a fused CUDA kernel path (Ampere+, `kernels==0.19.0`) for sub-2 s inference on consumer GPUs.

Two image encoders are gated on Hugging Face (`facebook/dinov3-vith16plus-pretrain-lvd1689m`, `black-forest-labs/FLUX.2-dev`); the YAML below wires them through the role-based `image_encoder` and `vae` fields to ungated byte-identical mirrors so no access request is needed. The `allow_patterns: ["vae/*"]` filter on the FLUX.2 mirror keeps the download to the ~165 MB VAE subfolder instead of pulling the full 32B DiT alongside it.

- **Checkpoints**: `speridlabs/idol` + two encoder mirrors (`bschooled/dinov3-vith16plus-pretrain-lvd1689m`, `unsloth/FLUX.2-dev`)
- **Format / Driver**: `ply` / `custom` (`idol`)
- **Devices**: CUDA (Ampere+ for `fast`; MPS / CPU also work without `fast`)
- **Runtime**: `virtualenv` (installs `idol-sdk` from GitHub; no PyPI release)
- **Demands (estimated)**: ~7-8 GB VRAM at 262k Gaussians; higher at 1M
- **License**: Apache-2.0 (code) + speridlabs upstream research license (weights)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-3d
    driver: custom
    family: idol
    model: speridlabs/idol
    device: cuda
    runtime: virtualenv
    # Swap the two gated encoders for ungated mirrors. Encoder dtype lives on the submodule as `precision`.
    image_encoder:
      repository: bschooled/dinov3-vith16plus-pretrain-lvd1689m
      precision: bfloat16   # bfloat16 | float16 | float32
    vae:
      repository: unsloth/FLUX.2-dev
      allow_patterns: ["vae/*"]  # only the ~165 MB VAE subfolder
    optimize: true       # CUDA-only: torch.compile, batched CFG, TF32, cuDNN SDPA
    fast: false          # fused CUDA kernels; requires Ampere+ and kernels==0.19.0
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      seed: ${input.seed as integer}
      params:
        mode: ${input.mode as string | synthetic}  # synthetic | real
        steps: ${input.steps as integer | 50}
        cfg_strength: ${input.cfg_strength as number | 3.0}
        rescale_t: ${input.rescale_t as number | 3.0}
        num_gaussians: ${input.num_gaussians as integer | 262144}  # 32768..1048576
  ```
