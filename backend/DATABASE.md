# Raaey database

PostgreSQL. The tables are defined in `raaey_api/models.py`.

## Tables

| Table | Holds |
|---|---|
| `users` | Caregivers who sign in. Mom has no account |
| `homes` | One home: the name, gender and number of the person cared for, and the time zone |
| `home_members` | Which caregivers belong to a home, and who gets alerts first |
| `sessions` | Signed-in caregiver phones |
| `devices` | The Raspberry Pi camera and Mom's phone |
| `link_codes` | One-time codes that link a device to a home |
| `routine_items` | Medicines, meals and other routine items |
| `reminders` | What happened to an item on one day: reminded, asked for later, or taken |
| `alerts` | Possible falls and help requests |
| `alert_deliveries` | Each try at telling a caregiver |
| `events` | The timeline shown in the apps |
| `rate_limits` | Counts of recent tries, without addresses or names |

Everything except `users`, `sessions` and `rate_limits` belongs to one home.

## Rules the database enforces

These hold even if the API code has a bug:

- One family's records can't point at another family's.
- The same event sent twice by the camera makes one alert.
- A home has at most one linked parent phone. It can have several cameras.
- An alert can't be marked resolved without saying how and when.
- Deleting a home deletes all its data. Deleting a caregiver keeps the alert
  history, without their name.

## What is never stored

- Video or images. The camera sends only the event.
- Tokens, device keys and codes in readable form. Only hashes.
- SMS codes. Firebase handles them.

## Change the tables

Edit `models.py`, then:

```bash
alembic revision --autogenerate --rev-id 0003 -m "short description"
alembic upgrade head
```

Use the next number each time, and read the generated file before committing.
Autogenerate misses some things, such as renames, new choices in a kind or
status, and changed CHECK rules. Never edit a migration that others already ran.

The commands use `DATABASE_URL` from `.env`.

## Before real families use it

These are not built yet:

- Automatic backups, with a tested restore.
- A limit on how long alerts, reminders and events are kept.
