import 'dart:ui' show ImageFilter;

import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/decor.dart';
import 'caregiver_shell.dart';

/// Living-room privacy camera: body outline only, never video.
class LiveViewScreen extends StatelessWidget {
  const LiveViewScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    return CareScreenScroll(
      padding: const EdgeInsets.fromLTRB(18, 10, 18, 8),
      gap: 16,
      children: [
        BackHeader(
          title: s.roomLiving,
          backLabel: s.back,
          onBack: () => state.go(CareScreen.home),
          trailing: Pill(
            text: s.liveBadge,
            border: RaaeyColors.emeraldTintBorder,
            leading: const LiveDot(color: RaaeyColors.emerald),
          ),
        ),
        _CameraFeed(cameraOn: state.cameraOn, s: s),
        Row(
          children: [
            Expanded(child: _StatTile(icon: Icons.accessibility_new_rounded, label: s.posture, value: s.sitting)),
            const SizedBox(width: 10),
            Expanded(child: _StatTile(icon: Icons.directions_walk_rounded, label: s.movement, value: s.low)),
            const SizedBox(width: 10),
            Expanded(child: _StatTile(icon: Icons.schedule_rounded, label: s.inRoom, value: s.inRoomVal)),
          ],
        ),
        Pressable(
          onTap: state.toggleCamera,
          toggled: state.cameraOn,
          semanticLabel: s.camera,
          child: RaaeyCard(
            child: Row(
              children: [
                const IconTile(Icons.videocam_rounded, size: 42),
                const SizedBox(width: 12),
                Expanded(child: Text(s.camera, style: rx(15, weight: FontWeight.w600))),
                Text(
                  state.cameraOn ? s.camOn : s.camOff,
                  style: rx(13, color: RaaeyColors.inkSecondary),
                ),
                const SizedBox(width: 12),
                RaaeySwitch(value: state.cameraOn),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _CameraFeed extends StatelessWidget {
  const _CameraFeed({required this.cameraOn, required this.s});

  static const double height = 350;

  final bool cameraOn;
  final AppStrings s;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: height,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(30),
        boxShadow: const [
          BoxShadow(
            color: Color(0xBF071226),
            offset: Offset(0, 26),
            blurRadius: 50,
            spreadRadius: -26,
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(30),
        child: DecoratedBox(
          decoration: BoxDecoration(
            gradient: const RadialGradient(
              center: Alignment(0, -0.16),
              radius: 0.8,
              colors: [RaaeyColors.feedTop, RaaeyColors.feedMid, RaaeyColors.feedBottom],
              stops: [0, 0.55, 1],
            ),
            border: Border.all(color: const Color(0x0FFFFFFF)),
            borderRadius: BorderRadius.circular(30),
          ),
          child: Stack(
            alignment: Alignment.center,
            children: [
              const _PerspectiveFloor(),
              const _ViewfinderCorners(),
              if (cameraOn) ...[
                const Positioned(
                  left: 0,
                  right: 0,
                  top: 0,
                  child: ScanLine(travel: height),
                ),
                Padding(
                  padding: const EdgeInsets.only(bottom: 68),
                  child: Semantics(
                    label: s.sitting,
                    image: true,
                    child: const SkeletonFigure(width: 196, height: 216),
                  ),
                ),
              ] else
                Padding(
                  padding: const EdgeInsets.fromLTRB(44, 0, 44, 68),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        width: 64,
                        height: 64,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          color: const Color(0x14FFFFFF),
                          shape: BoxShape.circle,
                          border: Border.all(color: const Color(0x1FFFFFFF)),
                        ),
                        child: const Icon(Icons.videocam_off_rounded, size: 30, color: Color(0xFFB9C6D6)),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        s.camPausedMsg,
                        textAlign: TextAlign.center,
                        style: rx(14, color: const Color(0xFFB9C6D6), height: 1.6),
                      ),
                    ],
                  ),
                ),
              Positioned(
                left: 14,
                right: 14,
                bottom: 14,
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(16),
                  child: BackdropFilter(
                    filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      decoration: BoxDecoration(
                        color: const Color(0x8C071226),
                        borderRadius: BorderRadius.circular(16),
                        border: Border.all(color: const Color(0x1AFFFFFF)),
                      ),
                      child: Row(
                        children: [
                          Container(
                            width: 28,
                            height: 28,
                            alignment: Alignment.center,
                            decoration: const BoxDecoration(
                              color: Color(0x295FE0B5),
                              shape: BoxShape.circle,
                            ),
                            child: const Icon(Icons.shield_rounded, size: 16, color: RaaeyColors.mintLine),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              s.privacyChip,
                              style: rx(12, color: const Color(0xFFE4E9EF), height: 1.5),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Floor grid seen in perspective behind the figure.
class _PerspectiveFloor extends StatelessWidget {
  const _PerspectiveFloor();

  @override
  Widget build(BuildContext context) {
    return Positioned(
      left: -160,
      right: -160,
      bottom: -20,
      height: 210,
      child: Transform(
        alignment: Alignment.bottomCenter,
        transform: Matrix4.identity()
          ..setEntry(3, 2, 1 / 240)
          ..rotateX(-1.01),
        child: ShaderMask(
          blendMode: BlendMode.dstIn,
          shaderCallback: (rect) => const LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0x00000000), Color(0xFF000000)],
            stops: [0, 0.7],
          ).createShader(rect),
          child: const GridLines(spacing: 34, color: Color(0x296FE0BC)),
        ),
      ),
    );
  }
}

class _ViewfinderCorners extends StatelessWidget {
  const _ViewfinderCorners();

  @override
  Widget build(BuildContext context) {
    const side = BorderSide(color: Color(0x61FFFFFF), width: 2);
    const r = Radius.circular(8);
    return const Positioned.fill(
      child: IgnorePointer(
        child: Stack(
          children: [
            Positioned(
              top: 18,
              left: 18,
              child: SizedBox(
                width: 22,
                height: 22,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    border: Border(top: side, left: side),
                    borderRadius: BorderRadius.only(topLeft: r),
                  ),
                ),
              ),
            ),
            Positioned(
              top: 18,
              right: 18,
              child: SizedBox(
                width: 22,
                height: 22,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    border: Border(top: side, right: side),
                    borderRadius: BorderRadius.only(topRight: r),
                  ),
                ),
              ),
            ),
            Positioned(
              bottom: 78,
              left: 18,
              child: SizedBox(
                width: 22,
                height: 22,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    border: Border(bottom: side, left: side),
                    borderRadius: BorderRadius.only(bottomLeft: r),
                  ),
                ),
              ),
            ),
            Positioned(
              bottom: 78,
              right: 18,
              child: SizedBox(
                width: 22,
                height: 22,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    border: Border(bottom: side, right: side),
                    borderRadius: BorderRadius.only(bottomRight: r),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatTile extends StatelessWidget {
  const _StatTile({required this.icon, required this.label, required this.value});

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return MergeSemantics(
      child: RaaeyCard(
        radius: 20,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            IconTile(icon, size: 32, radius: 10, iconSize: 18),
            const SizedBox(height: 10),
            Text(label, style: rx(12, color: RaaeyColors.inkSecondary)),
            const SizedBox(height: 2),
            Text(value, style: rx(17, weight: FontWeight.w600)),
          ],
        ),
      ),
    );
  }
}
