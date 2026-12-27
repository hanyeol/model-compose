# VoIP Channel Component

The VoIP channel component lets a workflow talk to a live phone call: receive the caller's audio, play audio to them, pause playback, and hang up. It also lets a workflow place outbound calls. The component works together with the [`voip-trigger`](../listener.md#voip-trigger-voip-trigger) listener, which carries the call audio over a WebSocket.

Currently only the `asterisk` driver is available, using Asterisk's `chan_websocket` for media and the Asterisk Manager Interface (AMI) for placing calls.

## Basic Configuration

```yaml
component:
  type: voip-channel
  driver: asterisk
  actions:
    - id: listen
      method: receive
      call: ${input.call_id}
    - id: speak
      method: send
      call: ${input.call_id}
      audio: ${input.audio}
```

The `driver` field defaults to `asterisk`, so it can be omitted.

## Placing Outbound Calls

To place calls, add a `manager` connection to the component — it points at the Asterisk Manager Interface (AMI). The component then exposes a `dial` method.

```yaml
component:
  type: voip-channel
  manager:
    host: 127.0.0.1
    port: 5038
    username: model-compose
    password: ${env.ASTERISK_MANAGER_PASSWORD}
    context: model-compose-outbound
  actions:
    - id: call
      method: dial
      to: PJSIP/${input.number}@trunk
      caller_id: ${input.caller_id}
      timeout: 30s
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `voip-channel` |
| `driver` | string | `asterisk` | Telephony backend. Currently only `asterisk` |
| `runtime` | string | `native` | Must be `native` — the call object lives in the listener's process memory |
| `manager` | object | `null` | Asterisk Manager Interface connection; required when any action uses `method: dial` |
| `actions` | array | `[]` | Action definitions this component exposes |

### Manager Settings (`asterisk` driver)

The `manager` block configures the connection to the Asterisk Manager Interface used to place outbound calls.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `host` | string | `"127.0.0.1"` | Host of the Asterisk Manager Interface |
| `port` | integer | `5038` | TCP port of the Asterisk Manager Interface |
| `username` | string | **required** | Manager account name |
| `password` | string | **required** | Manager account secret |
| `context` | string | `"model-compose-outbound"` | Dialplan context that connects an answered call to the `voip-trigger` listener |

## Action Methods

Every action on a `voip-channel` component is identified by a `method`. The methods fall into two groups: one that places a call (`dial`) and five that operate on a live call (`answer`, `receive`, `send`, `flush`, `hangup`).

### `dial` — Place an Outbound Call

Rings a remote endpoint. When the callee picks up, an audio connection is opened to the `voip-trigger` listener and a call ID is returned.

```yaml
- id: call
  method: dial
  to: PJSIP/${input.number}@trunk
  caller_id: "021234"
  timeout: 30s
  hangup_on_finish: true
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `dial` |
| `to` | string | **required** | Endpoint in the driver's dial format (e.g. `PJSIP/101` or `PJSIP/01012345678@trunk`) |
| `caller_id` | string | `null` | Number shown to the called party; most carriers accept only numbers assigned to the account |
| `timeout` | string/number | `30s` | How long to let the phone ring before giving up |
| `hangup_on_finish` | boolean | `true` | Whether the call is hung up when the workflow that placed it finishes |

Not being answered is a result, not an error. The action returns a dict with:

| Field | Description |
|-------|-------------|
| `id` | Call ID for subsequent actions. `null` when the call was not answered |
| `status` | One of `answered`, `no-answer`, `busy`, `declined`, `unavailable`, `failed` |
| `caller`, `callee` | Numbers of the two parties |
| `sample_rate` | Call audio sample rate (Hz) |
| `channel_id` | Driver-specific channel identifier |

Branch on `status` with an `if` or `switch` job to handle the non-answered cases.

### `answer` — Accept a Ringing Call

Required only when the listener is configured with `auto_answer: false`. Picks up the call so audio can flow.

```yaml
- id: pick_up
  method: answer
  call: ${input.call_id}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `answer` |
| `call` | string | **required** | ID of the live call |

Returns the same call-info dict as `dial`.

### `receive` — Stream Caller Audio

Returns a PCM stream (`audio/pcm`, s16le mono at the call's sample rate) of the caller's voice, from the moment the action runs until the call ends. The stream can be piped into any audio-consuming component (STT, recording, analyzers).

```yaml
- id: listen
  method: receive
  call: ${input.call_id}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `receive` |
| `call` | string | **required** | ID of the live call |

### `send` — Play Audio to the Caller

Plays one audio source, a list of sources, or a streamed sequence back-to-back. The audio is resampled and reframed to match the call before playback.

```yaml
- id: speak
  method: send
  call: ${input.call_id}
  audio: ${jobs.tts.output}
  wait_for_finish: true
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `send` |
| `call` | string | **required** | ID of the live call |
| `audio` | string/list | **required** | Audio source(s) to play |
| `wait_for_finish` | boolean | `true` | Whether to wait until the caller has heard all audio before returning |

Returns `{ "status": X }` where `X` is one of:

| Status | Meaning |
|--------|---------|
| `completed` | All audio was played |
| `interrupted` | A `flush` action cut playback short |
| `ended` | The call ended mid-playback |

### `flush` — Stop Current Playback (Barge-In)

Drops any audio the caller has not heard yet and stops the current `send`. Useful for barge-in (interrupting a bot reply when the user speaks).

```yaml
- id: barge_in
  method: flush
  call: ${input.call_id}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `flush` |
| `call` | string | **required** | ID of the live call |

Returns `{ "flushed": <bool> }` — `true` if playback was in progress, `false` if nothing was playing.

### `hangup` — End the Call

Ends the call. Idempotent — safe to call on a call that has already ended.

```yaml
- id: end_call
  method: hangup
  call: ${input.call_id}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `hangup` |
| `call` | string | **required** | ID of the live call |

Returns `null`.

## Runtime Constraints

- **Native runtime only**: the call's WebSocket is held by the `voip-trigger` listener in the controller process, so an isolated worker runtime cannot reach it.
- **One PBX per component**: a component binds to a single `manager` connection. Use multiple components for multiple PBXes.
- **Driver availability**: the `asterisk` driver requires `numpy` and `soxr` (installed automatically on setup) for PCM resampling.

## See Also

- [`voip-trigger` listener](../listener.md#voip-trigger-voip-trigger) — accepts incoming and outbound call audio.
- Working examples under `examples/integrations/voip/` (echo, outbound call).
- User guide: [15. System Integration — VoIP Trigger Listener](../../../user-guide/15-system-integration.md).
