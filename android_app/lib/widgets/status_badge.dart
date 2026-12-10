// status_badge.dart — Online/Offline status pill indicator.

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/app_theme.dart';

class StatusBadge extends StatelessWidget {
  final bool online;
  final String onlineText;
  final String offlineText;

  const StatusBadge({
    super.key,
    required this.online,
    this.onlineText = 'Online',
    this.offlineText = 'Offline',
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final color = online ? c.success : c.danger;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 7,
            height: 7,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 6),
          Text(
            online ? onlineText : offlineText,
            style: GoogleFonts.inter(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}
