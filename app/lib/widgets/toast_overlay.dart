import 'dart:ui' show ImageFilter;

import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../state/app_state.dart';
import '../state/presenters.dart';
import '../theme/raaey_theme.dart';

/// Shows [AppState.toast] above every screen and sheet.
class ToastOverlay extends StatelessWidget {
  const ToastOverlay({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final toast = state.toast;

    Widget child = const SizedBox.shrink(key: ValueKey('no-toast'));
    if (toast != null) {
      final (text, icon) = toastContent(toast, s);
      child = _ToastPill(key: ValueKey(toast.id), text: text, icon: icon);
    }

    return IgnorePointer(
      child: Material(
        type: MaterialType.transparency,
        child: SafeArea(
          child: Align(
            alignment: Alignment.bottomCenter,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(20, 0, 20, 92),
              child: AnimatedSwitcher(
                duration: const Duration(milliseconds: 380),
                switchInCurve: Curves.easeOutCubic,
                switchOutCurve: Curves.easeInCubic,
                transitionBuilder: (child, animation) => FadeTransition(
                  opacity: animation,
                  child: SlideTransition(
                    position: Tween(begin: const Offset(0, 0.35), end: Offset.zero)
                        .animate(animation),
                    child: child,
                  ),
                ),
                child: child,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ToastPill extends StatelessWidget {
  const _ToastPill({super.key, required this.text, required this.icon});

  final String text;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(18),
          boxShadow: const [
            BoxShadow(
              color: Color(0x8C081224),
              offset: Offset(0, 18),
              blurRadius: 36,
              spreadRadius: -12,
            ),
          ],
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(18),
          child: BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
            child: Container(
              padding: const EdgeInsetsDirectional.fromSTEB(10, 9, 16, 9),
              decoration: BoxDecoration(
                color: const Color(0xF013294B),
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: const Color(0x14FFFFFF)),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 30,
                    height: 30,
                    alignment: Alignment.center,
                    decoration: const BoxDecoration(
                      color: Color(0x2E5FE0B5),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(icon, size: 18, color: const Color(0xFF8FEFCB)),
                  ),
                  const SizedBox(width: 10),
                  Flexible(
                    child: Text(text, style: rx(14, color: Colors.white)),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
