# Listener Configuration Reference

Listeners are services that wait for external callbacks and webhook notifications. They enable asynchronous workflows where external systems can notify your model-compose application when certain events occur or tasks are completed.

## Basic Structure

### Single Listener

```yaml
listener:
  type: http-callback
  runtime: native | docker
  max_concurrent_count: 0
  host: 0.0.0.0
  port: 8090
  base_path: /callbacks
  callbacks:
    - path: /webhook
      method: POST
      # ... callback configuration
```

### Multiple Listeners

```yaml
listeners:
  - type: http-callback
    port: 8090
    callbacks:
      - path: /payment-webhook
        method: POST
        # ... payment callback configuration
        
  - type: http-callback
    port: 8091
    callbacks:
      - path: /notification-webhook
        method: POST
        # ... notification callback configuration
```

## Listener Types

### HTTP Callback (`http-callback`)

Creates an HTTP server that receives webhook callbacks from external services.

```yaml
listener:
  type: http-callback
  host: 0.0.0.0           # Host address to bind the HTTP server to
  port: 8090                # Port number for the callback server
  base_path: /callbacks   # Base path prefix for callback endpoints
  callbacks:                # List of callback endpoint configurations
    - path: /webhook
      method: POST
      # ... additional callback options
```

### VoIP Trigger (`voip-trigger`)

Runs a workflow for each incoming phone call and carries the audio of outbound calls placed by a [`voip-channel`](components/voip-channel.md) component. Currently only the `asterisk` driver is supported (Asterisk `chan_websocket`).

```yaml
listener:
  type: voip-trigger
  driver: asterisk          # Telephony backend (default: asterisk)
  host: 127.0.0.1           # Host address the call media WebSocket binds to
  port: 8092                # TCP port for the call media WebSocket
  path: /calls              # URL path the telephony backend connects to
  workflow: handle-call     # Workflow executed per incoming call
  input:                    # Workflow input mapped from the call
    call_id: ${call.id}
    caller: ${call.caller}
```

## Common Configuration Options

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Listener type: `http-callback` or `voip-trigger` |
| `runtime` | string | `native` | Runtime environment: `native` or `docker`. The `voip-trigger` listener supports only `native` |
| `max_concurrent_count` | integer | `0` | Maximum concurrent requests / calls (0 = unlimited) |

## HTTP Callback Configuration

### Server Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `host` | string | `"0.0.0.0"` | Host address to bind the HTTP server to |
| `port` | integer | `8090` | Port number on which the HTTP server will listen |
| `base_path` | string | `null` | Base path prefix for all callback endpoints |

### Callback Endpoint Configuration

Each callback endpoint in the `callbacks` array can be configured with the following options:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `path` | string | **required** | URL path for this callback endpoint |
| `method` | string | `"POST"` | HTTP method: `GET`, `POST`, `PUT`, `DELETE`, `PATCH` |
| `bulk` | boolean | `false` | Whether this callback handles multiple items in a single request |
| `item` | string | `null` | Variable expression that extracts individual items from a bulk payload |
| `identify_by` | string | `null` | Variable expression that matches a callback payload to a pending request |
| `status` | string | `null` | Variable expression that resolves the completion status from the payload |
| `success_when` | string/array | `null` | Status values that indicate successful completion. Accepts a scalar, a list, or a `${...}` template that resolves to either. |
| `fail_when` | string/array | `null` | Status values that indicate failed completion. Accepts a scalar, a list, or a `${...}` template that resolves to either. |
| `result` | any | `null` | Variable expression that extracts the final result from the payload |

## VoIP Trigger Configuration

### Server Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | `"asterisk"` | Telephony backend. Currently only `asterisk` |
| `host` | string | `"127.0.0.1"` | Host address the call media WebSocket server binds to |
| `port` | integer | `8092` | TCP port the call media WebSocket server listens on |
| `path` | string | `"/"` | URL path the telephony backend connects to |
| `username` | string | `null` | HTTP basic-auth username the telephony backend must present. Must be set together with `password` |
| `password` | string | `null` | HTTP basic-auth password the telephony backend must present. Must be set together with `username` |

### Call Handling

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `workflow` | string | `null` | ID of the workflow executed for each incoming call. When unset, incoming calls are refused and only outbound call audio is carried |
| `input` | object | `null` | Workflow input mapped from the call. Defaults to `{ call_id, caller, callee }` when omitted |
| `auto_answer` | boolean | `true` | Whether calls are answered on arrival. When `false`, the call keeps ringing until a workflow runs an `answer` action |
| `hangup_on_finish` | boolean | `true` | Whether the call is hung up when the workflow it triggered finishes |
| `max_concurrent_count` | integer | `0` | Maximum concurrent calls accepted; further calls are refused (`503 Busy`). `0` is unbounded |

### Call Context

Inside `input`, the following variables resolve to call metadata:

