# Image Loader Component

The image loader component ingests image files (`.png`, `.jpg`/`.jpeg`, `.webp`, `.bmp`, `.gif`, `.tiff`, `.ico`) into a pipeline as an `ImageStreamResource`. The `native` driver decodes with Pillow and hands downstream jobs a shareable, fully-materialized image.

Think of it as the image counterpart to `document-loader`, `subtitle-loader`, `music-score-loader`, and `model-3d-loader`: a pipeline entry point that normalizes arbitrary source inputs into a canonical streaming resource.

## Basic Configuration

```yaml
component:
  type: image-loader
  # driver defaults to `native` (Pillow).
  action:
    source: ${input.image as file}
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `image-loader` |
| `driver` | string | `native` | Backend implementation. Currently only `native` (Pillow) is supported. |
| `actions` | array | `[]` | List of load actions |

### Action Configuration

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `source` | file \| file[] \| string \| string[] | **required** | Image source(s) — path, URL, upload stream, raw bytes, data URI, or interpolated variable (e.g. `${input.image as file}`). Lists are batched. |
| `format` | string | `null` | Input format hint (`png`, `jpeg`, `webp`, `bmp`, `gif`, `tiff`, `ico`). Inferred from the source's file extension when omitted; the extension wins when both are present. |
| `batch_size` | integer \| string | `null` | Number of sources processed per batch. When unset, defaults to `1`. |

## Supported Drivers

### Native (Pillow)

Uses [Pillow](https://pillow.readthedocs.io/) to decode images in-process. No external binary. Format coverage follows Pillow — all commonly used raster formats plus animated GIF (first frame).

```yaml
component:
  type: image-loader
  driver: native
  action:
    source: ${input.image as file}
```

**Requires:** `Pillow` (installed automatically on first run).

**Caveats:**

- Animated formats (GIF, animated WebP) are decoded as a single frame — the first.
- EXIF orientation is preserved on the returned `PIL.Image.Image` but not applied automatically. Rotate explicitly via `image-processor` if downstream consumers expect pixel-ordered data.
- Pillow's global `MAX_IMAGE_PIXELS` guard (default ~89 Mpx) raises `DecompressionBombError` on oversized inputs. Adjust at process startup if the pipeline legitimately handles larger images.

## Supported Formats

### Input

| Format | Extension | Native (Pillow) |
|--------|-----------|-----------------|
| PNG | `.png` | ✓ |
| JPEG | `.jpg`, `.jpeg` | ✓ |
| WebP | `.webp` | ✓ |
| BMP | `.bmp` | ✓ |
| GIF | `.gif` | ✓ (first frame) |
| TIFF | `.tiff`, `.tif` | ✓ |
| ICO | `.ico` | ✓ |

### Output

Emitted as an `ImageStreamResource` wrapping a decoded `PIL.Image.Image`. Serialized form (byte stream over HTTP/IPC) uses the detected or hinted `format`.

## Output Format

The action returns an `ImageStreamResource` for a single source, or a list of them when `source` is a list. The resource is `copyable()` — the same decoded PIL image is handed out to every consumer, so sibling jobs can read it concurrently without re-decoding or racing on the source. Downstream jobs consume it as an `image` value:

```yaml
output:
  image: ${output as image}            # streamed bytes
  image: ${output as image;base64}     # base64-encoded string
```

## Integration with Workflows

### Single-file Load

```yaml
workflows:
  - id: load
    job:
      component: loader
      input:
        source: ${input.image as file}
      output:
        image: ${output as image}

components:
  - id: loader
    type: image-loader
    action:
      source: ${input.source}
```

### Share one decoded image across sibling jobs

Reading the same `${input.image as image}` directly from two sibling jobs forces the HTTP upload to be read twice from a shared source — a race that corrupts large uploads (issue #172). Running `image-loader` as a preprocess job gives both downstream jobs a safe, single-read handle to the decoded image:

```yaml
workflows:
  - id: parallel-process
    jobs:
      - id: load
        component: loader
        input:
          source: ${input.image as file}
        output:
          image: ${output as image}

      - id: grayscale
        component: gray
        input:
          image: ${jobs.load.output.image}
        depends_on: [load]
        output:
          image: ${output as image}

      - id: thumbnail
        component: thumb
        input:
          image: ${jobs.load.output.image}
        depends_on: [load]
        output:
          image: ${output as image}

components:
  - id: loader
    type: image-loader
  - id: gray
    type: image-processor
    action:
      method: grayscale
      image: ${input.image as image}
  - id: thumb
    type: image-processor
    action:
      method: resize
      image: ${input.image as image}
      size: [128, 128]
```

### Batch Load

Load several images in one action by passing a list:

```yaml
components:
  - id: loader
    type: image-loader
    action:
      source: ${input.images as file[]}
      batch_size: 4
```

## Best Practices

1. **Use `image-loader` as the single entry point for shared uploads.** When two or more jobs in the same workflow consume `${input.X}` that may resolve to an uploaded file, route it through `image-loader` once and reference `${jobs.<loader>.output}` from the downstream jobs. This replaces the ad-hoc `depends_on` serialization workaround with a materialization step that the graph explicitly owns.
2. **Pass `${input.X as file}`, not raw strings.** The loader uses the stream's `filename` to recover the input extension. Passing a raw string without the `as file` hint can lose the extension, which breaks extension-based format detection.
3. **Chain with `image-processor` / `image-compressor` for transforms.** `image-loader` only decodes; it never re-encodes or transforms. Downstream components do the work.
4. **Set `format` only when the extension is misleading.** The source's extension wins when both `format` and an inferable extension are present, and the loader logs a `DeprecationWarning` on mismatch. Reach for the hint when the source has no filename (raw bytes, memory streams).
