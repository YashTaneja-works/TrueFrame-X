// confidence_gauge.dart — Animated bar showing how likely a clip/frame is manipulated.
// Colour follows the risk band: green (low), amber (moderate), red (high).

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/app_theme.dart';

class ConfidenceGauge extends StatelessWidget {
  final double confidence; // 0.0 - 1.0
  final bool isDeepfake;
  final bool showLabels;
  final double height;

  const ConfidenceGauge({
    super.key,
    required this.confidence,
    required this.isDeepfake,
    this.showLabels = true,
    this.height = 10,
  });

  Color _indicatorColor(AppColors c) {
    if (confidence < 0.40) return c.success;
    if (confidence < 0.70) return c.warning;
    return c.danger;
  }

  String get _confidenceText {
    final pct = (confidence * 100).toStringAsFixed(0);
    if (confidence < 0.40) return '$pct% · Looks authentic';
    if (confidence < 0.70) return '$pct% · Some risk';
    return '$pct% · Likely manipulated';
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final color = _indicatorColor(c);
    final clamped = confidence.clamp(0.0, 1.0);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (showLabels) ...[
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Manipulation likelihood',
                style: GoogleFonts.inter(
                  fontSize: 12,
                  fontWeight: FontWeight.w500,
                  color: c.textMuted,
                ),
              ),
              Text(
                _confidenceText,
                style: GoogleFonts.inter(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: color,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
        ],
        ClipRRect(
          borderRadius: BorderRadius.circular(height / 2),
          child: Stack(
            children: [
              Container(
                height: height,
                width: double.infinity,
                color: c.cardAlt,
              ),
              TweenAnimationBuilder<double>(
                tween: Tween(begin: 0.0, end: clamped),
                duration: const Duration(milliseconds: 700),
                curve: Curves.easeOutCubic,
                builder: (context, val, _) {
                  return FractionallySizedBox(
                    widthFactor: val.clamp(0.02, 1.0),
                    child: Container(
                      height: height,
                      decoration: BoxDecoration(
                        color: color,
                        borderRadius: BorderRadius.circular(height / 2),
                      ),
                    ),
                  );
                },
              ),
            ],
          ),
        ),
        if (showLabels) ...[
          const SizedBox(height: 6),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('Authentic',
                  style: GoogleFonts.inter(fontSize: 11, color: c.textFaint)),
              Text('Manipulated',
                  style: GoogleFonts.inter(fontSize: 11, color: c.textFaint)),
            ],
          ),
        ],
      ],
    );
  }
}
