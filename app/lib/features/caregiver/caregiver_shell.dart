import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/end_of_page.dart';
import 'activity_screen.dart';
import 'alerts_screen.dart';
import 'devices_screen.dart';
import 'home_screen.dart';
import 'live_view_screen.dart';
import 'routine_screen.dart';
import 'settings_screen.dart';

/// The caregiver app: current screen, soft top wash and floating nav bar.
class CaregiverShell extends StatelessWidget {
  const CaregiverShell({super.key});

  /// The bottom-navigation tabs. They stay built while hidden, so switching
  /// tabs is instant and each keeps its scroll position.
  static const _tabs = [
    CareScreen.home,
    CareScreen.activity,
    CareScreen.alerts,
    CareScreen.devices
  ];

  static Widget _screenFor(CareScreen screen) => switch (screen) {
        CareScreen.home => const HomeScreen(),
        CareScreen.live => const LiveViewScreen(),
        CareScreen.alerts => const AlertsScreen(),
        CareScreen.activity => const ActivityScreen(),
        CareScreen.devices => const DevicesScreen(),
        CareScreen.settings => const SettingsScreen(),
        CareScreen.routine => const RoutineScreen(),
      };

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final bottomInset = MediaQuery.paddingOf(context).bottom;
    final isIOS = Theme.of(context).platform == TargetPlatform.iOS;
    final subScreen = _tabs.contains(state.screen) ? null : state.screen;

    return Scaffold(
      backgroundColor: RaaeyColors.appBackground,
      body: Stack(
        children: [
          const Positioned(top: 0, left: 0, right: 0, height: 440, child: _TopWash()),
          Positioned.fill(
            child: Offstage(
              offstage: subScreen != null,
              child: TickerMode(
                enabled: subScreen == null,
                child: IndexedStack(
                  index: _tabs.indexOf(state.activeTab),
                  children: [
                    for (final tab in _tabs)
                      TickerMode(enabled: tab == state.activeTab, child: _screenFor(tab)),
                  ],
                ),
              ),
            ),
          ),
          if (subScreen != null)
            Positioned.fill(
              child: KeyedSubtree(key: ValueKey(subScreen), child: _screenFor(subScreen)),
            ),
          Positioned(
            left: 12,
            right: 12,
            bottom: bottomInset + (isIOS ? 8.0 : 14.0),
            child: const _FloatingNavBar(),
          ),
        ],
      ),
    );
  }
}

class _TopWash extends StatelessWidget {
  const _TopWash();

