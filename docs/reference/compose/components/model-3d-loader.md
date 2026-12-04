# 3D Model Loader Component

The 3D model loader component ingests 3D asset files (`.glb`, `.gltf`, `.obj`, `.ply`, `.stl`, `.fbx`, `.step`/`.stp`) into a pipeline as a `Model3DStreamResource`. The `native` driver uses trimesh for exchange formats (with `cascadio` for STEP) and re-exports to a format the rest of the pipeline consumes (default `glb`).

Think of it as the 3D counterpart to `document-loader`, `subtitle-loader`, and `music-score-loader`: a pipeline entry point that normalizes arbitrary source inputs into a canonical streaming resource.

## Basic Configuration

```yaml
component:
  type: model-3d-loader
  # driver defaults to `native` (trimesh).
  action:
    source: ${input.file as file}
    format: glb
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `model-3d-loader` |
| `driver` | string | `native` | Backend implementation. Currently only `native` (trimesh) is supported. |
| `actions` | array | `[]` | List of load actions |

### Action Configuration

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `source` | file \| file[] \| string \| string[] | **required** | 3D model source(s) — path, URL, upload stream, raw bytes, or interpolated variable (e.g. `${input.file as file}`). Lists are batched. |
| `format` | string \| string[] | `glb` | Output format emitted into the pipeline. One of `glb`, `gltf`, `obj`, `ply`, `fbx`, `stl`. |
| `batch_size` | integer \| string | `null` | Number of sources processed per batch. When unset, defaults to `1`. |

## Supported Drivers

### Native (trimesh)

Uses the [trimesh](https://trimsh.org/) Python library to parse and re-export meshes in-process. No external binary. Format coverage follows trimesh: GLB/GLTF/OBJ/PLY/STL/DAE/3MF/OFF and a few others. STEP CAD files (`.step`/`.stp`) are tessellated into meshes on load via the bundled `cascadio` dependency.

```yaml
component:
  type: model-3d-loader
  driver: native
  action:
    source: ${input.file as file}
    format: glb
```

**Requires:** `trimesh` and `cascadio` (both installed automatically on first run).

**Caveats:**

- `.fbx` export via trimesh is limited to geometry — materials and armatures do not round-trip.
- No animation support — trimesh is geometry-focused. Animation data in the input (keyframes, armatures) is dropped.
- STEP is input-only — neither trimesh nor cascadio can export STEP. The input mesh is tessellated during load and must be emitted as a polygon format (GLB/GLTF/OBJ/PLY/STL).
- trimesh raises `ValueError` if it cannot export the requested format for the loaded mesh type (e.g. STL from a scene with multiple geometries). The driver surfaces this as a clear error.

## Supported Formats

### Input

| Format | Extension | Native (trimesh) |
|--------|-----------|------------------|
| glTF (binary) | `.glb` | ✓ |
| glTF (JSON) | `.gltf` | ✓ |
| Wavefront OBJ | `.obj` | ✓ |
| Polygon File Format | `.ply` | ✓ |
| Stereolithography | `.stl` | ✓ |
| Autodesk FBX | `.fbx` | partial (geometry only) |
| STEP (ISO 10303) | `.step`, `.stp` | ✓ |

### Output

Emitted as one of: `glb`, `gltf`, `obj`, `ply`, `fbx`, `stl`. The default `glb` is self-contained with embedded textures — the smoothest fit for downstream consumers that expect a single file.

## Output Format

The action returns a `Model3DStreamResource` for a single source, or a list of them when `source` is a list. Downstream jobs consume it as a `model-3d` value — streamed binary, spooled file path, or the gradio Model3D viewer:

```yaml
output:
  model_3d: ${output as model-3d}          # streamed binary
  model_3d: ${output as model-3d;path}     # spooled file path
```

## Integration with Workflows

### Single-file Load

```yaml
workflows:
  - id: load
    job:
      component: loader
      input:
        source: ${input.file as file}
        format: ${input.format as select/glb,gltf,obj,ply,fbx,stl | glb}
      output:
        model_3d: ${output as model-3d}

components:
  - id: loader
    type: model-3d-loader
    action:
      source: ${input.source}
      format: ${input.format}
```

### Pipe into AI Refinement

Normalize an arbitrary input into GLB, then feed it into a mesh-consuming model for refinement:

```yaml
workflows:
  - id: load-and-refine
    jobs:
      - id: load
        component: loader
        input:
          source: ${input.file as file}
        output:
          model_3d: ${output as model-3d}

      - id: refine
        component: hi3d
        input:
          model_3d: ${jobs.load.output.model_3d}
          image: ${input.reference_image}
        depends_on: [load]
        output:
          model_3d: ${output as model-3d}

components:
  - id: loader
    type: model-3d-loader
  - id: hi3d
    type: model
    task: image-to-3d
    family: hi3d
```

### Batch Load

Load several assets in one action by passing a list:

```yaml
components:
  - id: loader
    type: model-3d-loader
    action:
      source: ${input.files as file[]}
      format: glb
      batch_size: 4
```

## Best Practices

1. **Prefer GLB as the pipeline-internal format**: Self-contained binary with embedded textures — the smoothest handoff for downstream consumers, MCP tool outputs, and 3D viewers.
2. **Pass `${input.file as file}`, not raw bytes**: The loader uses the stream's `filename` to recover the input extension when spooling uploads. Passing raw bytes loses the extension, which breaks extension-based import dispatch.
3. **Chain with converter/renderer for user-upload previews**: `model-3d-loader` → `model-3d-converter` (format normalization) → `model-3d-renderer` (image preview) is a common flow when previewing user-uploaded 3D assets.
