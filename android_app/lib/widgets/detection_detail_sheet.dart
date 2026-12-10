// detection_detail_sheet.dart — Detailed result sheet: verdict, evidence breakdown, heatmap, run details.

import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../models/detection_result.dart';
import '../services/app_state.dart';
import '../theme/app_theme.dart';
import 'confidence_gauge.dart';
import 'estimate_note.dart';
import 'feedback_bar.dart';

class DetectionDetailSheet extends StatelessWidget {
  final DetectionResult result;

  const DetectionDetailSheet({super.key, required this.result});

  static void show(BuildContext context, DetectionResult result) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => DetectionDetailSheet(result: result),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final isFake = result.isDeepfake;
    final themeColor = isFake ? c.danger : c.success;

    return SizedBox(
      height: MediaQuery.of(context).size.height * 0.88,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 8, 8),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Result details',
                        style: GoogleFonts.inter(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                          color: c.text,
                        ),
                      ),
                      Text(
                        DateFormat('MMM d, yyyy · h:mm a')
                            .format(result.timestamp),
                        style:
                            GoogleFonts.inter(fontSize: 12, color: c.textFaint),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  icon: Icon(Icons.close_rounded, color: c.textMuted),
                  onPressed: () => Navigator.pop(context),
                ),
              ],
            ),
          ),
          Divider(color: c.border),
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 32),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _VerdictBanner(result: result, color: themeColor),
                  const SizedBox(height: 18),
                  ConfidenceGauge(
                    confidence: result.confidence,
                    isDeepfake: result.isDeepfake,
                    height: 12,
                  ),
                  const SizedBox(height: 28),
                  const _SectionTitle('What the checks found'),
                  const SizedBox(height: 12),
                  _MetricProgressTile(
                    title: 'Face texture',
                    description: 'Blending seams, edge warping and skin detail',
                    value: result.spatialArtifactScore,
                    icon: Icons.blur_on_rounded,
                    accentColor: c.primary,
                  ),
                  const SizedBox(height: 10),
                  _MetricProgressTile(
                    title: 'Frequency pattern',
                    description:
                        'Unnatural high-frequency traces left by generators',
                    value: result.frequencyArtifactScore,
                    icon: Icons.graphic_eq_rounded,
                    accentColor: c.info,
                  ),
                  const SizedBox(height: 10),
                  _MetricProgressTile(
                    title: 'Face consistency',
                    description: 'Eye detail, symmetry and facial landmarks',
                    value: result.blendingScore,
                    icon: Icons.remove_red_eye_outlined,
                    accentColor: c.warning,
                  ),
                  const SizedBox(height: 28),
                  const _SectionTitle('Attention map'),
                  const SizedBox(height: 10),
                  _GradCamPreview(result: result),
                  const SizedBox(height: 28),
                  const _SectionTitle('Scan info'),
                  const SizedBox(height: 10),
                  _MetadataCard(result: result),
                  const SizedBox(height: 14),
                  const EstimateNote(),
                  const SizedBox(height: 24),
                  FeedbackBar(
                    predictedLabel: result.label,
                    predictedFakeType: result.fakeType,
                    mediaType: 'frame',
                    detectionId: result.recordId,
                    scores: {
                      'face': result.faceSwapRisk,
                      'ai': result.aiGeneratedScore,
                    },
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton.icon(
                          icon: const Icon(Icons.copy_rounded, size: 18),
                          label: const Text('Copy report'),
                          onPressed: () {
                            Clipboard.setData(ClipboardData(
                              text: result.toJson().toString(),
                            ));
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Report copied to clipboard'),
                                duration: Duration(seconds: 2),
                              ),
                            );
                          },
                        ),
                      ),
                      if (result.recordId != null) ...[
                        const SizedBox(width: 12),
                        Expanded(
                          child: OutlinedButton.icon(
                            icon: Icon(Icons.delete_outline_rounded,
                                size: 18, color: c.danger),
                            label: Text('Delete',
                                style: TextStyle(color: c.danger)),
                            style: OutlinedButton.styleFrom(
                              side: BorderSide(
                                  color: c.danger.withValues(alpha: 0.5)),
                            ),
                            onPressed: () {
                              context
                                  .read<AppState>()
                                  .deleteHistoryItem(result.recordId!);
                              Navigator.pop(context);
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(
                                  content: Text('Removed from history'),
                                  duration: Duration(seconds: 2),
                                ),
                              );
                            },
                          ),
                        ),
                      ],
                    ],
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

