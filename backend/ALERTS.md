# Alerts and live updates

## Raising an alert

Mom's phone asks for help, and the camera reports a possible fall, the same way:

```
POST /device/alerts
Authorization: Bearer <device_key>

{"event_id": "<a new UUID>", "kind": "help", "occurred_at": "2026-12-26T14:05:00Z"}
```

The camera sends `"kind": "fall"`, and may add `score` (0 to 1), `room` and
`model_version`.

**Rules for the device**

- Make one `event_id` for each press or fall, and keep it until the server answers
  200 or 201. Retry with the same one, so nothing is lost or counted twice.
- Say "Ahmed knows" only after `acknowledged_at` is set. Until then, say that
  the request was sent.

**What the server does**

- It never limits these requests.
- Events of the same kind within 10 minutes join the open alert, and caregivers'
  phones are nudged again.
- If a device's clock is ahead, or more than 7 days behind, the server uses its
  own time.

## Answering

| Who | Request | Effect |
|---|---|---|
| Caregiver | `POST /homes/{home_id}/alerts/{id}/acknowledge` | Mom's phone shows who has seen it |
| Caregiver | `POST /homes/{home_id}/alerts/{id}/resolve` with `handled` or `false_alarm` | Closes it |
| Mom | `POST /device/alerts/{id}/fine` | Closes it as her own answer |

The first answer counts. Repeating a request is safe.

`GET /homes/{home_id}/alerts?active=true` lists open alerts,
`GET /device/alerts` does the same for Mom's phone, and
`GET /homes/{home_id}/events` is the timeline.

## Live updates

Both apps keep a WebSocket open to `/live` while they are on screen:

1. Connect, and send `{"token": "<access token or device key>"}`. The token goes in
   a message, not in the address, because addresses end up in logs.
2. After `{"type": "ready"}`, load everything.
3. `{"type": "changed", "home_id": "...", "topic": "alerts"}` means load that
   again. The topics are `alerts`, `devices` and `home`.
4. `{"type": "ping"}` arrives every 20 seconds. After 60 seconds of silence,
   connect again.

If the connection closes with code 4401, the token no longer works: refresh it, or
link the phone again. For any other reason, reconnect after a short wait.

Messages say only what changed, never the details. A phone that missed some
simply loads the current state, so it can't show something wrong.

## Not built yet

- Push notifications. **Until then, a caregiver whose app is closed is not told.**
- Repeating an unanswered alert, and telling the next contact.
- The program on the Raspberry Pi that sends falls.