  @override
  Widget build(BuildContext context) {
    return const IgnorePointer(
      child: Stack(
        fit: StackFit.expand,
        children: [
          DecoratedBox(
            decoration: BoxDecoration(
              gradient: RadialGradient(
                center: AlignmentDirectional(0.7, -1.24),
                radius: 1.1,
                colors: [Color(0x2B1F9E7A), Color(0x001F9E7A)],
                stops: [0, 0.62],
              ),
            ),
          ),
          DecoratedBox(
            decoration: BoxDecoration(
              gradient: RadialGradient(
                center: AlignmentDirectional(-1, -1.16),
                radius: 0.9,
                colors: [Color(0x1C13294B), Color(0x0013294B)],
                stops: [0, 0.6],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Scrollable page body shared by every caregiver screen.
class CareScreenScroll extends StatelessWidget {
  const CareScreenScroll({
    super.key,
    required this.children,
    this.showTopBar = false,
    this.padding = const EdgeInsets.fromLTRB(18, 4, 18, 8),
    this.gap = 22,
  });

  final List<Widget> children;
  final bool showTopBar;
  final EdgeInsets padding;
  final double gap;

  @override
  Widget build(BuildContext context) {
    final bottomInset = MediaQuery.paddingOf(context).bottom;
    return SafeArea(
      bottom: false,
      child: ListView(
        padding: EdgeInsets.only(bottom: 116 + bottomInset),
        children: [
          if (showTopBar) const CaregiverTopBar(),
          for (var i = 0; i < children.length; i++)
            Padding(
              padding: EdgeInsets.fromLTRB(
                padding.left,
                i == 0 ? padding.top : gap,
                padding.right,
                i == children.length - 1 ? padding.bottom : 0,
              ),
              child: children[i],
            ),
          const EndOfPage(),
        ],
      ),
    );
  }
}

/// Logo, brand line and the profile/settings button.
class CaregiverTopBar extends StatelessWidget {
  const CaregiverTopBar({super.key});

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 12),
      child: Row(
        children: [
          RaaeyLogo.primary(height: 32),
          const SizedBox(width: 12),
          Container(width: 1, height: 30, color: RaaeyColors.brandDivider),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              s.brandTag,
              maxLines: 2,
              style: rx(12, color: RaaeyColors.inkSecondary, height: 1.35),
            ),
          ),
          const SizedBox(width: 12),
          Pressable(
            onTap: () => AppScope.read(context).go(CareScreen.settings),
            semanticLabel: s.settingsTitle,
            child: SizedBox(
              width: 44,
              height: 44,
              child: Stack(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: Colors.white,
                      shape: BoxShape.circle,
                      border: Border.all(color: const Color(0x14172338)),
                      boxShadow: webShadows(RaaeyShadows.button),
                    ),
                    child: const Icon(Icons.person_rounded, size: 22, color: RaaeyColors.navy),
                  ),
                  PositionedDirectional(
                    end: 0,
                    bottom: 0,
                    child: Container(
                      width: 11,
                      height: 11,
                      decoration: BoxDecoration(
                        color: RaaeyColors.emerald,
                        shape: BoxShape.circle,
                        border: Border.all(color: Colors.white, width: 2),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _FloatingNavBar extends StatelessWidget {
  const _FloatingNavBar();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final isIOS = Theme.of(context).platform == TargetPlatform.iOS;
    final items = [
      (CareScreen.home, Icons.home_rounded, Icons.home_outlined, s.navHome),
      (CareScreen.activity, Icons.insights_rounded, Icons.insights_outlined, s.navActivity),
      (CareScreen.alerts, Icons.notifications_rounded, Icons.notifications_outlined, s.navAlerts),
      (CareScreen.devices, Icons.sensors_rounded, Icons.sensors_outlined, s.navDevices),
    ];

    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(26),
        boxShadow: webShadows(const [
          BoxShadow(
            color: Color(0x61172338),
            offset: Offset(0, 20),
            blurRadius: 40,
            spreadRadius: -16,
          ),
          BoxShadow(
            color: Color(0x14172338),
            offset: Offset(0, 2),
            blurRadius: 8,
            spreadRadius: -2,
          ),
        ]),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(26),
        child: Frosted(
          sigma: 22,
          child: Container(
            height: 70,
            padding: const EdgeInsets.symmetric(horizontal: 6),
            decoration: BoxDecoration(
              color: kIsWeb ? const Color(0xF7FFFFFF) : const Color(0xCCFFFFFF),
              borderRadius: BorderRadius.circular(26),
              // Without its shadow on the web, the bar needs a visible edge.
              border: Border.all(
                color: kIsWeb ? RaaeyColors.hairline : const Color(0xE6FFFFFF),
              ),
            ),
            child: Row(
              children: [
                for (final (screen, activeIcon, icon, label) in items)
                  Expanded(
                    child: _NavItem(
                      label: label,
                      icon: state.activeTab == screen ? activeIcon : icon,
                      selected: state.activeTab == screen,
                      showDot: screen == CareScreen.alerts && state.alertActive,
                      pill: !isIOS,
                      onTap: () => AppScope.read(context).go(screen),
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

class _NavItem extends StatelessWidget {
  const _NavItem({
    required this.label,
    required this.icon,
    required this.selected,
    required this.showDot,
    required this.pill,
    required this.onTap,
  });

  final String label;
  final IconData icon;
  final bool selected;
  final bool showDot;

  /// Android shows a tinted pill behind the selected icon; iOS tints the icon.
  final bool pill;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = selected
        ? (pill ? RaaeyColors.navy : RaaeyColors.emeraldText)
        : RaaeyColors.inkSecondary;
    return Semantics(
      selected: selected,
      child: Pressable(
        onTap: onTap,
        child: SizedBox(
          height: 58,
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              AnimatedContainer(
                duration: const Duration(milliseconds: 250),
                width: 56,
                height: 30,
                decoration: BoxDecoration(
                  color: selected && pill ? RaaeyColors.navPill : const Color(0x00DDF1E8),
                  borderRadius: BorderRadius.circular(15),
                ),
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    Icon(icon, size: 23, color: color),
                    if (showDot)
                      PositionedDirectional(
                        top: 1,
                        end: 11,
                        child: Container(
                          width: 9,
                          height: 9,
                          decoration: BoxDecoration(
                            color: RaaeyColors.critical,
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.white, width: 2),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 3),
              Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: rx(
                  12,
                  weight: selected ? FontWeight.w600 : FontWeight.w500,
                  color: color,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
