# Music Renderer Component

The music renderer component takes a **MIDI file** and plays it through a sampled **virtual instrument**, emitting raw PCM audio. Each declared instrument references an SFZ bank on disk; actions select one by `id` and the driver lazily loads + caches the sample library the first time it is used.

Rendering is delegated to [sfizz](https://sfz.tools/sfizz/) via [pysfizz](https://pypi.org/project/pysfizz/). Unlike GM-style one-bank-many-instruments (SF2/fluidsynth) engines, an SFZ file is typically a single high-quality sampled instrument (a specific grand piano, a string section, a drum kit). To render a multi-instrument MIDI, declare one instrument entry per voice and route each action at the right bank.

For score **rendering to pages** (MusicXML → SVG/PDF/PNG), use [`music-score-renderer`](music-score-renderer.md). For procedural **synthesis from a beat-timeline score** (no MIDI/SFZ, just instrument-voice primitives), use [`music-synthesizer`](music-synthesizer.md). For post-processing the rendered audio (format conversion, mixing, trimming), pipe into [`audio-converter`](audio-converter.md), [`audio-mixer`](audio-mixer.md), or [`audio-clipper`](audio-clipper.md).

## Basic Configuration

```yaml
component:
  type: music-renderer
  instruments:
    - id: piano
      path: ./banks/accurate-salamander/piano.sfz
  action:
    score: ${input.midi as file}
    instrument: piano
    sample_rate: 44100
    gain: 0.5
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `music-renderer` |
| `driver` | string | `sfizz` | Synthesis backend (currently only `sfizz`) |
| `instruments` | array | **required** | Declared virtual instruments, each selectable by `id`. See [Instruments](#instruments). |
| `actions` | array | `[]` | List of render actions |

### Action Configuration

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `score` | any | **required** | MIDI score: file path, upload stream, raw bytes, or variable reference. String path inputs require `as file` cast. |
| `instrument` | string | first declared | ID of the instrument to render through. Defaults to the first entry in `instruments` when omitted. |
| `sample_rate` | integer \| string | `44100` | Output sample rate in Hz (e.g., `44100`, `48000`) |
| `channels` | integer \| string | `2` | Output channel count — `1` (mono, downmixed from the stereo render) or `2` (stereo) |
| `gain` | float \| string | `0.5` | Master gain applied to the float waveform before clipping to int16 |
| `tail` | duration string \| float | `2s` | Silence rendered after the last MIDI event, letting sampled notes decay naturally |
| `batch_size` | integer | `null` | Number of MIDI scores rendered per batch when `score` is a list / stream iterator |
| `output` | string | `null` | Output template applied to the rendered PCM stream(s) |

## Instruments

Each entry declares one virtual instrument the component can render through. The runtime loads each SFZ **lazily** on first use and keeps it cached — with a per-instrument asyncio lock serializing concurrent renders that share the same sfizz Synth. Loading a second time is free; swapping to a different `sample_rate` on the same instrument allocates a separate cache slot (the sample rate is baked into the Synth at construction).

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `id` | string | **required** | Identifier referenced by actions' `instrument:` selector. Must be unique across the component. |
| `path` | string | **required** | Filesystem path to the SFZ file (`.sfz`). Supports `~` expansion. Relative samples inside the SFZ are resolved relative to the SFZ file, per the sfizz spec. |

Example with multiple instruments:

```yaml
components:
  - id: renderer
    type: music-renderer
    instruments:
      - id: piano
        path: ./banks/accurate-salamander/piano.sfz
      - id: strings
        path: ./banks/virtual-playing-orchestra/strings.sfz
      - id: drums
        path: ./banks/salamander-drums/drums.sfz
    actions:
      - id: play-piano
        score: ${input.midi as file}
        instrument: piano
      - id: play-strings
        score: ${input.midi as file}
        instrument: strings
```

## Supported Drivers

### sfizz

Renders through [sfizz](https://sfz.tools/sfizz/) via [pysfizz](https://pypi.org/project/pysfizz/). sfizz runs in *freewheeling* mode so `render_block()` produces audio as fast as the CPU can, without real-time clocking.

```yaml
component:
  type: music-renderer
  driver: sfizz
```

**Auto-installed dependencies:** `pysfizz`, `mido`, `numpy`

The pysfizz wheel bundles the sfizz native library — no separate system package is required.

#### Supported Input Formats

| Format | Extensions | Notes |
|--------|------------|-------|
| Standard MIDI File | `.mid`, `.midi` | Parsed via `mido.MidiFile`. Multi-track SMF files are flattened in event order. |

MIDI channel is **ignored** — an SFZ is a single-timbre instrument. Every note in every track routes to the same sfizz Synth, through the declared instrument. If you need per-channel timbres, split the MIDI upstream (e.g. one file per channel) and render each file against a different `instrument:`.

Supported MIDI events: `note_on` / `note_off` (zero-velocity `note_on` treated as `note_off`) and `control_change`. Meta events (tempo, time signature, key signature, markers, text) advance the timeline but are not dispatched to sfizz. `program_change`, `pitchwheel`, `aftertouch`, and SysEx are currently ignored — the SFZ's fixed instrument mapping doesn't react to program changes anyway.

#### Supported Output Formats

The action always returns a raw PCM stream (16-bit signed little-endian, interleaved stereo or mono at the configured `sample_rate` and `channels`). Consume it as an `audio` value directly, or pipe it into [`audio-converter`](audio-converter.md) if you need `mp3`/`flac`/`wav`.

## Output Format

Returns a **`PcmStreamResource`** per rendered score with the following attrs:

```python
{
    "sample_rate": 44100,   # action's sample_rate
    "channels":    2,       # action's channels (1 or 2)
    "bit_depth":   16,      # always 16
    "format":      "s16le", # always signed 16-bit little-endian
}
```

For a single input, `${result}` is the `PcmStreamResource` directly. For a list of MIDI scores (or a stream iterator), `${result}` is a list of resources in input order.

## Rendering Pipeline

Internally each render proceeds in order:

1. **Parse** MIDI events via mido. Each `note_on` / `note_off` / `control_change` is converted to an absolute sample frame `(round(seconds * sample_rate), message)`.
2. **Block loop**: process samples in 1024-sample blocks. Before rendering each block, dispatch any events whose frame falls inside it with a per-event `delay = frame - block_start` so timing is sample-accurate within the block.
3. **Collect** the stereo float32 output of each `sfizz.render_block()` call.
4. **Tail**: continue rendering blocks until `last_event_frame + tail * sample_rate`, letting envelopes decay.
5. **Finalize**: concatenate the blocks into an `(N, 2)` waveform, downmix to mono if requested, apply `gain`, and encode to raw PCM bytes using `encode_waveform_to_pcm`.

The whole render runs inside a thread executor so the pysfizz C calls stay off the asyncio event loop.

## Caching Model

- Instruments are cached per `(instrument_id, sample_rate)` pair; each cache slot holds one `_sfizz.Synth` and one `asyncio.Lock`.
- First use of an `(id, rate)` loads the SFZ file on the thread executor. Subsequent uses reuse the same Synth.
- Concurrent actions on **different** instruments run in parallel. Concurrent actions on the **same** instrument serialize behind that instrument's lock — sfizz state (active voices, CCs) is per-Synth and cannot be safely shared across threads.
- Cache lives for the component's lifetime; `teardown` clears the cache and Python GC releases the Synths.

## Example Workflow

Render a user-uploaded MIDI through a grand-piano SFZ and encode the result as a WAV:

```yaml
workflow:
  jobs:
    - id: render
      component: piano-renderer
      input:
        midi: ${input.midi as file}

    - id: encode
      component: wav-encoder
      depends_on: [ render ]
      input:
        audio: ${jobs.render.output}

components:
  - id: piano-renderer
    type: music-renderer
    instruments:
      - id: piano
        path: ./banks/accurate-salamander/piano.sfz
    action:
      score: ${input.midi as file}
      instrument: piano
      sample_rate: 48000
      channels: 2
      gain: 0.6
      tail: 3s

  - id: wav-encoder
    type: audio-converter
    action:
      audio: ${input.audio}
      format: wav
```

## Related Components

- [`music-score-loader`](music-score-loader.md) — Parse MIDI / MusicXML into a symbolic `MusicScore` for programmatic use (as opposed to rendering it to audio).
- [`music-score-renderer`](music-score-renderer.md) — Render MusicXML scores to engraved pages (SVG/PDF/PNG) rather than to audio.
- [`music-synthesizer`](music-synthesizer.md) — Procedural synthesis from a beat-timeline score; no MIDI input, no sample library.
- [`audio-converter`](audio-converter.md) — Convert the raw PCM output to wav/mp3/flac/aac.
- [`audio-mixer`](audio-mixer.md) — Combine multiple rendered instruments (one per MIDI track) into a final mix.

## Known Limitations

- **One timbre per instrument** — SFZ files are single-instrument by design. Multi-instrument GM playback (one bank covering 128 presets) is not supported; declare one instrument per voice and split the MIDI upstream if needed.
- **No General-MIDI channel 10 drum mapping** — the `program_change` and channel-10 drum conventions only matter for GM/GS banks; sfizz instruments are addressed by their SFZ `<region>` definitions directly.
- **Ignored MIDI events** — `program_change`, `pitchwheel`, aftertouch, and SysEx are currently not forwarded to sfizz. Pitch bend support could be added if a use case appears.
- **Fixed 16-bit output** — the action always emits s16le PCM. Higher bit depths (24-bit, 32-bit float) would require extending the finalize step and the `PcmStreamResource` attrs.
- **No real-time streaming** — the whole MIDI is rendered to a bytes buffer before the `PcmStreamResource` returns. For very long MIDIs this holds the full audio in memory; split the score upstream if memory is a concern.
