# `human-mesh-recovery`

Custom families: `gvhmr` (video -> SMPL-X mesh sequence with gravity-aligned world cameras), `hmr2` (single image -> SMPL mesh). Pick `hmr2` for per-image recovery, `gvhmr` when you need temporal consistency and a world-grounded trajectory from an in-the-wild video.

---

### GVHMR

ZJU3DV's SIGGRAPH Asia 2024 model that regresses world-grounded 4D human motion from monocular video using a Gravity-View coordinate system. Outputs per-frame SMPL-X parameters plus a gravity-aligned camera trajectory; the driver skips its internal YOLO/VitPose when you supply tracker output from an upstream `pose-tracking` component.

- **Checkpoints**: `zju3dv/GVHMR` upstream (mirrored at `camenduru/GVHMR` or `ryanrudes/gvhmr`). SMPL-X neutral `.npz` from `https://smpl-x.is.tue.mpg.de` must be supplied via `smplx_model`
- **Format / Driver**: `pt` / `custom` (`gvhmr`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~3-4 GB VRAM steady-state (scales with batch of frames)
- **License**: MIT (model) + SMPL-X research license (body model)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: human-mesh-recovery
    driver: custom
    family: gvhmr
    device: cuda
    smplx_model: models/smplx  # directory containing SMPLX_NEUTRAL.npz
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      frames: ${input.frames}
      tracks: ${input.tracks}       # per-frame bbox + COCO-17 keypoints from a pose-tracker
      frame_rate: ${input.frame_rate}
      return_joints_3d: ${input.return_joints_3d as boolean | true}
      return_mesh: ${input.return_mesh as boolean | true}
      return_camera: ${input.return_camera as boolean | true}
      params:
        min_confidence: ${input.min_confidence as number | 0.5}
        static_camera: ${input.static_camera as boolean | false}
        focal_length: ${input.focal_length}
        track_id: ${input.track_id}
  ```

---

### HMR2

The fully-transformerized HMR 2.0 backbone from `shubham-goel/4D-Humans` (ICCV 2023). Recovers SMPL parameters from a single image via a ViT encoder + transformer decoder with a learnable SMPL query token; also the per-frame backbone behind the 4D-Humans tracking system. Detectron2 provides the person detector for multi-person recovery.

- **Checkpoints**: `shubham-goel/4D-Humans` -> `hmr2` weights. SMPL neutral `.pkl` from `https://smpl.is.tue.mpg.de` must be supplied via `smpl_model`
- **Format / Driver**: `pt` / `custom` (`hmr2`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: ~2-3 GB VRAM per image
- **License**: MIT (model) + SMPL research license (body model)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: human-mesh-recovery
    driver: custom
    family: hmr2
    model: shubham-goel/4D-Humans
    device: cuda
    smpl_model: models/smpl/basicmodel_neutral_lbs_10_207_0_v1.1.0.pkl
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      max_person_count: ${input.max_person_count as integer | 1}
      return_joints_3d: ${input.return_joints_3d as boolean | true}
      return_mesh: ${input.return_mesh as boolean | true}
      return_metadata: ${input.return_metadata as boolean | true}
      params:
        min_confidence: ${input.min_confidence as number | 0.5}
        rescale_factor: ${input.rescale_factor as number | 2.0}
  ```
