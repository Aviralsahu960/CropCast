import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Vector sprout emblem matching the CropCast website logo.
class CropCastLogoMark extends StatelessWidget {
  final double size;
  final bool showShadow;

  const CropCastLogoMark({
    super.key,
    this.size = 64,
    this.showShadow = true,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFFF9DE88), Color(0xFFD49B1A)],
        ),
        borderRadius: BorderRadius.circular(size * 0.30),
        boxShadow: showShadow
            ? [
                BoxShadow(
                  color: const Color(0xFFD49B1A).withValues(alpha: 0.38),
                  blurRadius: size * 0.35,
                  offset: Offset(0, size * 0.12),
                ),
              ]
            : null,
      ),
      child: CustomPaint(
        painter: _SproutPainter(),
      ),
    );
  }
}

class _SproutPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final sx = size.width / 36.0;
    final sy = size.height / 36.0;

    final stemPaint = Paint()
      ..color = const Color(0xFF144B27)
      ..strokeWidth = 2.6 * sx
      ..strokeCap = StrokeCap.round
      ..style = PaintingStyle.stroke;
    canvas.drawLine(Offset(18 * sx, 30 * sy), Offset(18 * sx, 13.5 * sy), stemPaint);

    final leftLeaf = Path()
      ..moveTo(18 * sx, 19.5 * sy)
      ..cubicTo(11.5 * sx, 19.5 * sy, 8.2 * sx, 14.5 * sy, 9.0 * sx, 8.5 * sy)
      ..cubicTo(15.0 * sx, 8.5 * sy, 18.0 * sx, 12.8 * sy, 18.0 * sx, 19.5 * sy)
      ..close();
    canvas.drawPath(leftLeaf, Paint()..color = const Color(0xFF144B27));

    final rightLeaf = Path()
      ..moveTo(18 * sx, 15.5 * sy)
      ..cubicTo(24.5 * sx, 15.5 * sy, 27.8 * sx, 10.5 * sy, 27.0 * sx, 4.5 * sy)
      ..cubicTo(21.0 * sx, 4.5 * sy, 18.0 * sx, 8.8 * sy, 18.0 * sx, 15.5 * sy)
      ..close();
    canvas.drawPath(rightLeaf, Paint()..color = const Color(0xFF1F6E38));

    canvas.drawCircle(
      Offset(18 * sx, 27.2 * sy),
      2.1 * sx,
      Paint()..color = const Color(0xFF144B27).withValues(alpha: 0.45),
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Reusable animated nature background with rolling hills, swaying wheat stalks,
/// gentle wind ribbons, and sunlit floating motes.
class NatureBackground extends StatefulWidget {
  final Widget child;
  final bool darkTheme;

  const NatureBackground({
    super.key,
    required this.child,
    this.darkTheme = false,
  });

  @override
  State<NatureBackground> createState() => _NatureBackgroundState();
}

class _NatureBackgroundState extends State<NatureBackground>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 14),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        Positioned.fill(
          child: IgnorePointer(
            child: RepaintBoundary(
              child: AnimatedBuilder(
                animation: _controller,
                builder: (context, _) {
                  return CustomPaint(
                    painter: _FarmWindPainter(
                      progress: _controller.value,
                      darkTheme: widget.darkTheme,
                    ),
                  );
                },
              ),
            ),
          ),
        ),
        widget.child,
      ],
    );
  }
}

class _FarmWindPainter extends CustomPainter {
  final double progress;
  final bool darkTheme;

