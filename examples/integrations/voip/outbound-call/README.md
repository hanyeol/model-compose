# Asterisk Outbound Call

Call a phone, play an audio file once it is picked up, and hang up.

```
workflow ──dial──► Asterisk Manager ──► phone rings ──► picked up
    │                                                       │
    └──send──► voip-channel ◄── voip-trigger ◄──WebSocket───┘
```

## Run

1. Merge the files in `asterisk/` into `/etc/asterisk/`, change the passwords in
   `pjsip.conf` and `manager.conf`, and restart Asterisk. It needs version 20.18,
   22.8 or 23.2 or later.
2. Start model-compose with the manager password:

   ```bash
   ASTERISK_MANAGER_PASSWORD=... model-compose up
   ```

3. Register a softphone as `102`, then call it:

   ```bash
   curl localhost:8080/api/workflows/runs -H 'content-type: application/json' -d '{
     "workflow_id": "call-and-play",
     "input": { "to": "PJSIP/102", "audio": "/path/to/hello.wav" },
     "wait_for_completion": true, "output_only": true
   }'
   ```

   The output is `answered`, `no-answer`, `busy`, `declined`, `unavailable` or `failed`.

## Calling real phone numbers

Add your carrier's SIP trunk to `pjsip.conf` and dial `PJSIP/<number>@<trunk>`. Set
`caller_id` to a number your carrier has assigned to you.

Anyone who can reach this workflow can make calls you pay for. Keep the HTTP port
private, and in production take a phone number as input and build `to` yourself from
an allowed list or prefix, rather than accepting an endpoint from the caller.

Voicemail and carrier announcements also count as `answered`.
