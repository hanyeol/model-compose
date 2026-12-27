# 3D Model Analyzer Component

The 3D model analyzer component measures geometric, topological, and physical properties of a 3D asset — center of mass, bounds, volume, surface area, topology, connected components, convex hull, OBB, inertia, mesh quality, holes, principal axes, curvature, point density, and color stats — without transforming the asset. Use it for asset QA, 3D-printing suitability checks, physics setup, scene budgeting, and any pipeline that needs to *inspect* a model before deciding what to do with it.

For models built by [`model-3d-assembler`](model-3d-assembler.md) it also inspects the assembly: which parts actually engage, overlaps between unconnected parts, degrees of freedom, whether it stands on its own, and how firmly its joints hold.

## Basic Configuration

```yaml
component:
  type: model-3d-analyzer
  driver: native
  action:
    metric: mass-center
    model_3d: ${input.model_3d as model-3d}
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `model-3d-analyzer` |
| `driver` | string | `native` | Analysis backend. Currently: `native` (trimesh-based) |
| `actions` | array | `[]` | List of measurement actions |

### Action Configuration (Common)

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `metric` | string | **required** | Measurement to run (see per-metric sections below) |
| `model_3d` | any | **required** | 3D model source: file path, URL, variable reference, or upload stream |
| `batch_size` | integer | `null` | Number of input models to process in a single batch |
| `output` | string | `null` | Output template applied to the collected result |

Supported metrics: `mass-center`, `bounds`, `volume`, `surface-area`, `topology`, `connected-components`, `convex-hull`, `oriented-bounding-box`, `inertia`, `mesh-quality`, `hole-detection`, `principal-axes`, `curvature`, `point-density`, `color-stats`, and the assembly metrics `engagements`, `interference`, `degrees-of-freedom`, `statics`, `joint-strength`.

### Curvature Metric Fields (`metric: curvature`)

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `radius` | float | `null` | Neighborhood radius used by the discrete curvature integration; defaults to 1% of the bounding-box diagonal |

### Point Density Metric Fields (`metric: point-density`)

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `k` | integer | `1` | Number of nearest neighbors (excluding the point itself) used to estimate local density |

### Assembly Metric Fields (`engagements`, `interference`, `degrees-of-freedom`, `statics`, `joint-strength`)

These read the assembly graph that `model-3d-assembler` stores in the model's glTF scene extras (`mindor_assembly`): instances and their placements, the catalog data of the parts they use, how they were joined, and the connection rules. Lengths are in the catalog's unit.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `rules` | object / string | `null` | Connection rules overriding the ones stored in the model: an object, a YAML/JSON file path or a file (see [model-3d-assembler](model-3d-assembler.md#connection-rules)) |

| Metric | Field | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `interference` | `threshold` | float | `0.05` | Smallest overlap volume (cubic catalog units) reported |
| `degrees-of-freedom` | `friction_locked` | boolean | `false` | Use each joint type's `locked` freedoms (friction holds sliding) instead of `free` (strict) |
| `degrees-of-freedom` | `include_virtual` | boolean | `true` | Count joints the assembly declares `virtual: true` (motion with no physical part behind it) |
| `statics` | `contact_tolerance` | float | rules' `statics.contact_tolerance` (0.3) | Vertices this close to the lowest point count as ground support |

The remaining metrics expose no fields beyond the common ones.

## Input Support Matrix

Not every metric applies to every geometry kind. The loader normalizes the input to a single `Trimesh` or `PointCloud` (scenes are flattened into one geometry with node transforms applied); metrics that require mesh connectivity reject point-cloud inputs.

Before measuring, meshes are welded: coincident vertices are merged on position alone. glTF/GLB exporters duplicate every vertex on a crease (per-face normals) and UV seam, so without welding a closed solid would read as an open mesh and `volume`, `inertia` and the volumetric `mass-center` would come back null. Each scene node is welded on its own, so separate objects that touch (parts of an assembly) stay separate bodies; the primitives of one glTF mesh (one per material) are welded together. Vertex, edge and face counts in `topology` and `mesh-quality` therefore describe the welded mesh. `color-stats` reads the mesh as stored so per-vertex colors are kept.

Welding uses trimesh's absolute merge tolerance (`trimesh.tol.merge`, 1e-8 in file units — 10 nm for glTF, which is in meters). Sliver triangles thinner than that collapse, which can leave a CAD-tessellated part reporting as open.

| Metric | Mesh | Point cloud | Notes |
|--------|------|-------------|-------|
| `mass-center` | ✅ | ✅ | Volumetric center when watertight, else area-weighted centroid; vertex mean on point clouds |
| `bounds` | ✅ | ✅ | |
| `volume` | ✅ (closed) | ❌ | Returns `null` volume when mesh is not `is_volume` (watertight + winding-consistent) |
| `surface-area` | ✅ | ❌ | |
| `topology` | ✅ | ❌ | |
| `connected-components` | ✅ | ❌ | |
| `convex-hull` | ✅ | ✅ | Solidity (input volume / hull volume) requires a closed mesh |
| `oriented-bounding-box` | ✅ | ✅ | |
| `inertia` | ✅ (closed) | ❌ | Returns null tensor when mesh is not a volume |
| `mesh-quality` | ✅ | ❌ | |
| `hole-detection` | ✅ | ❌ | |
| `principal-axes` | ✅ | ✅ | Vertex-based PCA; unweighted |
| `curvature` | ✅ | ❌ | |
| `point-density` | ❌ | ✅ | Requires at least 2 points and `k < point_count` |
| `color-stats` | ✅ | ✅ | Sampled from vertex colors only; texture (UV) colors are ignored |
| `engagements` | assembled model | ❌ | glTF scene written by `model-3d-assembler` |
| `interference` | assembled model | ❌ | Each instance welded on its own; instances that are not closed volumes are listed in `skipped` |
| `degrees-of-freedom` | assembled model | ❌ | Kits are expanded into their member parts |
| `statics` | assembled model | ❌ | Gravity along −`up_axis` of the catalog frame |
| `joint-strength` | assembled model | ❌ | |

## Supported Drivers

### Native (trimesh)

Uses the [trimesh](https://trimsh.org/) Python library for all geometry operations; `scipy.spatial.cKDTree` powers `point-density`. In-process, no external binary.

```yaml
component:
  type: model-3d-analyzer
  driver: native
  action:
    metric: topology
    model_3d: ${input.model_3d as model-3d}
