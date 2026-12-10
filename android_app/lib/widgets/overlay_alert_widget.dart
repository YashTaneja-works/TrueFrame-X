// overlay_alert_widget.dart — Floating System Notifier & Threat Alert for TrueFrame-X.
//
// Appears over third-party applications (Instagram, TikTok, YouTube, Reels):
//   1. Normal Mode (Pill): Sleek floating pill indicating active background monitoring.
//   2. Threat Mode (Card): Prominent crimson warning card when synthetic deepfakes are detected.
//
// Colours come from AppColors (light/dark). The overlay runs in its own engine, so the theme
// choice from Settings arrives as 'themeMode' in each overlay message ('system' follows the phone).

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_overlay_window/flutter_overlay_window.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/app_theme.dart';

class TrueFrameOverlayWidget extends StatefulWidget {
  const TrueFrameOverlayWidget({super.key});

  @override
  State<TrueFrameOverlayWidget> createState() => _TrueFrameOverlayWidgetState();
}

class _TrueFrameOverlayWidgetState extends State<TrueFrameOverlayWidget>
    with SingleTickerProviderStateMixin {
  late AnimationController _animController;
  late Animation<double> _glowAnim;
  late Animation<double> _pulseAnim;

  bool _isThreat = false;
  String _themeMode = 'system';
  String _statusText = 'TrueFrame-X · Guarding';
  Map<String, dynamic> _data = {
    'confidence': 0.88,
    'label': 'DEEPFAKE',
    'app': 'Social Media',
    'faces': 1,
  };

  StreamSubscription? _overlaySub;

  String _threatHeadline() {
    switch (_data['fakeType']) {
      case 'AI_GENERATED':
        return 'AI-GENERATED VIDEO';
      case 'FACE_DEEPFAKE':
        return 'FACE DEEPFAKE';
      case 'BOTH':
        return 'FACE DEEPFAKE + AI-GENERATED';
      default:
        return 'DEEPFAKE DETECTED';
    }
  }

  String _threatDetail() {
    switch (_data['fakeType']) {
      case 'AI_GENERATED':
        return 'This video looks computer-generated rather than filmed.';
      case 'FACE_DEEPFAKE':
        return 'A face on screen looks swapped or edited.';
      case 'BOTH':
        return 'AI-made video, and a face on screen looks swapped or edited.';
      default:
        return 'This content looks manipulated.';
    }
  }

  @override
  void initState() {
    super.initState();

    _animController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1100),
    )..repeat(reverse: true);

    _glowAnim = Tween<double>(begin: 4.0, end: 14.0).animate(
      CurvedAnimation(parent: _animController, curve: Curves.easeInOut),
    );

    _pulseAnim = Tween<double>(begin: 0.98, end: 1.02).animate(
      CurvedAnimation(parent: _animController, curve: Curves.easeInOut),
    );

    // Listen to messages forwarded from main app
    _overlaySub = FlutterOverlayWindow.overlayListener.listen((event) {
      if (event != null && event is Map) {
        final map = Map<String, dynamic>.from(event);
        setState(() {
          _data = map;
          if (map['themeMode'] is String) {
            _themeMode = map['themeMode'] as String;
          }
          if (map['isThreat'] == true || map['label'] == 'DEEPFAKE') {
            _isThreat = true;
            HapticFeedback.heavyImpact();
          } else {
            _isThreat = false;
            if (map['status'] != null) {
              _statusText = 'TrueFrame-X · ${map['status']}';
            }
          }
        });
      }
    });
  }

  @override
  void dispose() {
    _overlaySub?.cancel();
    _animController.dispose();
    super.dispose();
  }

  void _dismissAlert() async {
    setState(() {
      _isThreat = false;
      _statusText = 'TrueFrame-X · Guarding';
    });
    try {
      await FlutterOverlayWindow.resizeOverlay(
        WindowSize.matchParent,
        75,
        true,
      );
    } catch (_) {}
  }

  AppColors _colors(BuildContext context) {
    final dark = _themeMode == 'dark' ||
        (_themeMode == 'system' &&
            MediaQuery.platformBrightnessOf(context) == Brightness.dark);
    return dark ? AppColors.dark : AppColors.light;
  }

  @override
  Widget build(BuildContext context) {
    final c = _colors(context);
    return Material(
      color: Colors.transparent,
      child: AnimatedBuilder(
        animation: _animController,
        builder: (context, child) {
          if (!_isThreat) {
            return _buildFloatingStatusPill(c);
          } else {
            return _buildThreatAlertCard(c);
          }
        },
      ),
    );
  }

  // ── Mode 1: Compact Floating Status Pill (Active Notifier) ─────────────────

  Widget _buildFloatingStatusPill(AppColors c) {
    final shadow =
        Colors.black.withValues(alpha: c == AppColors.dark ? 0.5 : 0.18);
    return Center(
      child: Container(
        margin: const EdgeInsets.symmetric(horizontal: 16),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        decoration: BoxDecoration(
          color: c.surface.withValues(alpha: 0.94),
          borderRadius: BorderRadius.circular(30),
          border: Border.all(
            color: c.success.withValues(alpha: 0.75),
            width: 1.4,
          ),
          boxShadow: [
            BoxShadow(
              color: c.success.withValues(alpha: 0.28),
              blurRadius: _glowAnim.value,
              spreadRadius: 1,
            ),
            BoxShadow(
              color: shadow,
              blurRadius: 10,
              offset: const Offset(0, 4),
            ),
          ],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Pulsing Live Emerald Indicator
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: c.success,
                boxShadow: [
                  BoxShadow(
                    color: c.success,
                    blurRadius: _glowAnim.value / 2,
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Text(
              _statusText,
              style: GoogleFonts.inter(
                color: c.text,
                fontSize: 12.5,
                fontWeight: FontWeight.w600,
                letterSpacing: 0.3,
              ),
            ),
            const SizedBox(width: 10),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
              decoration: BoxDecoration(
                color: c.success.withValues(alpha: 0.2),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                'LIVE',
                style: GoogleFonts.inter(
                  color: c.success,
                  fontSize: 10,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ── Mode 2: Expanded Threat Alert Card ──────────────────────────────────────

  Widget _buildThreatAlertCard(AppColors c) {
    final shadow =
        Colors.black.withValues(alpha: c == AppColors.dark ? 0.8 : 0.25);
    final confidence = (_data['confidence'] as num? ?? 0.88).toDouble();
    final confidencePercent = (confidence * 100).round();
    final appSource = _data['app'] as String? ?? 'Screen Media';
    final faces = _data['faces'] as int? ?? 1;

    return Center(
      child: Transform.scale(
        scale: _pulseAnim.value,
        child: Container(
          margin: const EdgeInsets.symmetric(horizontal: 16),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: c.surface.withValues(alpha: 0.97),
            borderRadius: BorderRadius.circular(18),
            border: Border.all(
              color: c.danger,
              width: 1.8,
            ),
            boxShadow: [
              BoxShadow(
                color: c.danger.withValues(alpha: 0.45),
                blurRadius: _glowAnim.value,
                spreadRadius: 1,
              ),
              BoxShadow(
                color: shadow,
                blurRadius: 20,
                offset: const Offset(0, 8),
              ),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Header
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      color: c.danger.withValues(alpha: 0.2),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      Icons.warning_amber_rounded,
                      color: c.danger,
                      size: 20,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          _threatHeadline(),
                          style: GoogleFonts.inter(
                            color: c.danger,
                            fontWeight: FontWeight.w800,
                            fontSize: 13,
                            letterSpacing: 0.5,
                          ),
                        ),
                        Text(
                          '$appSource · $faces face(s) flagged',
                          style: GoogleFonts.inter(
                            color: c.textMuted,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: c.danger.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: c.danger.withValues(alpha: 0.5),
                        width: 1,
                      ),
                    ),
                    child: Text(
                      '$confidencePercent%',
                      style: GoogleFonts.inter(
                        color: c.danger,
                        fontWeight: FontWeight.w800,
                        fontSize: 13,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              // Description
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                decoration: BoxDecoration(
                  color: c.cardAlt,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Row(
                  children: [
                    Icon(Icons.info_outline, size: 14, color: c.textMuted),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _threatDetail(),
                        style: GoogleFonts.inter(
                          color: c.text,
                          fontSize: 11.5,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              // Action Buttons
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _dismissAlert,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: c.textMuted,
                        side: BorderSide(
                          color: c.border,
                        ),
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(10),
                        ),
                      ),
                      child: Text(
                        'Dismiss',
                        style: GoogleFonts.inter(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: ElevatedButton(
                      onPressed: _dismissAlert,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: c.danger,
                        foregroundColor: c.onColor,
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(10),
                        ),
                      ),
                      child: Text(
                        'Acknowledge',
                        style: GoogleFonts.inter(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
