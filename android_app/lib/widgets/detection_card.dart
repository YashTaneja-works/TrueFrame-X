// detection_card.dart — List card for a single detection result.
// Tapping opens the full forensic detail sheet.

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '../models/detection_result.dart';
import '../theme/app_theme.dart';
import 'detection_detail_sheet.dart';

class DetectionCard extends StatelessWidget {
  final DetectionResult result;
  final bool compact;

  const DetectionCard({
    super.key,
    required this.result,
    this.compact = false,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final isDeepfake = result.isDeepfake;
    final color = _labelColor(c, result.label);

    return Material(
      color: c.card,
      borderRadius: BorderRadius.circular(20),
      child: InkWell(
        onTap: () => DetectionDetailSheet.show(context, result),
        borderRadius: BorderRadius.circular(20),
        child: Ink(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(20),
            border: Border.all(
              color: isDeepfake ? c.danger.withValues(alpha: 0.4) : c.border,
            ),
          ),
          child: Padding(
            padding: EdgeInsets.symmetric(
              horizontal: 14,
              vertical: compact ? 12 : 14,
            ),
            child: Row(
              children: [
                Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Icon(_labelIcon(result), color: color, size: 22),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Flexible(
                            child: Text(
                              _title(result),
                              style: GoogleFonts.inter(
                                fontSize: compact ? 14 : 15,
                                fontWeight: FontWeight.w700,
                                color: c.text,
                              ),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                          if (result.sourceApp != null) ...[
                            const SizedBox(width: 6),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 7, vertical: 2),
                              decoration: BoxDecoration(
                                color: c.cardAlt,
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Text(
                                result.sourceApp!,
                                style: GoogleFonts.inter(
                                  fontSize: 10,
                                  color: c.textMuted,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                      const SizedBox(height: 3),
                      Text(
                        '${_buildSubtitle()} · ${_formatTimestamp(result.timestamp)}',
                        style: GoogleFonts.inter(
                          fontSize: 12,
                          color: c.textFaint,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    '${result.confidencePercent}%',
                    style: GoogleFonts.inter(
                      fontSize: 13,
                      fontWeight: FontWeight.w800,
                      color: color,
                    ),
                  ),
                ),
                Icon(Icons.chevron_right_rounded, color: c.textFaint, size: 20),
              ],
            ),
          ),
        ),
      ),
    );
  }

  String _title(DetectionResult r) {
    switch (r.label) {
      case 'DEEPFAKE':
        return DetectionResult.fakeTypeTitle(r.fakeType);
      case 'REAL':
        return 'Looks authentic';
      case 'NO_FACE':
        return 'No face found';
      case 'UNCERTAIN':
        return 'Unable to tell';
      default:
        return 'Analysis error';
    }
  }

  String _buildSubtitle() {
    final faces = result.facesDetected;
    return '$faces ${faces == 1 ? 'face' : 'faces'} · '
        '${result.inferenceTimeMs.toStringAsFixed(0)} ms';
  }

  String _formatTimestamp(DateTime dt) {
    final diff = DateTime.now().difference(dt);
    if (diff.inMinutes < 1) return 'Just now';
    if (diff.inMinutes < 60) return '${diff.inMinutes}m ago';
    if (diff.inHours < 24) return '${diff.inHours}h ago';
    return DateFormat('MMM d').format(dt);
  }

  Color _labelColor(AppColors c, String label) {
    switch (label) {
      case 'DEEPFAKE':
        return c.danger;
      case 'REAL':
        return c.success;
      case 'NO_FACE':
        return c.info;
      case 'UNCERTAIN':
        return c.warning;
      default:
        return c.textFaint;
    }
  }

  IconData _labelIcon(DetectionResult r) {
    switch (r.label) {
      case 'DEEPFAKE':
        return r.isAiGenerated ? Icons.auto_awesome_rounded : Icons.warning_amber_rounded;
      case 'REAL':
        return Icons.verified_user_rounded;
      case 'NO_FACE':
        return Icons.face_retouching_off_rounded;
      case 'UNCERTAIN':
        return Icons.help_outline_rounded;
      default:
        return Icons.error_outline_rounded;
    }
  }
}
