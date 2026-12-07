# Raaey (راعي) — Flutter app

The front end of Raaey: two apps built from one codebase, the **caregiver app**
and the parent's **simple app**, built from the Raaey v2 prototype. Arabic (right-to-left) is the default, with
English available from Settings.

Everything currently runs on **sample data**. All data goes through one
interface, `RaaeyService` (`lib/data/raaey_service.dart`); connecting the Raaey
backend (sensors, fall detection, routine and alert models in this repository)
means writing one class that implements it. Until then `SampleRaaeyService`
answers with `lib/data/sample_data.dart` and keeps the caregiver's routine
changes on the phone between launches. The language picked in Settings is also
remembered.

While data loads the apps show a loading screen; when it can't load they show
an offline or error screen with "Try again", and a failed save says so.

## What's included

Caregiver app
- **Home**: status card, routine score, medicine reminder strip, Mom's routine
  shortcut, rooms (with the live privacy camera tile) and today's timeline.
- **Live view**: body-outline camera feed, posture/movement/time-in-room, camera
  on/off.
- **Alerts**: active alert, "all quiet" state, emergency numbers (123, 122, 180,
  129) and resolved alerts.
- **Alert sheet**: what happened, why the alert fired, confidence, call Mom,
  call the ambulance, tell the family, mark as a false alarm.
- **Activity**: routine stability, sleep chart, weekly insight, full timeline.
- **Devices**: privacy mode and sensor list.
- **Settings** and **Mom's routine** (add, edit, delete, reminder on/off, time
  wheels, days of the week, custom types).

Parent's simple mode
- Home with the clock, next medicine, call Ahmed, "I need help" and emergency
  numbers.
- "Are you okay?" check after a possible fall, the spoken medicine reminder,
  confirmation screens, calling screen and "Ahmed knows".

**First launch.** The caregiver signs in with a mobile number and a code sent by
SMS, then sees a one-time code to type on Mom's phone (shown again any time
from Settings → Mom's phone; Settings also has Sign out). Mom's app asks for
that code once, then always opens straight to her home screen. Until the
backend sends real texts, every code is accepted except `000000`, which shows
the "wrong code" message.

Each app has its own entry point:

| App | Entry point | Run it |
| --- | --- | --- |
| Caregiver | `lib/main_caregiver.dart` | `flutter run` (or `-t lib/main_caregiver.dart`) |
| Parent | `lib/main_parent.dart` | `flutter run -t lib/main_parent.dart` |

Until the backend is connected the two apps don't talk to each other: "I need
help" on the parent's phone does not yet reach the caregiver's phone.

## Getting started

Requires Flutter 3.24 or newer.

The Android and iOS project folders are not committed yet. Generate them once
(this keeps every existing file) and commit the result:

```bash
cd app
flutter create . --org com.raaey --project-name raaey --platforms=android,ios
flutter pub get
flutter run                           # caregiver app
flutter run -t lib/main_parent.dart  # parent's app
```

Then set the app name shown on the phone to **راعي**: `android:label` in
`android/app/src/main/AndroidManifest.xml` and `CFBundleDisplayName` in
`ios/Runner/Info.plist`. The launcher icon artwork is in the brand package
(`raaey-app-icon-adaptive-108.svg`).

Checks (also run on GitHub for every change under `app/`):

```bash
flutter analyze
flutter test
```

## Project layout

```
lib/
  main_caregiver.dart        Caregiver app entry (main.dart points here)
  main_parent.dart           Parent's simple app entry
  app.dart                   App shell, theme, locale, scroll behaviour
  theme/                     Colour tokens, shadows, Readex Pro text styles
  l10n/app_strings.dart      Every string in Arabic and English
  models/care_models.dart    Routine items, alerts, log entries…
  data/                      RaaeyService (backend interface), sample service, saved settings
  state/                     AppState (all behaviour) and presenters
  widgets/                   Shared building blocks (cards, rings, timeline…)
  features/caregiver/        Caregiver screens and sheets
  features/parent/           Parent's simple mode
assets/
  fonts/                     Readex Pro (SIL Open Font License, see OFL.txt)
  brand/                     Approved Raaey logo files — never redraw or recolour
```

## Design notes

- Colours: Raaey navy `#13294B`, emerald `#1F9E7A` and warm ivory `#FBF8F2`.
  Small green text uses `#177A5D` and white-on-green buttons use `#188463` so
  text meets WCAG AA contrast.
- Red and amber are reserved for alerts and "needs a look" states.
- All looping animations stop when the phone's "reduce motion" setting is on.
- Touch targets are at least 44 px; simple mode buttons are 72–96 px tall.