class _SectionTitle extends StatelessWidget {
  final String text;
  const _SectionTitle(this.text);

  @override
  Widget build(BuildContext context) {
    return Text(
      text,
      style: GoogleFonts.inter(
        fontSize: 15,
        fontWeight: FontWeight.w700,
        color: context.ac.text,
      ),
    );
  }
}

// ── Verdict Banner ─────────────────────────────────────────────────────────────

class _VerdictBanner extends StatelessWidget {
  final DetectionResult result;
  final Color color;

  const _VerdictBanner({required this.result, required this.color});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        children: [
          Container(
            width: 56,
            height: 56,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.16),
              shape: BoxShape.circle,
            ),
            child: Text(
              '${result.confidencePercent}%',
              style: GoogleFonts.inter(
                fontSize: 15,
                fontWeight: FontWeight.w800,
                color: color,
              ),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  result.riskCategory,
                  style: GoogleFonts.inter(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: c.text,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  result.notes ??
                      (result.isDeepfake
                          ? result.fakeTypeExplanation
                          : 'No signs of face manipulation were found.'),
                  style: GoogleFonts.inter(fontSize: 12, color: c.textMuted),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

// ── Metric Progress Tile ───────────────────────────────────────────────────────

class _MetricProgressTile extends StatelessWidget {
  final String title;
  final String description;
  final double value; // 0.0 - 1.0
  final IconData icon;
  final Color accentColor;

  const _MetricProgressTile({
    required this.title,
    required this.description,
    required this.value,
    required this.icon,
    required this.accentColor,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final pct = (value.clamp(0.0, 1.0) * 100).round();

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: c.cardAlt,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: accentColor, size: 18),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: GoogleFonts.inter(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: c.text,
                  ),
                ),
              ),
              Text(
                '$pct%',
                style: GoogleFonts.inter(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: accentColor,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            description,
            style: GoogleFonts.inter(fontSize: 12, color: c.textFaint),
          ),
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: value.clamp(0.0, 1.0),
              minHeight: 6,
              backgroundColor: c.border,
              valueColor: AlwaysStoppedAnimation(accentColor),
            ),
          ),
        ],
      ),
    );
  }
}

// ── Grad-CAM Heatmap Preview ───────────────────────────────────────────────────

class _GradCamPreview extends StatelessWidget {
  final DetectionResult result;

  const _GradCamPreview({required this.result});

