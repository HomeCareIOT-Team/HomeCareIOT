import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Lets the app's own background show behind the phone's clock and battery,
/// with dark icons because every screen is light at the top.
SystemUiOverlayStyle statusBarOver(Color background) => SystemUiOverlayStyle.dark.copyWith(
      // A browser draws the bar itself, so there it gets the same colour.
      statusBarColor: kIsWeb ? background : Colors.transparent,
    );

/// Starts the page in the plain [color] and lets the soft glow behind it
/// appear gradually. Needed only where something else draws the status bar in
/// that colour (a browser, older Android); otherwise an edge would show.
class TopBlend extends StatelessWidget {
  const TopBlend({super.key, required this.color});

  final Color color;

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.viewPaddingOf(context).top > 0) return const SizedBox.shrink();
    return Align(
      alignment: Alignment.topCenter,
      child: IgnorePointer(
        child: Container(
          height: 120,
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [color, color.withValues(alpha: 0)],
            ),
          ),
        ),
      ),
    );
  }
}
