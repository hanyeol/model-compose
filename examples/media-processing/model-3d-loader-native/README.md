# Model 3D Loader (Native) Example

This example loads 3D model files into the pipeline as a `Model3DStreamResource`, preserving the source format untouched.

## Overview

`model-3d-loader` is the pipeline entry point for 3D assets — the counterpart to `document-loader` for PDFs, `subtitle-loader` for subtitle tracks, and `music-score-loader` for MIDI/MusicXML. The loader resolves the source (path, URL, upload stream, or raw bytes) into a `Model3DStreamResource` tagged with the source's native format. **It does not re-encode.** Chain `model-3d-converter` after the loader when you need to change formats.

Use this component to:

1. **Feed AI pipelines**: Hand off a 3D asset to downstream components without lossy intermediate conversion.
2. **Accept arbitrary sources**: Resolve local paths, remote URLs, multipart uploads, or raw byte payloads into a single uniform resource shape.
3. **Compose with datasets**: Point `source` at a list of asset paths and get a batched list of resources back.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- No third-party library required — the loader does not parse or re-encode the asset.
- No GPU required.

### Driver

The native driver only resolves the source into a `Model3DStreamResource` with the source's extension used as the format tag. Any file you send through is passed along as-is; downstream consumers decide which formats they can read.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Load whatever the user sends; the output preserves the source format
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "file=@/path/to/model.obj" \
     -F 'input={"file": "@file"}' \
     -o output.obj

   # Spool from a format-less stream — provide `format` as an input hint
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "file=@/path/to/model.bin" \
     -F 'input={"file": "@file", "format": "glb"}' \
     -o output.glb
   ```

   **Using Web UI:**
   - Open http://localhost:8081
   - Upload a 3D model file
   - Click "Run Workflow"

## Configuration Reference

### Component Fields

| Field    | Description                                                          | Default  |
|----------|----------------------------------------------------------------------|----------|
| `type`   | Must be `model-3d-loader`.                                           | —        |
| `driver` | Must be `native` (or omitted — `native` is the default driver).      | `native` |

### Action Fields

| Field        | Description                                                                                                 | Default |
|--------------|-------------------------------------------------------------------------------------------------------------|---------|
| `source`     | 3D model source (path, URL, upload stream, or raw bytes). Lists are batched.                                | —       |
| `format`     | Optional input format hint used when the source stream has no detectable extension; the loader does not convert. | —       |
| `batch_size` | Number of sources processed per batch when the input is a list.                                             | `1`     |

## Notes

- **No re-encoding**: The loader never transforms the asset's bytes. The returned resource's `format` tag is the detected source extension (or the `format` hint when the extension is unavailable).
- **Format change**: Chain `model-3d-converter` after the loader to convert between formats (`glb` ↔ `obj`, STEP → mesh, LAS ↔ E57, etc.).
- **Chaining example**: `model-3d-loader` → `model-3d-converter` (format change) → `model-3d-renderer` (image preview) is a common pipeline when previewing user-uploaded 3D assets.