  void _showZoomDialog(BuildContext context, Uint8List imageBytes) {
    showDialog(
      context: context,
      builder: (ctx) => Dialog(
        insetPadding: const EdgeInsets.all(12),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 12, 8, 8),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Attention map',
                    style: GoogleFonts.inter(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                      color: ctx.ac.text,
                    ),
                  ),
                  IconButton(
                    icon: Icon(Icons.close_rounded, color: ctx.ac.textMuted),
                    onPressed: () => Navigator.pop(ctx),
                  ),
                ],
              ),
            ),
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: InteractiveViewer(
                minScale: 0.8,
                maxScale: 4.5,
                child: Image.memory(imageBytes, fit: BoxFit.contain),
              ),
            ),
            const SizedBox(height: 14),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final isFake = result.isDeepfake;
    final themeColor = isFake ? c.danger : c.success;
    final gradcamBytes =
        result.gradcamImage != null && result.gradcamImage!.isNotEmpty
            ? base64Decode(result.gradcamImage!)
            : null;

    if (gradcamBytes != null) {
      return Container(
        decoration: BoxDecoration(
          color: c.cardAlt,
          borderRadius: BorderRadius.circular(20),
        ),
        clipBehavior: Clip.antiAlias,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Row(
                      children: [
                        Icon(
                          isFake
                              ? Icons.warning_amber_rounded
                              : Icons.verified_rounded,
                          color: themeColor,
                          size: 16,
                        ),
                        const SizedBox(width: 6),
                        Flexible(
                          child: Text(
                            isFake
                                ? 'Suspicious areas highlighted'
                                : 'No suspicious areas',
                            style: GoogleFonts.inter(
                              fontSize: 13,
                              fontWeight: FontWeight.w700,
                              color: themeColor,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  TextButton.icon(
                    onPressed: () => _showZoomDialog(context, gradcamBytes),
                    icon: const Icon(Icons.zoom_in_rounded, size: 18),
                    label: const Text('Zoom'),
                  ),
                ],
              ),
            ),
            Image.memory(
              gradcamBytes,
              width: double.infinity,
              height: 220,
              fit: BoxFit.cover,
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(14, 10, 14, 12),
              child: Text(
                isFake
                    ? 'Warm colours mark areas the model found most unusual, such as blending seams around the eyes and face edge.'
                    : 'Evenly spread colours suggest natural skin texture and consistent lighting.',
                style: GoogleFonts.inter(
                    fontSize: 12, color: c.textMuted, height: 1.35),
              ),
            ),
          ],
        ),
      );
    }

    // No heatmap bytes available: show a simple placeholder.
    return Container(
      height: 150,
      width: double.infinity,
      decoration: BoxDecoration(
        color: c.cardAlt,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Stack(
        alignment: Alignment.center,
        children: [
          CustomPaint(
            size: const Size(180, 140),
            painter: _ForensicFaceMeshPainter(
              color: themeColor,
              isDeepfake: isFake,
            ),
          ),
          Positioned(
            bottom: 10,
            child: Text(
              'Heatmap not available for this scan',
              style: GoogleFonts.inter(fontSize: 12, color: c.textFaint),
            ),
          ),
        ],
      ),
    );
  }
}

class _ForensicFaceMeshPainter extends CustomPainter {
  final Color color;
  final bool isDeepfake;

  _ForensicFaceMeshPainter({required this.color, required this.isDeepfake});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color.withValues(alpha: 0.55)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.4;

    final cx = size.width / 2;
    final cy = size.height / 2 - 8;

    canvas.drawOval(
      Rect.fromCenter(center: Offset(cx, cy), width: 70, height: 90),
      paint,
    );

    final leftEye = Offset(cx - 15, cy - 11);
    final rightEye = Offset(cx + 15, cy - 11);
    canvas.drawCircle(leftEye, 5, paint);
    canvas.drawCircle(rightEye, 5, paint);

    canvas.drawLine(Offset(cx, cy - 4), Offset(cx, cy + 10), paint);

    final mouthPath = Path()
      ..moveTo(cx - 14, cy + 22)
      ..quadraticBezierTo(cx, cy + 28, cx + 14, cy + 22);
    canvas.drawPath(mouthPath, paint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

// ── Scan Info Card ─────────────────────────────────────────────────────────────

class _MetadataCard extends StatelessWidget {
  final DetectionResult result;

  const _MetadataCard({required this.result});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      decoration: BoxDecoration(
        color: c.cardAlt,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: [
          _MetaRow(label: 'Model', value: result.modelVersion),
          Divider(color: c.border),
          _MetaRow(
              label: 'Analysis time',
              value: '${result.inferenceTimeMs.toStringAsFixed(0)} ms'),
          Divider(color: c.border),
          _MetaRow(label: 'Source', value: result.sourceApp ?? 'Live monitor'),
          Divider(color: c.border),
          _MetaRow(
            label: 'Faces found',
            value: '${result.facesDetected}',
          ),
          Divider(color: c.border),
          _MetaRow(
            label: 'Flag threshold',
            value: '${(result.threshold * 100).round()}%',
          ),
        ],
      ),
    );
  }
}

class _MetaRow extends StatelessWidget {
  final String label;
  final String value;

  const _MetaRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 9),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label,
              style: GoogleFonts.inter(fontSize: 13, color: c.textMuted)),
          Flexible(
            child: Text(
              value,
              textAlign: TextAlign.end,
              style: GoogleFonts.inter(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: c.text,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
