// video_analyzer_screen.dart — Pick a video, run the two independent detectors, show one of four states.
//
// States (project plan §20): Likely Authentic (green) · Potential Face Deepfake (red) ·
// Potential AI-Generated Video (purple) · Unable to Determine (grey).
// Face and AI detectors are independent switches; a disabled detector is not executed on the server.

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/detection_result.dart';
import '../widgets/feedback_bar.dart';
import '../services/app_state.dart';
import '../services/detection_api_service.dart';
import '../theme/app_theme.dart';

class VideoAnalyzerScreen extends StatefulWidget {
  const VideoAnalyzerScreen({super.key});

  @override
  State<VideoAnalyzerScreen> createState() => _VideoAnalyzerScreenState();
}

class _VideoAnalyzerScreenState extends State<VideoAnalyzerScreen> {
  final ImagePicker _picker = ImagePicker();

  bool _faceEnabled = true;
  bool _aiEnabled = true;
  String _mode = 'balanced';
  String _sensitivity = 'medium';

  XFile? _video;
  bool _busy = false;
  double _upload = 0;
  String? _error;
  VideoAnalysisResult? _result;

  @override
  void initState() {
    super.initState();
    _loadPrefs();
  }

  Future<void> _loadPrefs() async {
    final p = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _faceEnabled = p.getBool('faceEnabled') ?? true;
      _aiEnabled = p.getBool('aiEnabled') ?? true;
      _mode = p.getString('analysisMode') ?? 'balanced';
      _sensitivity = p.getString('sensitivity') ?? 'medium';
    });
  }

  Future<void> _savePrefs() async {
    final p = await SharedPreferences.getInstance();
    await p.setBool('faceEnabled', _faceEnabled);
    await p.setBool('aiEnabled', _aiEnabled);
    await p.setString('analysisMode', _mode);
    await p.setString('sensitivity', _sensitivity);
  }

  Future<void> _pick(ImageSource source) async {
    try {
      final f = source == ImageSource.gallery
          ? await _picker.pickVideo(source: source)
          : await _picker.pickVideo(
              source: source, maxDuration: const Duration(seconds: 60));
      if (f == null) return;
      setState(() {
        _video = f;
        _result = null;
        _error = null;
      });
    } catch (e) {
      setState(() => _error = 'Could not open video: $e');
    }
  }

  Future<void> _analyze() async {
    final video = _video;
    if (video == null || _busy) return;
    if (!_faceEnabled && !_aiEnabled) {
      setState(() => _error = 'Enable at least one detector.');
      return;
    }
    final url = context.read<AppState>().settings.backendUrl;
    setState(() {
      _busy = true;
      _upload = 0;
      _error = null;
      _result = null;
    });
    try {
      final r = await DetectionApiService.getInstance(url).analyzeVideo(
        filePath: video.path,
        fileName: video.name,
        faceEnabled: _faceEnabled,
        aiEnabled: _aiEnabled,
        mode: _mode,
        sensitivity: _sensitivity,
        onUploadProgress: (v) {
          if (mounted) setState(() => _upload = v);
        },
      );
      if (mounted) setState(() => _result = r);
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  // ── Presentation helpers ───────────────────────────────────────────────────

  (Color, IconData) _stateStyle(String s) {
    final c = context.ac;
    switch (s) {
      case 'AUTHENTIC':
        return (c.success, Icons.verified_rounded);
      case 'FACE_DEEPFAKE':
        return (c.danger, Icons.warning_amber_rounded);
      case 'AI_GENERATED':
        return (const Color(0xFF8B5CF6), Icons.smart_toy_rounded);
      default:
        return (c.textFaint, Icons.help_outline_rounded);
    }
  }

  String _pct(double? v) => v == null ? '—' : '${(v * 100).round()}%';

  Widget _toggle(
      String title, String subtitle, bool value, ValueChanged<bool> onChanged) {
    final c = context.ac;
    return SwitchListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(title,
          style: TextStyle(fontWeight: FontWeight.w600, color: c.text)),
      subtitle:
          Text(subtitle, style: TextStyle(fontSize: 12.5, color: c.textMuted)),
      value: value,
      onChanged: _busy
          ? null
          : (v) {
              setState(() => onChanged(v));
              _savePrefs();
            },
    );
  }

  Widget _segmented(String label, List<String> options, String value,
      ValueChanged<String> onChanged) {
    final c = context.ac;
    return Row(
      children: [
        SizedBox(
            width: 92,
            child: Text(label, style: TextStyle(color: c.textMuted))),
        Expanded(
          child: SegmentedButton<String>(
            showSelectedIcon: false,
            style: SegmentedButton.styleFrom(
              side: BorderSide(color: c.border),
              selectedBackgroundColor: c.primary.withValues(alpha: 0.14),
              selectedForegroundColor: c.primary,
              foregroundColor: c.textMuted,
            ),
            segments: [
              for (final o in options)
                ButtonSegment(
                    value: o,
                    label: Text('${o[0].toUpperCase()}${o.substring(1)}')),
            ],
            selected: {value},
            onSelectionChanged: _busy
                ? null
                : (s) {
                    setState(() => onChanged(s.first));
                    _savePrefs();
                  },
          ),
        ),
      ],
    );
  }

  Widget _detectorRow(String name, DetectorEvidence e) {
    final c = context.ac;
    String text;
    Color color = c.textMuted;
    if (!e.enabled) {
      text = 'Off';
    } else if (!e.available) {
      text = 'Unavailable — ${e.note}';
    } else if (e.validFrames == 0) {
      text = 'No usable frames';
    } else if (e.flagged) {
      text = 'Suspicious · ${_pct(e.score)} (flag level ${_pct(e.threshold)})';
      color = c.danger;
    } else {
      text = 'Looks fine · ${_pct(e.score)} (flag level ${_pct(e.threshold)})';
      color = c.success;
    }
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 116,
            child: Text(name,
                style: TextStyle(fontWeight: FontWeight.w600, color: c.text)),
          ),
          Expanded(child: Text(text, style: TextStyle(color: color))),
        ],
      ),
    );
  }

  Widget _resultCard(VideoAnalysisResult r) {
    final c = context.ac;
    final (color, icon) = _stateStyle(r.state);
    return Card(
      color: c.card,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: color.withValues(alpha: 0.45), width: 1.5),
      ),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.14),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(icon, color: color, size: 26),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(r.headline,
                      style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                          color: color)),
                ),
              ],
            ),
            if (r.confidence != null) ...[
              const SizedBox(height: 10),
              Text('Confidence: ${_pct(r.confidence)}',
                  style: TextStyle(fontSize: 15, color: c.text)),
            ],
            const Divider(height: 28),
            _detectorRow('Face deepfake', r.face),
            _detectorRow('AI-generated', r.ai),
            const SizedBox(height: 10),
            Text(
              '${r.framesRead} frames checked · ${r.mode} mode · ${r.sensitivity} sensitivity · ${r.latencySeconds}s',
              style: TextStyle(fontSize: 12, color: c.textFaint),
            ),
            const SizedBox(height: 6),
            Text(
              'This is an estimate, not proof. New AI generators and heavy compression can cause mistakes.',
              style: TextStyle(fontSize: 12, color: c.textFaint),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 100),
        children: [
          // Pick area
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: c.card,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: c.border),
            ),
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: c.primary.withValues(alpha: 0.12),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    _video == null
                        ? Icons.video_library_rounded
                        : Icons.check_circle_rounded,
                    color: _video == null ? c.primary : c.success,
                    size: 32,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  _video == null ? 'Check a video' : 'Video ready',
                  style: TextStyle(
                      fontSize: 18, fontWeight: FontWeight.w700, color: c.text),
                ),
                const SizedBox(height: 4),
                Text(
                  _video == null
                      ? 'Choose a clip or record a new one and we will look for fake faces and AI-generated footage.'
                      : _video!.name,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 13, color: c.textMuted),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed:
                            _busy ? null : () => _pick(ImageSource.gallery),
                        icon: const Icon(Icons.folder_open_rounded),
                        label: const Text('Choose video'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed:
                            _busy ? null : () => _pick(ImageSource.camera),
                        icon: const Icon(Icons.videocam_outlined),
                        label: const Text('Record'),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          SizedBox(
            height: 54,
            child: FilledButton.icon(
              onPressed: (_video == null || _busy) ? null : _analyze,
              icon: const Icon(Icons.search_rounded),
              label: Text(_busy ? 'Checking…' : 'Check video'),
            ),
          ),
          if (_busy) ...[
            const SizedBox(height: 14),
            ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: LinearProgressIndicator(
                value: _upload < 1 ? _upload : null,
                minHeight: 5,
                backgroundColor: c.cardAlt,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              _upload < 1
                  ? 'Uploading ${(_upload * 100).round()}%'
                  : 'Analyzing frames…',
              style: TextStyle(fontSize: 12.5, color: c.textMuted),
            ),
          ],
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: TextStyle(color: c.danger)),
          ],
          if (_result != null) ...[
            const SizedBox(height: 16),
            _resultCard(_result!),
            if (_video != null) ...[
              const SizedBox(height: 12),
              FeedbackBar(
                key: ObjectKey(_result),
                predictedLabel: _result!.state,
                predictedFakeType: const {'FACE_DEEPFAKE', 'AI_GENERATED'}
                        .contains(_result!.state)
                    ? _result!.state
                    : null,
                mediaType: 'video',
                scores: {'face': _result!.face.score, 'ai': _result!.ai.score},
                filePath: _video!.path,
                fileName: _video!.name,
              ),
            ],
          ],
          const SizedBox(height: 16),
          // Settings
          Container(
            padding: const EdgeInsets.fromLTRB(18, 14, 18, 18),
            decoration: BoxDecoration(
              color: c.card,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: c.border),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('What to check',
                    style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 16,
                        color: c.text)),
                const SizedBox(height: 4),
                _toggle('Face deepfakes', 'Swapped or edited faces',
                    _faceEnabled, (v) => _faceEnabled = v),
                _toggle('AI-generated video', 'Footage made entirely by AI',
                    _aiEnabled, (v) => _aiEnabled = v),
                const SizedBox(height: 8),
                _segmented('Speed', const ['fast', 'balanced', 'accurate'],
                    _mode, (v) => _mode = v),
                const SizedBox(height: 10),
                _segmented('Strictness', const ['low', 'medium', 'high'],
                    _sensitivity, (v) => _sensitivity = v),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
