# Sign-in and linking

Try every endpoint at http://localhost:8000/docs.

## Caregiver

1. The app asks Firebase to text a code, and Firebase checks it.
2. Firebase gives the app a signed proof (an ID token).
3. `POST /auth/sign-in` checks Google's signature, the project, the age (10
   minutes at most) and that the number was confirmed by SMS. The first sign-in
   creates the account and its home.
4. The app gets two tokens:

| Token | Lasts | Used for |
|---|---|---|
| Access | 15 minutes | Every request: `Authorization: Bearer ...` |
| Refresh | 60 days from its last use | `POST /auth/refresh`, which replaces it |

The app keeps the refresh token in the phone's secure storage. If a copied old
refresh token is used, the session ends for everyone and the caregiver signs in
again. An app that lost the answer to a refresh can repeat it for one minute.

`POST /auth/sign-out` works at once and ends only that phone's session.

## Mom's phone and the camera

They have no account. Each gets its own key, once:

1. A caregiver calls `POST /homes/{home_id}/link-codes` with `parent_phone` or
   `camera` and gets a 6-digit code. It works once, for 30 minutes.
2. The device sends it to `POST /device/link` and gets a `device_key`. The key is
   shown only then, so the device must keep it safe.
3. The device uses `Authorization: Bearer <device_key>` from then on.

`GET /device/me` gives Mom's phone the caregivers' names and numbers, in alert
order, so she can call them. A camera never gets them.

A new parent phone replaces the old one. `DELETE /homes/{home_id}/devices/{id}`
stops a device at once.

## Error codes

| Code | Status | What the app should do |
|---|---|---|
| `invalid_proof` | 401 | Start sign-in again |
| `not_signed_in` | 401 | Refresh once, then show sign-in |
| `device_unlinked` | 401 | Show the linking screen |
| `phone_in_use` | 409 | Another account has this number. Needs a person to check |
| `wrong_code` | 400 | Say the code is wrong or too old |
| `too_many_tries` | 429 | Wait for the seconds in `Retry-After` |
| `sign_in_unavailable` | 503 | Try again later. Locally: set `FIREBASE_PROJECT_ID` |

## Limits

| What | Limit |
|---|---|
| Sign-in | 30 per 10 minutes from one address |
| Refresh | 120 per 10 minutes from one address |
| Linking | 10 per 15 minutes from one address, 300 per hour in total |
| New link codes | 20 per hour for each caregiver |

Before going live behind a proxy, set uvicorn's `--forwarded-allow-ips`.
Otherwise every phone seems to have the proxy's address and shares one limit.

## Not built yet

- Inviting a second caregiver to a home
- Deleting an account
- Signing out all phones at once
