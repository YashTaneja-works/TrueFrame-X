// feedback_bar.dart — "Was this result right?" card for the user feedback loop.
//
// Correct  -> confirms the verdict.
// Wrong    -> asks what the media really is (Real / AI-generated / Face deepfake) and uploads it, so the
//             backend can keep it as training data for the next retrain (training/export_feedback.py).

import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';

import '../services/app_state.dart';
import '../services/detection_api_service.dart';
import '../theme/app_theme.dart';

class FeedbackBar extends StatefulWidget {
  /// Verdict that was shown, e.g. DEEPFAKE / REAL / UNCERTAIN / AUTHENTIC / AI_GENERATED / FACE_DEEPFAKE.
  final String predictedLabel;
  final String? predictedFakeType;
  final String mediaType; // photo | video | frame
  final int? detectionId;
  final Map<String, double?>? scores;
  final Uint8List? bytes;
  final String? filePath;
  final String? fileName;

  const FeedbackBar({
    super.key,
    required this.predictedLabel,
    required this.mediaType,
    this.predictedFakeType,
    this.detectionId,
    this.scores,
    this.bytes,
    this.filePath,
    this.fileName,
  });

  @override
  State<FeedbackBar> createState() => _FeedbackBarState();
}

class _FeedbackBarState extends State<FeedbackBar> {
  bool _sending = false;
  String? _done; // message shown once feedback is sent

  bool get _shownFake => const {
        'DEEPFAKE',
        'FACE_DEEPFAKE',
        'AI_GENERATED',
        'BOTH'
      }.contains(widget.predictedLabel.toUpperCase());

  /// Uncertain / insufficient verdicts have nothing to confirm: the user is just asked what it is.
  bool get _undecided => const {'UNCERTAIN', 'INSUFFICIENT', 'NO_FACE'}
      .contains(widget.predictedLabel.toUpperCase());

  /// The label the user implicitly confirms by tapping "Correct".
  String get _confirmedLabel {
    if (!_shownFake) return 'REAL';
    final t = (widget.predictedFakeType ?? widget.predictedLabel).toUpperCase();
    return t == 'FACE_DEEPFAKE' ? 'FACE_DEEPFAKE' : 'AI_GENERATED';
  }

  Future<void> _send(String userLabel) async {
    setState(() => _sending = true);
    final url = context.read<AppState>().settings.backendUrl;
    final r = await DetectionApiService.getInstance(url).submitFeedback(
      userLabel: userLabel,
      predictedLabel: widget.predictedLabel,
      predictedFakeType: widget.predictedFakeType,
      mediaType: widget.mediaType,
      detectionId: widget.detectionId,
      scores: widget.scores,
      bytes: widget.bytes,
      filePath: widget.filePath,
      fileName: widget.fileName,
    );
    if (!mounted) return;
    setState(() {
      _sending = false;
      if (r == null) {
        _done = null;
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
              content:
                  Text('Could not send feedback — is the server reachable?')),
        );
      } else if (r['is_correct'] == true) {
        _done = 'Thanks for confirming!';
      } else {
        _done = r['media_saved'] == true
            ? 'Thanks! Saved to help retrain the detector.'
            : 'Thanks! Your correction was recorded.';
      }
    });
  }

  Future<void> _askWhatItIs() async {
    final c = context.ac;
    final choice = await showModalBottomSheet<String>(
      context: context,
      builder: (ctx) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 8),
              child: Text('What is it actually?',
                  style: GoogleFonts.inter(
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                      color: c.text)),
            ),
            for (final (label, value, icon, color) in [
              ('Real', 'REAL', Icons.verified_outlined, c.success),
              (
                'AI-generated',
                'AI_GENERATED',
                Icons.auto_awesome_outlined,
                c.warning
              ),
              (
                'Face deepfake',
                'FACE_DEEPFAKE',
                Icons.face_retouching_off_outlined,
                c.danger
              ),
            ])
              if (_undecided || value != _confirmedLabel)
                ListTile(
                  leading: Icon(icon, color: color),
                  title: Text(label, style: TextStyle(color: c.text)),
                  onTap: () => Navigator.pop(ctx, value),
                ),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
    if (choice != null) await _send(choice);
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: c.cardAlt,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: c.border),
      ),
      child: _done != null
          ? Row(children: [
              Icon(Icons.check_circle_outline_rounded,
                  color: c.success, size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Text(_done!,
                    style: GoogleFonts.inter(fontSize: 13, color: c.text)),
              ),
            ])
          : Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                    _undecided
                        ? 'Do you know what this is?'
                        : 'Was this result right?',
                    style: GoogleFonts.inter(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: c.text)),
                const SizedBox(height: 2),
                Text('Your answer helps improve the detector.',
                    style: GoogleFonts.inter(fontSize: 12, color: c.textMuted)),
                const SizedBox(height: 10),
                if (_sending)
                  const Center(
                      child: Padding(
                    padding: EdgeInsets.all(6),
                    child: SizedBox(
                        width: 22,
                        height: 22,
                        child: CircularProgressIndicator(strokeWidth: 2)),
                  ))
                else if (_undecided)
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      icon: Icon(Icons.help_outline_rounded,
                          size: 18, color: c.primary),
                      label: const Text('Tell us what it is'),
                      onPressed: _askWhatItIs,
                    ),
                  )
                else
                  Row(children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        icon: Icon(Icons.thumb_up_alt_outlined,
                            size: 18, color: c.success),
                        label: const Text('Correct'),
                        onPressed: () => _send(_confirmedLabel),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: OutlinedButton.icon(
                        icon: Icon(Icons.thumb_down_alt_outlined,
                            size: 18, color: c.danger),
                        label: const Text('Wrong'),
                        onPressed: _askWhatItIs,
                      ),
                    ),
                  ]),
              ],
            ),
    );
  }
}
