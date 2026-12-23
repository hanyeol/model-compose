# Asterisk Echo Call

Dial an extension from a phone and hear yourself. Asterisk handles the telephony
(registration, ringing, codecs, hang-up) and streams the call audio to
model-compose over a WebSocket.

```
phone ──SIP/RTP──► Asterisk ──WebSocket (chan_websocket)──► voip-trigger ──► workflow
                                                                 ▲              │
                                                                 └ voip-channel ┘
```

## Requirements

- Asterisk 20.18, 22.8 or 23.2 or later, with `chan_websocket` and
  `res_websocket_client`. These are the first releases with JSON control messages.
- A SIP softphone such as Linphone or Zoiper.

## Run

1. Merge the files in `asterisk/` into `/etc/asterisk/`, change the passwords in
   `pjsip.conf`, and restart Asterisk.
2. Start model-compose:

   ```bash
   model-compose up
   ```

3. Register the softphone as `101` and dial `700`.

## Notes

- `auto_answer: false` on the listener keeps the caller hearing the ring until the
  workflow runs an action with `method: answer`.
- The call is hung up when the workflow finishes. Set `hangup_on_finish: false` to
  leave that to a `method: hangup` action.
- When `max_concurrent_count` calls are in progress, further calls are refused and
  `Dial()` fails, so the dialplan can play a busy message.
- If Asterisk runs on another machine, bind `host` to a private address, set
  `username` and `password` here and in `websocket_client.conf`, and put TLS in front.
- `voip-channel` runs only in the `native` runtime, in the same process as the listener.
- Use a headset. On a speakerphone the echo feeds back into the microphone.
