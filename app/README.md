# Raaey (راعي) — Flutter app

The front end of Raaey: two apps built from one codebase, the **caregiver app**
and the parent's **simple app**, built from the Raaey v2 prototype. English is the default. Egyptian
Arabic (right-to-left) can be chosen in Settings, and with the globe button on the
first screen of both apps and on the parent's home screen.

All data goes through one interface, `RaaeyService`
(`lib/data/raaey_service.dart`). There are two versions of it:

- **Connected** (`ApiRaaeyService`): sign-in, linking Mom's phone, "I need help",
  possible falls, alerts, the timeline and the device list come from `../backend`.
- **Sample data** (`SampleRaaeyService`): used when the app is built without a
  backend address, for showing the design. The two apps don't talk to each other.

## Connecting to the backend

1. Copy `config.example.json` to `config.json` (Git ignores it) and fill it in. The
   Firebase values are in the Firebase console, under Project settings → Your apps.
2. Start the backend (see `../backend/README.md`).
3. Run with the settings:

```bash
flutter run --dart-define-from-file=config.json
```

On a real phone `localhost` is the phone itself, so use the backend's own address.
Release builds refuse an address that isn't `https://`.

What isn't real yet in a connected app says so on the screen: rooms, live view,
sleep and routine scores, and the camera switch. The sample app's spoken reminder has
no sound yet, so a connected app doesn't show it. **A closed app is not told about
anything**, neither an alert nor a medicine, until push notifications are added.

The routine is kept by the backend. What a caregiver adds shows on the parent's phone,
which asks at the right time and still does so without internet. "I took it" and
"Later" are saved on that phone until they arrive. After two hours it stops asking by
itself, because a late dose can do harm; the caregiver then sees "Not confirmed".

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
SMS, gives their own name, then the name, gender and (optional) mobile number of
the person cared for. Both apps use that name and the right words for a woman or
a man; the sample data is about "Mom". It can be changed in Settings → Who you
care for. Then the app shows a one-time code to type on that person's phone
(shown again any time from Settings; Settings also has Sign out). The parent app
asks for that code once, then always opens straight to its home screen. On sample data
every code is accepted except `000000`, which shows the "wrong code" message.

Each app has its own entry point:

| App | Entry point | Run it |
| --- | --- | --- |
| Caregiver | `lib/main_caregiver.dart` | `flutter run` (or `-t lib/main_caregiver.dart`) |
| Parent | `lib/main_parent.dart` | `flutter run -t lib/main_parent.dart` |

## Getting started

Requires Flutter 3.44 or newer.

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
  data/                      RaaeyService, the backend and sample versions, saved settings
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
