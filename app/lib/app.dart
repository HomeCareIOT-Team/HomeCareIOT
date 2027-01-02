import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'features/caregiver/caregiver_shell.dart';
import 'features/onboarding/caregiver_onboarding.dart';
import 'features/onboarding/parent_linking.dart';
import 'features/parent/parent_shell.dart';
import 'l10n/app_strings.dart';
import 'models/care_models.dart';
import 'models/cared_for.dart';
import 'state/app_state.dart';
import 'theme/raaey_colors.dart';
import 'theme/raaey_theme.dart';
import 'widgets/load_gate.dart';
import 'widgets/toast_overlay.dart';
import 'widgets/top_blend.dart';

/// One of the two Raaey apps: the caregiver app ([AppMode.caregiver]) or the
/// parent's simple app ([AppMode.parent]). Each is its own entry point:
/// `lib/main_caregiver.dart` and `lib/main_parent.dart`.
class RaaeyApp extends StatefulWidget {
  const RaaeyApp({super.key, this.mode = AppMode.caregiver, this.state});

  final AppMode mode;

  /// Injected state (tests). A fresh [AppState] for [mode] is created when null.
  final AppState? state;

  @override
  State<RaaeyApp> createState() => _RaaeyAppState();
}

class _RaaeyAppState extends State<RaaeyApp> with WidgetsBindingObserver {
  late final AppState _state = widget.state ?? AppState(mode: widget.mode);
  final _theme = RaaeyTheme.light();
  late Locale _locale = _state.locale;
  late CaredFor _person = _state.person;

  @override
  void initState() {
    super.initState();
    _state.addListener(_onStateChanged);
    WidgetsBinding.instance.addObserver(this);
    // The backend has nothing for a phone that isn't signed in or linked yet.
    final known = widget.mode == AppMode.caregiver ? _state.signedIn : _state.linked;
    if (_state.status == LoadStatus.loading && (known || !_state.isLive)) _state.load();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState lifecycle) {
    if (lifecycle == AppLifecycleState.resumed) _state.resumed();
  }

  /// Screens listen to [AppScope] themselves; the app around them only needs
  /// rebuilding when the language or the person the texts are about changes.
  void _onStateChanged() {
    if (_state.locale != _locale || _state.person != _person) {
      setState(() {
        _locale = _state.locale;
        _person = _state.person;
      });
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _state.removeListener(_onStateChanged);
    if (widget.state == null) _state.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      state: _state,
      child: CaredForScope(person: _person, child: MaterialApp(
        debugShowCheckedModeBanner: false,
        onGenerateTitle: (context) => AppStrings.of(context).appName,
        theme: _theme,
        scrollBehavior: const RaaeyScrollBehavior(),
        locale: _locale,
        supportedLocales: const [Locale('en'), Locale('ar')],
        localizationsDelegates: const [
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        home: widget.mode == AppMode.caregiver ? const CaregiverRoot() : const ParentRoot(),
        builder: (context, child) => AnnotatedRegion<SystemUiOverlayStyle>(
          value: statusBarOver(
            widget.mode == AppMode.parent && _state.linked
                ? RaaeyColors.ivory
                : RaaeyColors.appBackground,
          ),
          child: Stack(
            fit: StackFit.expand,
            children: [
              child ?? const SizedBox.shrink(),
              const ToastOverlay(),
            ],
          ),
        ),
      )),
    );
  }
}

/// Every page bounces when scrolled past its top or bottom, on Android as well
/// as iOS and even when it is shorter than the screen, so reaching the end of
/// a page is felt.
class RaaeyScrollBehavior extends MaterialScrollBehavior {
  const RaaeyScrollBehavior();

  @override
  ScrollPhysics getScrollPhysics(BuildContext context) =>
      const BouncingScrollPhysics(parent: AlwaysScrollableScrollPhysics());

  /// The bounce replaces Android's glow and stretch.
  @override
  Widget buildOverscrollIndicator(BuildContext context, Widget child, ScrollableDetails details) =>
      child;
}

/// The caregiver app's root screen: sign-in on first launch, then the app.
class CaregiverRoot extends StatelessWidget {
  const CaregiverRoot({super.key});

  @override
  Widget build(BuildContext context) => AppScope.of(context).signedIn
      ? const LoadGate(child: _BackHandler(child: CaregiverShell()))
      : const CaregiverOnboarding();
}

/// The parent's simple app's root screen: linking on first launch, then the
/// app.
class ParentRoot extends StatelessWidget {
  const ParentRoot({super.key});

  @override
  Widget build(BuildContext context) => AppScope.of(context).linked
      ? const LoadGate(large: true, child: _BackHandler(child: ParentShell()))
      : const ParentLinking();
}

/// Lets the system back button move back within the app before leaving it.
class _BackHandler extends StatelessWidget {
  const _BackHandler({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    return PopScope<Object?>(
      canPop: !state.canGoBack,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) AppScope.read(context).handleBack();
      },
      child: child,
    );
  }
}
