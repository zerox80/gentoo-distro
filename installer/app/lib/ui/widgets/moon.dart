import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../theme.dart';

/// Oboro's mark: a crescent moon behind a veil of haze (朧月).
class HazyMoon extends StatelessWidget {
  const HazyMoon({super.key, this.size = 48, this.glow = true});

  final double size;
  final bool glow;

  @override
  Widget build(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    return ExcludeSemantics(
      child: CustomPaint(
        size: Size.square(size),
        painter: _MoonPainter(dark: dark, glow: glow),
      ),
    );
  }
}

class _MoonPainter extends CustomPainter {
  _MoonPainter({required this.dark, required this.glow});

  final bool dark;
  final bool glow;

  @override
  void paint(Canvas canvas, Size size) {
    final r = size.width / 2;
    final center = Offset(r, r);
    final sky = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFF2B2370), Color(0xFF5B4FD6), Color(0xFF9B7BE0)],
      ).createShader(Offset.zero & size);
    canvas.drawCircle(center, r, sky);

    canvas.save();
    canvas.clipPath(Path()..addOval(Rect.fromCircle(center: center, radius: r)));
    if (glow) {
      canvas.drawCircle(
        center.translate(r * 0.12, -r * 0.05),
        r * 0.78,
        Paint()
          ..color = OboroColors.glow.withValues(alpha: 0.35)
          ..maskFilter = MaskFilter.blur(BlurStyle.normal, r * 0.35),
      );
    }
    // The crescent: a bright disc with a shifted disc of sky taken away.
    final moon = Path()..addOval(Rect.fromCircle(center: center.translate(r * 0.05, 0), radius: r * 0.46));
    final shadow = Path()..addOval(Rect.fromCircle(center: center.translate(r * 0.30, -r * 0.16), radius: r * 0.40));
    final crescent = Path.combine(PathOperation.difference, moon, shadow);
    canvas.drawPath(
      crescent,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFFFFF4E6), Color(0xFFF7C9A5)],
        ).createShader(Offset.zero & size),
    );
    // Haze drifting across.
    final haze = Paint()
      ..color = Colors.white.withValues(alpha: 0.28)
      ..maskFilter = MaskFilter.blur(BlurStyle.normal, r * 0.06);
    for (final (dy, width, dx) in [(0.18, 1.25, -0.15), (0.38, 0.95, 0.12), (0.56, 1.1, -0.05)]) {
      final y = r + r * dy;
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromCenter(center: Offset(r + r * dx, y), width: r * width, height: r * 0.11),
          Radius.circular(r * 0.06),
        ),
        haze,
      );
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_MoonPainter old) => old.dark != dark || old.glow != glow;
}

/// The soft background of the welcome page: haze and a few stars.
class SkyBackground extends StatelessWidget {
  const SkyBackground({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    return CustomPaint(painter: _SkyPainter(dark), child: child);
  }
}

class _SkyPainter extends CustomPainter {
  _SkyPainter(this.dark);

  final bool dark;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: dark
              ? const [Color(0xFF1D1A33), Color(0xFF17161D)]
              : const [Color(0xFFECE8FF), Color(0xFFF7F6FB)],
        ).createShader(rect),
    );
    final glowPaint = Paint()
      ..color = OboroColors.glow.withValues(alpha: dark ? 0.10 : 0.16)
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 80);
    canvas.drawCircle(Offset(size.width * 0.85, size.height * 0.05), size.shortestSide * 0.35, glowPaint);
    final indigo = Paint()
      ..color = OboroColors.indigo.withValues(alpha: dark ? 0.18 : 0.10)
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 90);
    canvas.drawCircle(Offset(size.width * 0.1, size.height * 0.2), size.shortestSide * 0.30, indigo);
    if (dark) {
      final random = math.Random(7);
      final star = Paint()..color = Colors.white.withValues(alpha: 0.5);
      for (var i = 0; i < 40; i++) {
        canvas.drawCircle(
          Offset(random.nextDouble() * size.width, random.nextDouble() * size.height * 0.5),
          random.nextDouble() * 1.1 + 0.3,
          star,
        );
      }
    }
  }

  @override
  bool shouldRepaint(_SkyPainter old) => old.dark != dark;
}