  const _FarmWindPainter({
    required this.progress,
    required this.darkTheme,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final t = progress * math.pi * 2;
    final rect = Offset.zero & size;

    // Sky gradient
    final skyColors = darkTheme
        ? const [Color(0xFF0E3A1E), Color(0xFF1A5B31), Color(0xFF3E8349)]
        : const [Color(0xFFEDF6EC), Color(0xFFE0EFE1), Color(0xFFF9F4E3)];
    canvas.drawRect(
      rect,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: skyColors,
        ).createShader(rect),
    );

    // Warm sunlit glow
    final sunCenter = Offset(size.width * 0.82, size.height * 0.16);
    final sunRadius = math.max(size.width, size.height) * 0.42;
    canvas.drawCircle(
      sunCenter,
      sunRadius,
      Paint()
        ..shader = RadialGradient(
          colors: darkTheme
              ? [
                  const Color(0xFFFFEFA8).withValues(alpha: 0.40),
                  const Color(0xFFF6D379).withValues(alpha: 0.12),
                  Colors.transparent,
                ]
              : [
                  const Color(0xFFFFE9A2).withValues(alpha: 0.45),
                  const Color(0xFFF5D06B).withValues(alpha: 0.12),
                  Colors.transparent,
                ],
        ).createShader(Rect.fromCircle(center: sunCenter, radius: sunRadius)),
    );

    // Gentle wind ribbons
    for (int i = 0; i < 4; i++) {
      final baseY = size.height * (0.20 + i * 0.16);
      final shift = ((progress + i * 0.27) % 1.0) * (size.width + 180) - 90;
      final wave = math.sin(t * 2 + i * 1.4) * 10;
      final path = Path()
        ..moveTo(shift, baseY)
        ..quadraticBezierTo(shift + 55, baseY - wave, shift + 115, baseY + 3);
      canvas.drawPath(
        path,
        Paint()
          ..color = (darkTheme ? Colors.white : const Color(0xFF2D7A43))
              .withValues(alpha: darkTheme ? 0.16 : 0.08)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.8
          ..strokeCap = StrokeCap.round,
      );
    }

    // Floating sunlit pollen / leaf motes
    for (int i = 0; i < 16; i++) {
      final px = (((i * 0.173 + progress * (0.35 + (i % 3) * 0.1)) % 1.1) - 0.05) *
          size.width;
      final py = (0.12 + (i * 0.055) % 0.72) * size.height +
          math.sin(t * 1.5 + i * 1.1) * 12;
      final radius = 1.6 + (i % 3) * 1.1;
      canvas.drawCircle(
        Offset(px, py),
        radius,
        Paint()
          ..color = (i.isEven ? const Color(0xFFF6D57A) : const Color(0xFF8CD17D))
              .withValues(alpha: darkTheme ? 0.42 : 0.28),
      );
    }

    // Layered rolling hills
    _drawHill(
      canvas,
      size,
      baseRatio: 0.78,
      amp: 20,
      freq: 3.4,
      shift: 0.5,
      color: darkTheme ? const Color(0xFF246538) : const Color(0xFFC5DFC2),
    );
    _drawHill(
      canvas,
      size,
      baseRatio: 0.86,
      amp: 16,
      freq: 4.2,
      shift: 2.1,
      color: darkTheme ? const Color(0xFF194F2A) : const Color(0xFF9AC599),
    );
    _drawHill(
      canvas,
      size,
      baseRatio: 0.93,
      amp: 12,
      freq: 4.8,
      shift: 3.8,
      color: darkTheme ? const Color(0xFF10391D) : const Color(0xFF6FA66E),
    );

    // Swaying wheat/crop stalks along foreground hills
    final stalkCount = darkTheme ? 36 : 24;
    for (int i = 0; i < stalkCount; i++) {
      final nx = i / stalkCount;
      final x = nx * size.width;
      final hillBase = _hillY(size, nx, 0.87, 16, 4.2, 2.1);
      final stalkH = (darkTheme ? 42.0 : 28.0) + (i % 4) * 7.0;
      final wind = math.sin(t * 2.0 + nx * 8.0 + i * 0.4) * 0.6 +
          math.sin(t + nx * 3.0) * 0.4;
      final bend = wind * (darkTheme ? 15.0 : 9.0) + 5.0;

      final tip = Offset(x + bend, hillBase - stalkH);
      final path = Path()
        ..moveTo(x, hillBase + 6)
        ..quadraticBezierTo(x + bend * 0.35, hillBase - stalkH * 0.5, tip.dx, tip.dy);
      canvas.drawPath(
        path,
        Paint()
          ..color = (darkTheme
                  ? const Color(0xFFE5B848)
                  : const Color(0xFF3E7B42))
              .withValues(alpha: darkTheme ? 0.48 : 0.22)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.6
          ..strokeCap = StrokeCap.round,
      );

      if (i.isEven) {
        canvas.drawCircle(
          tip,
          darkTheme ? 2.6 : 1.9,
          Paint()
            ..color = const Color(0xFFF6D57A)
                .withValues(alpha: darkTheme ? 0.68 : 0.35),
        );
      }
    }
  }

  double _hillY(
    Size size,
    double nx,
    double baseRatio,
    double amp,
    double freq,
    double shift,
  ) {
    return size.height * baseRatio +
        math.sin(nx * freq + shift) * amp +
        math.cos(nx * freq * 0.5 - shift * 0.5) * (amp * 0.4);
  }

  void _drawHill(
    Canvas canvas,
    Size size, {
    required double baseRatio,
    required double amp,
    required double freq,
    required double shift,
    required Color color,
  }) {
    final path = Path()..moveTo(0, size.height);
    const steps = 28;
    for (int i = 0; i <= steps; i++) {
      final nx = i / steps;
      path.lineTo(nx * size.width, _hillY(size, nx, baseRatio, amp, freq, shift));
    }
    path
      ..lineTo(size.width, size.height)
      ..close();
    canvas.drawPath(path, Paint()..color = color);
  }

  @override
  bool shouldRepaint(covariant _FarmWindPainter oldDelegate) {
    return oldDelegate.progress != progress || oldDelegate.darkTheme != darkTheme;
  }
}
