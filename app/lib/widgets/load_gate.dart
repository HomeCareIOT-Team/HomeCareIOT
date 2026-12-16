import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../state/app_state.dart';
import '../theme/raaey_colors.dart';
import '../theme/raaey_theme.dart';
import 'brand.dart';
import 'common.dart';

/// Shows [child] once the app's data has loaded; until then a loading screen,
/// or an offline or error screen with "Try again".
class LoadGate extends StatelessWidget {
  const LoadGate({super.key, required this.child, this.large = false});

  final Widget child;

  /// Bigger text and button, for Mom's simple app.
  final bool large;

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    return switch (state.status) {
      LoadStatus.ready => child,
      LoadStatus.loading => const _LoadingView(),
      LoadStatus.offline => _ProblemView(offline: true, large: large),
      LoadStatus.failed => _ProblemView(offline: false, large: large),
    };
  }
}

class _LoadingView extends StatelessWidget {
  const _LoadingView();

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Scaffold(
      backgroundColor: RaaeyColors.appBackground,
      body: Center(
        child: Semantics(
          liveRegion: true,
          label: s.loading,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              RaaeyLogo.primary(height: 44),
              const SizedBox(height: 28),
              const SizedBox(
                width: 26,
                height: 26,
                child: CircularProgressIndicator(strokeWidth: 3, color: RaaeyColors.emerald),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ProblemView extends StatelessWidget {
  const _ProblemView({required this.offline, required this.large});

  final bool offline;
  final bool large;

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    final scale = large ? 1.25 : 1.0;
    return Scaffold(
      backgroundColor: RaaeyColors.appBackground,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 72 * scale,
                  height: 72 * scale,
                  decoration: BoxDecoration(
                    color: offline ? RaaeyColors.navyTint : RaaeyColors.amberTint,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    offline ? Icons.wifi_off_rounded : Icons.error_outline_rounded,
                    size: 34 * scale,
                    color: offline ? RaaeyColors.navy : RaaeyColors.amberText,
                  ),
                ),
                const SizedBox(height: 22),
                Text(
                  offline ? s.offlineTitle : s.failedTitle,
                  textAlign: TextAlign.center,
                  style: rx(22 * scale, weight: FontWeight.w700, color: RaaeyColors.navy),
                ),
                const SizedBox(height: 10),
                Text(
                  offline ? s.offlineBody : s.failedBody,
                  textAlign: TextAlign.center,
                  style: rx(15 * scale, color: RaaeyColors.inkSecondary, height: 1.6),
                ),
                const SizedBox(height: 28),
                Pressable(
                  onTap: () => AppScope.read(context).load(),
                  child: Container(
                    padding: EdgeInsets.symmetric(horizontal: 28 * scale, vertical: 14 * scale),
                    decoration: BoxDecoration(
                      color: RaaeyColors.navy,
                      borderRadius: BorderRadius.circular(16 * scale),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.refresh_rounded, color: Colors.white, size: 20 * scale),
                        const SizedBox(width: 8),
                        Text(
                          s.tryAgain,
                          style: rx(16 * scale, weight: FontWeight.w600, color: Colors.white),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
