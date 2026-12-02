import 'package:flutter/widgets.dart';
import 'package:flutter_svg/flutter_svg.dart';

/// The approved Raaey logo files (never redrawn or recoloured).
abstract final class RaaeyLogo {
  static Widget primary({double height = 32}) => SvgPicture.asset(
        'assets/brand/raaey-primary.svg',
        height: height,
        semanticsLabel: 'راعي',
      );

  static Widget symbol({double width = 30}) => SvgPicture.asset(
        'assets/brand/raaey-symbol.svg',
        width: width,
        excludeFromSemantics: true,
      );
}
