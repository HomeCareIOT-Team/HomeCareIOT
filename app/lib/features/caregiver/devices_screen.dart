import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/decor.dart';
import 'caregiver_shell.dart';

class DevicesScreen extends StatelessWidget {
  const DevicesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final sensors = [
      (Icons.videocam_rounded, s.sensor1, s.sensor1d),
      (Icons.sensors_rounded, s.sensor2, s.sensor2d),
      (Icons.door_front_door_rounded, s.sensor3, s.sensor3d),
      (Icons.smartphone_rounded, s.sensor4, s.sensor4d),
    ];
    return CareScreenScroll(
      showTopBar: true,
      gap: 16,
      children: [
        PageTitle(
          title: s.devicesTitle,
          subtitle: s.devicesSub,
          subtitleLeading: Container(
            width: 7,
            height: 7,
            decoration: const BoxDecoration(color: RaaeyColors.emerald, shape: BoxShape.circle),
          ),
        ),
        _PrivacyCard(on: state.cameraOn, onTap: state.toggleCamera, s: s),
        RaaeyCard(
          radius: 24,
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Column(
            children: [
              for (var i = 0; i < sensors.length; i++)
                Container(
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  decoration: BoxDecoration(
                    border: i < sensors.length - 1
                        ? const Border(bottom: BorderSide(color: RaaeyColors.divider))
                        : null,
                  ),
                  child: MergeSemantics(
                    child: Row(
                      children: [
                        IconTile(
                          sensors[i].$1,
                          size: 42,
                          iconSize: 21,
                          background: RaaeyColors.emeraldTint,
                          foreground: RaaeyColors.emeraldText,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(sensors[i].$2, style: rx(14, weight: FontWeight.w500)),
                              const SizedBox(height: 2),
                              Text(sensors[i].$3, style: rx(12, color: RaaeyColors.inkSecondary)),
                            ],
                          ),
                        ),
                        const Icon(Icons.check_circle_rounded, size: 22, color: RaaeyColors.emerald),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
        DashedAddButton(label: s.addSensor, onTap: () {}),
      ],
    );
  }
}

class _PrivacyCard extends StatelessWidget {
  const _PrivacyCard({required this.on, required this.onTap, required this.s});

  final bool on;
  final VoidCallback onTap;
  final AppStrings s;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      toggled: on,
      semanticLabel: s.privacyTitle,
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(26),
          boxShadow: webShadows(const [
            BoxShadow(
              color: Color(0x991F9E7A),
              offset: Offset(0, 16),
              blurRadius: 30,
              spreadRadius: -22,
            ),
          ]),
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(26),
          child: Container(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(26),
              border: Border.all(color: const Color(0xFFC7E8D9)),
              gradient: const LinearGradient(
                begin: Alignment(-0.35, -1),
                end: Alignment(0.35, 1),
                colors: [Color(0xFFECF8F3), Color(0xFFDCF0E7)],
              ),
            ),
            child: Stack(
              children: [
                const PositionedDirectional(
                  bottom: -90,
                  end: -70,
                  width: 200,
                  height: 200,
                  child: ConcentricRings(rgb: 0x1F9E7A, maxAlpha: 30, spacing: 20),
                ),
                Padding(
                  padding: const EdgeInsets.all(18),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const IconTile(
                        Icons.admin_panel_settings_rounded,
                        size: 48,
                        radius: 16,
                        iconSize: 25,
                        background: Colors.white,
                        foreground: RaaeyColors.emerald,
                        shadows: [
                          BoxShadow(
                            color: Color(0x991F9E7A),
                            offset: Offset(0, 8),
                            blurRadius: 16,
                            spreadRadius: -10,
                          ),
                        ],
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(s.privacyTitle, style: rx(16, weight: FontWeight.w600)),
                            const SizedBox(height: 5),
                            Text(
                              s.privacyBody,
                              style: rx(13, color: const Color(0xFF3E5D53), height: 1.6),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 14),
                      RaaeySwitch(value: on),
                    ],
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
