import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'features/caregiver/caregiver_shell.dart';
import 'features/demo/demo_panel.dart';
import 'features/parent/parent_shell.dart';
import 'l10n/app_strings.dart';
import 'models/care_models.dart';
import 'state/app_state.dart';
import 'theme/raaey_theme.dart';
import 'widgets/toast_overlay.dart';

/// Shows the demo controls (simulate a fall, switch to the parent's phone…).
/// On in debug and profile builds while the app runs on sample data.
const bool kShowDemoControls = !kReleaseMode;

class RaaeyApp extends StatefulWidget {
  const RaaeyApp({super.key, this.state, this.showDemoControls = kShowDemoControls});

  /// Injected state (tests). A fresh [AppState] is created when null.
  final AppState? state;
  final bool showDemoControls;

  @override
  State<RaaeyApp> createState() => _RaaeyAppState();
}

class _RaaeyAppState extends State<RaaeyApp> {
  late final AppState _state = widget.state ?? AppState();
  final _navigatorKey = GlobalKey<NavigatorState>();
  final _theme = RaaeyTheme.light();
  late int _lastReset = _state.resetGeneration;
  late AppMode _lastMode = _state.mode;

  @override
  void initState() {
    super.initState();
    _state.addListener(_closeSheetsOnContextChange);
  }

  /// Sheets belong to one screen; close them when the demo resets or the
  /// phone switches between caregiver and parent.
  void _closeSheetsOnContextChange() {
    if (_state.resetGeneration == _lastReset && _state.mode == _lastMode) return;
    _lastReset = _state.resetGeneration;
    _lastMode = _state.mode;
    _navigatorKey.currentState?.popUntil((route) => route.isFirst);
  }

  @override
  void dispose() {
    _state.removeListener(_closeSheetsOnContextChange);
    if (widget.state == null) _state.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      state: _state,
      child: ListenableBuilder(
        listenable: _state,
        builder: (context, _) => MaterialApp(
          navigatorKey: _navigatorKey,
          debugShowCheckedModeBanner: false,
          onGenerateTitle: (context) => AppStrings.of(context).appName,
          theme: _theme,
          locale: _state.locale,
          supportedLocales: const [Locale('ar'), Locale('en')],
          localizationsDelegates: const [
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: const RootScreen(),
          builder: (context, child) => Stack(
            fit: StackFit.expand,
            children: [
              child ?? const SizedBox.shrink(),
              const ToastOverlay(),
              if (widget.showDemoControls) DemoButton(navigatorKey: _navigatorKey),
            ],
          ),
        ),
      ),
    );
  }
}

/// Shows the caregiver app or the parent's simple mode.
class RootScreen extends StatelessWidget {
  const RootScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    return PopScope<Object?>(
      canPop: !state.canGoBack,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) AppScope.read(context).handleBack();
      },
      child: AnimatedSwitcher(
        duration: const Duration(milliseconds: 350),
        child: state.mode == AppMode.caregiver
            ? const CaregiverShell(key: ValueKey(AppMode.caregiver))
            : const ParentShell(key: ValueKey(AppMode.parent)),
      ),
    );
  }
}