| Variable | Description |
|----------|-------------|
| `${call.id}` | Internal call ID used by `voip-channel` actions |
| `${call.caller}` | Caller's number (incoming) or the number dialed (outgoing) |
| `${call.callee}` | Dialed number |
| `${call.channel_id}` | Driver-specific channel identifier |
| `${call.sample_rate}` | Call audio sample rate (Hz) |

## Configuration Examples

### Simple Webhook Listener

```yaml
listener:
  type: http-callback
  port: 8090
  callbacks:
    - path: /webhook
      method: POST
```

This creates a simple webhook endpoint at `http://localhost:8090/webhook` that accepts POST requests.

### Advanced Status-Based Callback

```yaml
listener:
  type: http-callback
  port: 8090
  base_path: "/api/callbacks"
  max_concurrent_count: 10
  callbacks:
    - path: /job-status
      method: POST
      identify_by: ${body.job_id}
      status: ${body.status}
      success_when: ["completed", "finished"]
      fail_when: ["failed", "error", "cancelled"]
      result: ${body.result.data}
```

This configuration:
- Creates endpoint at `/api/callbacks/job-status`
- Limits to 10 concurrent callback requests
- Uses `body.job_id` to match callbacks to pending requests
- Considers job complete when status is "completed" or "finished"
- Considers job failed when status is "failed", "error", or "cancelled"
- Extracts final result from `body.result.data`

### Bulk Processing Callback

```yaml
listener:
  type: http-callback
  port: 8090
  callbacks:
    - path: /batch-results
      method: POST
      bulk: true
      item: ${body.results}
      identify_by: ${body.request_id}
      status: ${body.processing_status}
      success_when: success
      fail_when: ["failed", "timeout"]
      result: ${body.output}
```

This configuration:
- Processes multiple results in a single callback request
- Extracts individual items from the `results` array
- Uses `request_id` on each item to match it to its original request
- Checks `processing_status` on each item for completion status

### Multiple Callback Endpoints

```yaml
listener:
  type: http-callback
  port: 8090
  runtime: docker
  callbacks:
    - path: /payment-webhook
      method: POST
      identify_by: ${body.transaction_id}
      status: ${body.payment_status}
      success_when: completed
      fail_when: ["failed", "cancelled"]
      result: ${body.payment_details}
    
    - path: /notification-callback
      method: POST
      identify_by: ${body.message_id}
      status: ${body.delivery_status}
      success_when: delivered
      fail_when: failed
      result: ${body.delivery_info}
```

This configuration creates two different callback endpoints on the same listener service.

### Simplified Single Callback Syntax

For listeners with only one callback endpoint, you can use a simplified syntax:

```yaml
listener:
  type: http-callback
  port: 8090
  path: /webhook
  method: POST
  identify_by: ${body.id}
  status: ${body.status}
  success_when: done
  result: ${body.data}
```

This is equivalent to:

```yaml
listener:
  type: http-callback
  port: 8090
  callbacks:
    - path: /webhook
      method: POST
      identify_by: ${body.id}
      status: ${body.status}
      success_when: done
      result: ${body.data}
```

### VoIP Trigger — Incoming Calls

```yaml
listener:
  type: voip-trigger
  host: 127.0.0.1
  port: 8092
  path: /calls
  max_concurrent_count: 10
  workflow: echo-call
  input:
    call_id: ${call.id}
    caller: ${call.caller}
```

This configuration:
- Accepts incoming Asterisk `chan_websocket` connections on `ws://127.0.0.1:8092/calls`
- Runs the `echo-call` workflow for each call with `call.id` and `call.caller` mapped as input
- Refuses further calls once ten are in progress

### VoIP Trigger — Outbound-Only Carrier

```yaml
listener:
  type: voip-trigger
  port: 8092
  path: /calls
```

Omitting `workflow` turns incoming calls away (`403 Forbidden`). The listener still carries the audio of outbound calls placed by a `voip-channel` component — it is required for outbound-call examples.

## Usage Patterns

### Asynchronous Job Processing

Listeners are commonly used for asynchronous job processing where:

1. Your workflow submits a job to an external service
2. The external service immediately returns a job ID
3. The external service processes the job asynchronously
4. When complete, the external service sends a webhook to your listener
5. Your workflow continues with the job results

### Event-Driven Workflows

Listeners enable event-driven architectures where external events trigger workflow execution:

1. Configure listener with appropriate callback endpoints
2. Register webhook URLs with external services
3. External events trigger callbacks to your listener
4. Listener processes the callback and continues workflow execution

## Runtime Considerations

- **Concurrency**: Set `max_concurrent_count` based on your expected callback load
- **Port Management**: Ensure listener ports don't conflict with controller or other services
- **Security**: Consider implementing authentication/authorization for webhook endpoints
- **Network**: Listeners need to be accessible from external services sending callbacks
- **Timeouts**: Configure appropriate timeouts for long-running callback processing

## Integration with Workflows

Listeners work seamlessly with workflows to enable asynchronous processing patterns. The listener automatically matches incoming callbacks to pending workflow executions based on the `identify_by` field configuration.
No newline at end of file