```

**Requires:** `trimesh`, `numpy`, `scipy`, `manifold3d` (boolean overlaps for `interference`), `pyyaml` (rules overrides given as YAML) — Python packages

## Output Format

### Mass Center Output (`metric: mass-center`)

`method` records which rule produced the center: `volumetric` (closed mesh, density-uniform integration), `area-weighted-centroid` (open mesh, triangle-area weighted), or `vertex-mean` (point cloud).

```python
{
  "mass_center":   [0.012, -0.004, 0.5],
  "method":        "volumetric",
  "is_watertight": True,
  "volume":        1.23,
  "bounds":        [[-1.0, -1.0, 0.0], [1.0, 1.0, 1.0]],
  "vertex_count":  18432,
}
```

### Bounds Output (`metric: bounds`)

Axis-aligned bounding box (AABB).

```python
{
  "min":          [-1.0, -1.0, 0.0],
  "max":          [ 1.0,  1.0, 1.0],
  "center":       [0.0, 0.0, 0.5],
  "extents":      [2.0, 2.0, 1.0],
  "diagonal":     3.0,
  "vertex_count": 18432,
}
```

### Volume Output (`metric: volume`)

`volume` is the physically meaningful volume (null unless `is_volume`). `signed_volume` is always the raw integration result — a negative sign indicates inverted face winding.

```python
{
  "volume":                1.2345,
  "signed_volume":         1.2345,
  "is_watertight":         True,
  "is_winding_consistent": True,
  "is_volume":             True,
  "convex_hull_volume":    1.4210,
}
```

### Surface Area Output (`metric: surface-area`)

```python
{
  "area":       6.283,
  "face_count": 36864,
}
```

### Topology Output (`metric: topology`)

`genus` is reported only when the mesh is a single closed orientable manifold (`g = (2 - euler_number) / 2`); otherwise it is `null`.

```python
{
  "vertex_count":          18432,
  "edge_count":            55296,
  "face_count":            36864,
  "is_watertight":         True,
  "is_winding_consistent": True,
  "euler_number":          2,
  "body_count":            1,
  "genus":                 0,
}
```

### Connected Components Output (`metric: connected-components`)

Each component is reported as an independent summary. Shells are kept separate even when not watertight (`only_watertight=False`).

```python
{
  "component_count": 3,
  "components": [
    {"vertex_count": 1200, "face_count": 2396, "is_watertight": True,  "volume": 0.42, "area": 3.14, "extents": [1.0, 1.0, 1.0]},
    {"vertex_count":  800, "face_count": 1588, "is_watertight": True,  "volume": 0.11, "area": 1.57, "extents": [0.5, 0.5, 0.5]},
    {"vertex_count":  500, "face_count":  994, "is_watertight": False, "volume": None, "area": 0.78, "extents": [0.3, 0.6, 0.3]},
  ],
}
```

### Convex Hull Output (`metric: convex-hull`)

`solidity` is `input_volume / hull_volume ∈ (0, 1]`, closer to 1 meaning the shape is nearly convex. Reported as `null` when the input isn't a closed mesh.

```python
{
  "hull_vertex_count": 72,
  "hull_face_count":   140,
  "hull_volume":       1.4210,
  "hull_area":         6.9100,
  "solidity":          0.869,
}
```

### Oriented Bounding Box Output (`metric: oriented-bounding-box`)

PCA-aligned minimal box. `axes` are the box's local axes in world space (unit vectors); `transform` is the full 4×4 pose.

```python
{
  "extents":   [2.1, 1.0, 0.6],
  "center":    [0.0, 0.0, 0.3],
  "axes":      [[0.998, 0.063, 0.0], [-0.063, 0.998, 0.0], [0.0, 0.0, 1.0]],
  "volume":    1.260,
  "transform": [[0.998, -0.063, 0.0, 0.0], [0.063, 0.998, 0.0, 0.0], [0.0, 0.0, 1.0, 0.3], [0.0, 0.0, 0.0, 1.0]],
}
```

### Inertia Output (`metric: inertia`)

Uniform-density inertia tensor computed about the center of mass. Reported only when the mesh is a volume; otherwise all three value fields are `null`.

```python
{
  "is_volume": True,
  "moment_inertia":       [[0.41, 0.0, 0.0], [0.0, 0.41, 0.0], [0.0, 0.0, 0.17]],
  "principal_components": [0.41, 0.41, 0.17],
  "principal_vectors":    [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
}
```

### Mesh Quality Output (`metric: mesh-quality`)

```python
{
  "is_watertight":         True,
  "is_winding_consistent": True,
  "vertex_count":          18432,
  "face_count":            36864,
  "degenerate_face_count": 0,
  "duplicate_face_count":  0,
  "boundary_edge_count":   0,
}
```

### Hole Detection Output (`metric: hole-detection`)

For watertight meshes, hole-related fields are all zeroed out and `hole_perimeters` is empty. Otherwise each boundary loop contributes one perimeter value.

```python
{
  "is_watertight":          False,
  "hole_count":             2,
  "boundary_edge_count":    48,
  "total_boundary_length":  6.14,
  "hole_perimeters":        [4.20, 1.94],
}
```

### Principal Axes Output (`metric: principal-axes`)

Vertex-based PCA (unlike `inertia`'s volumetric principal vectors). Works on point clouds and open meshes.

```python
{
  "center":   [0.0, 0.0, 0.5],
  "axes":     [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
  "variance": [0.72, 0.31, 0.08],
}
```

### Curvature Output (`metric: curvature`)

Discrete mean curvature and discrete Gaussian curvature per vertex, summarized statistically. `radius` reports the integration radius actually used (resolved from the bbox diagonal when the field is omitted).

```python
{
  "radius":       0.032,
  "vertex_count": 18432,
  "mean_curvature": {
    "mean":   0.004,
    "std":    0.012,
    "min":   -0.084,
    "max":    0.112,
    "median": 0.002,
  },
  "gaussian_curvature": {
    "mean":   0.0001,
    "std":    0.0008,
    "min":   -0.0040,
    "max":    0.0052,
    "median": 0.0000,
  },
}
```

### Point Density Output (`metric: point-density`)

kNN distance statistics over the point cloud. `density_per_bbox_volume = point_count / bbox_volume` (null when the cloud is coplanar or degenerate).

```python
{
  "point_count":             500000,
  "k":                       1,
  "mean_nearest_distance":   0.0034,
  "median_nearest_distance": 0.0031,
  "std_nearest_distance":    0.0009,
  "mean_neighbor_distance":  0.0034,
  "bbox_volume":             1.26,
  "density_per_bbox_volume": 396825.4,
}
```

### Color Stats Output (`metric: color-stats`)

Sampled from `vertex_colors` on meshes and `colors` on point clouds. `has_colors: False` means the asset carries only texture-based color (UV + image), which this metric does not sample.

```python
{
  "has_colors":    True,
  "has_alpha":     True,
  "color_count":   18432,
  "channel_count": 4,
  "mean_rgb":      [128.4, 110.2,  96.7],
  "std_rgb":       [ 54.0,  48.1,  42.3],
  "min_rgb":       [  0.0,   0.0,   0.0],
  "max_rgb":       [255.0, 255.0, 253.0],
  "mean_alpha":    255.0,
}
```

### Engagements Output (`metric: engagements`)

A male feature of one instance engages a female feature of another when their kinds form a rule pair and they are coaxial and overlap (segments) or coincide (points). `issues` flags male features the rules' `insertion` checks find missing or too shallow.

```python
{
  "engagement_count": 20,
  "engagements": [
    { "male": "pin_a", "mport": "a", "female": "base_lo", "fport": "h0", "kind": "pin/pin_hole", "overlap": 7.0 },
    { "male": "pin_a", "mport": "b", "female": "base_hi", "fport": "h0", "kind": "pin/pin_hole", "overlap": 7.0 },
    ...
  ],
  "warning_count": 0,
  "issues": [
    { "level": "info", "inst": "knob", "port": "a", "kind": "pin", "issue": "not-inserted",
      "message": "pin is not inserted into any matching feature" },
  ],
}
```

`issue` is `not-inserted` (level from the check's `missing`), `shallow` (total overlap below `min_ratio` × length and no female feature filled) or `short-engagement` (overlap with a given female kind below `min_overlap`).

### Interference Output (`metric: interference`)

Overlap volume of every instance pair whose bounds meet. Pairs that are meant to touch — placement edges, engagements, closure checks, flex contacts — are `fits` (interference fits, snap lips); the others are `collisions`.

```python
{
  "fit_count":       4,
  "collision_count": 0,
  "fits":            [ { "a": "base_lo", "b": "pin_a", "volume": 2.184 }, ... ],
  "collisions":      [],
  "skipped":         [],
}
```

### Degrees of Freedom Output (`metric: degrees-of-freedom`)

Every instance gets a twist in R⁶; each engagement restricts the relative twist of its two instances to the motion its rule allows (`R` turn, `T` slide, `S` ball), declared joints and gear meshes add constraints and grounded instances are fixed. Idle spins of axisymmetric parts (`spin_axis`) about their own axis are removed.

```python
{
  "mobility":        1,                       # remaining degrees of freedom
  "part_mobility":   { "crank": 1, "g8_in": 1, "g24_mid": 1, ... },
  "raw_nullity":     3,
  "idle_removed":    2,
  "modes":           [ [ "ax_in", "bush_in", "g8_in", "crank", "knob", ... ] ],   # instances moving in each mode
  "virtual_joints":  [],
  "mesh_geometry":   [ { "pair": [ "g8_in", "g24_mid" ], "center_distance_error": 0.0 } ],
  "floating":        [],                      # instances joined to nothing
  "joints":          20,
  "friction_locked": True,
  "include_virtual": True,
  "kits":            {},                      # kit instance -> its member instances
}
```

When `mobility` is above 1 the modes are one basis of the free motion; a different basis is equally valid, so compare `mobility` and `part_mobility` rather than the mode lists.

### Statics Output (`metric: statics`)

Mass from the catalog (`mass_g`, or the instance's own `mass_g`), centre of mass from each part's `com_mm`, support from the vertices within `contact_tolerance` of the lowest point. The assembly stands when the centre of mass projects inside the support polygon; `tip_angle_deg` is the smallest tilt that tips it over (negative when it already falls).

```python
{
  "total_mass_g":    19.81,
  "weight_N":        0.194,
  "com":             [ 53.48, 0.0, 16.76 ],
  "com_height":      20.66,
  "ground_z":        -3.9,
  "support_points":  1200,
  "support_parts":   [ "ax_in", "ax_mid", "ax_out", "bush_in", "bush_mid", "bush_out" ],
  "support_polygon": [ [ 20.5, 0.0 ], [ 20.51, -0.26 ], ... ],
  "heavy_parts":     [ { "inst": "g40_out", "part": "3649", "mass_g": 5.524, "basis": "<catalog mass_basis>" }, ... ],
  "mass_unreliable": [],                      # parts whose catalog mass is flagged as an estimate
  "support_area":    318.4,
  "stable":          True,
  "tip_angle_deg":   9.6,
  "tip_margin":      3.5,
  "tip_direction":   [ 0.0, -1.0 ],
}
```

### Joint Strength Output (`metric: joint-strength`)

Strength of every engagement from the rules' `strength.pairs` models, totals per port-type pair, and each instance's friction hold against its own weight.

```python
{
  "joints": [
    { "male": "pin_a", "mport": "a", "female": "base_lo", "fport": "h0", "kind": "pin/pin_hole",
      "pull_N": 35.02, "push_N": 35.02, "torque_Nmm": 16.71, "normal_N": 34.32, "grade": "C", "fit": "friction" },
    ...
  ],
  "by_kind":          { "pin/pin_hole": { "count": 4, "modeled": 4, "pull_N_sum": 140.08, "grade": "C", "fits": { "friction": 4 } } },
  "weakest_hold":     [ { "inst": "base_lo", "part": "32278", "weight_N": 0.0387, "friction_hold_N": 70.04, "ratio": 1808.4 } ],
  "no_friction_hold": [ "ax_in", "bush_in", "g8_in", ... ],   # held only by shape (axles, gears)
}
```

## Multiple Actions Configuration

```yaml
component:
  type: model-3d-analyzer
  driver: native
  actions:
    - id: center
      metric: mass-center
      model_3d: ${input.model_3d as model-3d}

    - id: size
      metric: bounds
      model_3d: ${input.model_3d as model-3d}

    - id: quality
      metric: mesh-quality
      model_3d: ${input.model_3d as model-3d}

    - id: holes
      metric: hole-detection
      model_3d: ${input.model_3d as model-3d}
```

## Integration with Workflows

### Print-Ready Gate for 3D Printing

Reject non-watertight meshes before dispatching to a slicer:

```yaml
workflows:
  - id: print-gate
    jobs:
      - id: quality
        component: analyzer
        action: quality
        input:
          model_3d: ${input.model_3d as model-3d}
      - id: holes
        component: analyzer
        action: holes
        input:
          model_3d: ${input.model_3d as model-3d}
      - id: volume
        component: analyzer
        action: volume
        input:
          model_3d: ${input.model_3d as model-3d}

components:
  - id: analyzer
    type: model-3d-analyzer
    actions:
      - id: quality
        metric: mesh-quality
        model_3d: ${input.model_3d as model-3d}
      - id: holes
        metric: hole-detection
        model_3d: ${input.model_3d as model-3d}
      - id: volume
        metric: volume
        model_3d: ${input.model_3d as model-3d}
```

### Physics Preset Generation

Pull mass center and inertia to seed a physics body:

```yaml
components:
  - id: physics-seed
    type: model-3d-analyzer
    actions:
      - id: center
        metric: mass-center
        model_3d: ${input.model_3d as model-3d}
      - id: inertia
        metric: inertia
        model_3d: ${input.model_3d as model-3d}
```

### Asset Budget Scan for Scene Review

Catch runaway asset counts before import:

```yaml
components:
  - id: asset-scan
    type: model-3d-analyzer
    actions:
      - id: topology
        metric: topology
        model_3d: ${input.model_3d as model-3d}
      - id: components
        metric: connected-components
        model_3d: ${input.model_3d as model-3d}
      - id: hull
        metric: convex-hull
        model_3d: ${input.model_3d as model-3d}
```

### Assembly Inspection

Assemble once, then fan the model out to the assembly metrics (all read the same file):

```yaml
workflow:
  jobs:
    - id: assemble
      component: assembler            # type: model-3d-assembler
      input: ${input}
    - id: collisions
      component: analyzer
      action: interference
      depends_on: [ assemble ]
      input: { model_3d: "${jobs.assemble.output.model_3d}" }
    - id: mobility
      component: analyzer
      action: degrees-of-freedom
      depends_on: [ assemble ]
      input: { model_3d: "${jobs.assemble.output.model_3d}" }
```

A complete pipeline is in `examples/media-processing/model-3d-assembler`.

## Best Practices

1. **Prefer `volume` over `surface-area` for 3D-printing cost estimates** — printing cost scales with material volume, not surface area. Only use `surface-area` for support-generation or finish estimates.
2. **Gate downstream work on `mesh-quality` first**: `is_watertight`, `degenerate_face_count`, and `duplicate_face_count` catch 90% of broken assets upstream of slicers, physics, and rendering pipelines.
3. **Use `oriented-bounding-box` instead of `bounds` for shelf/box fit checks**: an AABB overestimates the fit box for anything rotated off-axis; OBB gives the true minimum container.
4. **Read `inertia` and `mass-center` only when `is_volume`/`is_watertight` is true**: both metrics silently fall back (centroid / null inertia) for open meshes — if your physics body needs correct values, verify the gate explicitly in the workflow.
5. **Set `curvature.radius` explicitly for comparisons across assets**: the default (1% of the bbox diagonal) adapts per-asset, which is fine for one-off inspection but inconsistent across a library — fix the radius to compare curvature distributions apples-to-apples.
6. **Prefer `principal-axes` over `inertia` for auto-orientation of open meshes**: vertex-PCA runs on any geometry; volumetric principal vectors require a closed mesh.
7. **Scope `point-density.k` to your sampling budget**: `k=1` is enough for nearest-neighbor spacing stats; raise `k` only when you need smoothed local density (query cost grows roughly linearly).
8. **This component is read-only**: pair with `model-3d-converter` (format normalization, mesh/point-cloud sanitation) or external repair tools when you also want to transform the asset.
9. **Run `degrees-of-freedom` both ways for mechanisms**: `friction_locked: false` shows every motion the joint shapes allow; `friction_locked: true` shows what actually moves when friction holds sliding fits. A mechanism that should turn by one input has `mobility: 1` in the locked run.
10. **Treat `collisions` as the failure signal, not `fits`**: overlaps between connected parts are expected (friction ribs, snap lips). Gate on `collision_count == 0` and on `engagements` issues with `level: warn`.
