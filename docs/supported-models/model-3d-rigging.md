# `model-3d-rigging`

Custom family: `unirig`. Takes an existing 3D mesh (OBJ, FBX, GLB, VRM) and auto-generates a skeleton plus per-vertex skin weights, then merges them back onto the source mesh for a fully rigged GLB.

---

### UniRig

VAST-AI's unified auto-rigging model (2025). A single checkpoint handles humans, animals, and general articulated objects — no category flag required. The pipeline runs in three stages: (1) an autoregressive transformer predicts the skeleton, (2) a GNN predicts per-vertex skin weights, (3) a merge step bakes both onto the source mesh and exports a rigged GLB.

- **Checkpoints**: `VAST-AI/UniRig`
- **Format / Driver**: `safetensors` / `custom` (`unirig`)
- **Devices**: CUDA (upstream baseline: 8 GB VRAM)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~8-12 GB VRAM
- **License**: MIT (checkpoints under VAST-AI's HuggingFace repo — accept any gating that may appear)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: model-3d-rigging
    driver: custom
    family: unirig
    device: cuda
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      model_3d: ${input.model_3d as model-3d}
      seed: ${input.seed as integer | 12345}
      return_mesh: ${input.return_mesh as boolean | true}
      return_skeleton: ${input.return_skeleton as boolean | false}
      return_skin: ${input.return_skin as boolean | false}
  ```

**Notes:**
- Pulls the UniRig repo source tree + task YAMLs under a bundled `unirig` package and invokes `src.data.extract`, `run.py`'s predict path, and `src.inference.merge` in-process — no shell orchestration.
- Needs `bpy` (headless Blender via PyPI), `open3d`, `python-box`, `fast-simplification` in the virtualenv; the driver installs them automatically on first run (~15-20 minute cold start).
- `VRM` input requires the VRM Blender add-on, which is not bundled; stick to OBJ / FBX / GLB for out-of-the-box support.
- Serialize with `max_concurrent_count: 1`: every request briefly pins `os.chdir` to the bundled UniRig install root so the task YAMLs' relative `configs/*.yaml` references resolve. Concurrent requests would race the process-global cwd.
