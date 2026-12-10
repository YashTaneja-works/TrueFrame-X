// scanner_screen.dart — Forensic Media Scanner & Deep Inspection Lab.
//
// Supports:
//   1. Real Media Input: Pick from Gallery, Take Photo with Camera, or Capture Screen Frame.
//   2. Real-time Backend AI Pipeline: MTCNN face detection + EfficientNet-B4 + XAI metrics.
//   3. Explainable AI (XAI) Breakdown: Spatial, Frequency (2D FFT), and Blending artifacts.
//   4. Preset Test Scenarios for rapid presentation demos.

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/detection_result.dart';
import '../services/app_state.dart';
import '../services/detection_api_service.dart';
import '../services/local_db_service.dart';
import '../services/screen_capture_service.dart';
import '../theme/app_theme.dart';
import '../widgets/confidence_gauge.dart';
import '../widgets/detection_detail_sheet.dart';
import '../widgets/estimate_note.dart';
import '../widgets/feedback_bar.dart';

enum ScanSourceMode { customMedia, demoPresets }

class ScannerScreen extends StatefulWidget {
  const ScannerScreen({super.key});

  @override
  State<ScannerScreen> createState() => _ScannerScreenState();
}

class _ScannerScreenState extends State<ScannerScreen>
    with SingleTickerProviderStateMixin {
  ScanSourceMode _sourceMode = ScanSourceMode.customMedia;

  // Custom Media State
  Uint8List? _selectedMediaBytes;
  bool _selectedIsPhoto =
      false; // gallery/camera still photo (not a screen frame)
  String? _selectedMediaName;

  // Scanning Execution State
  bool _isScanning = false;
  String _scanningStage = '';
  double _scanProgress = 0.0;
  DetectionResult? _scanResult;
  int _selectedPresetIndex = 0;

  // Detection Target Preferences (Both / Deepfakes / AI Image)
  bool _faceEnabled = true;
  bool _aiEnabled = true;

  @override
  void initState() {
    super.initState();
    _loadDetectionPrefs();
  }

  Future<void> _loadDetectionPrefs() async {
    final p = await SharedPreferences.getInstance();
    if (mounted) {
      setState(() {
        _faceEnabled = p.getBool('faceEnabled') ?? true;
        _aiEnabled = p.getBool('aiEnabled') ?? true;
      });
    }
  }

  Future<void> _saveDetectionPrefs({bool? face, bool? ai}) async {
    final p = await SharedPreferences.getInstance();
    setState(() {
      if (face != null) _faceEnabled = face;
      if (ai != null) _aiEnabled = ai;
    });
    await p.setBool('faceEnabled', _faceEnabled);
    await p.setBool('aiEnabled', _aiEnabled);
  }

  String get _currentDetectionMode {
    if (_faceEnabled && _aiEnabled) return 'both';
    if (_faceEnabled && !_aiEnabled) return 'deepfake';
    if (!_faceEnabled && _aiEnabled) return 'ai';
    return 'both';
  }

  void _onDetectionModeChanged(String mode) {
    if (mode == 'both') {
      _saveDetectionPrefs(face: true, ai: true);
    } else if (mode == 'deepfake') {
      _saveDetectionPrefs(face: true, ai: false);
    } else if (mode == 'ai') {
      _saveDetectionPrefs(face: false, ai: true);
    }
  }

  final ImagePicker _picker = ImagePicker();

  final List<Map<String, dynamic>> _presets = [
    {
      'title': 'Face-Swap Deepfake',
      'category': 'Synthetic Manipulation',
      'icon': Icons.face_retouching_natural_rounded,
      'isFake': true,
      'confidence': 0.948,
      'app': 'Instagram Reels',
      'color': const Color(0xFFF43F5E),
      'notes':
          'Significant frequency discrepancies in 2D FFT & jawline blending boundary seams.',
    },
    {
      'title': 'GAN / Diffusion Avatar',
      'category': 'Fully AI-Generated',
      'icon': Icons.smart_toy_outlined,
      'isFake': true,
      'confidence': 0.912,
      'app': 'TikTok',
      'color': const Color(0xFFFF6B4A),
      'notes':
          'Unnatural iris symmetry & missing organic biometric corneal light reflection.',
    },
    {
      'title': 'Authentic Camera Portrait',
      'category': 'Genuine Human Media',
      'icon': Icons.camera_alt_outlined,
      'isFake': false,
      'confidence': 0.082,
      'app': 'Camera / WhatsApp',
      'color': const Color(0xFF10B981),
      'notes':
          'Natural sensor noise pattern, realistic pore distribution and consistent lighting.',
    },
    {
      'title': 'Audio-Driven Lip Sync',
      'category': 'Wav2Lip / Audio Deepfake',
      'icon': Icons.record_voice_over_outlined,
      'isFake': true,
      'confidence': 0.884,
      'app': 'YouTube Shorts',
      'color': const Color(0xFFF59E0B),
      'notes':
          'Phoneme-to-viseme temporal lag detected along lower facial region.',
    },
  ];

  // ── Media Pickers ──────────────────────────────────────────────────────────

  Future<void> _pickFromGallery() async {
    try {
      final XFile? file = await _picker.pickImage(
        source: ImageSource.gallery,
      );
      if (file == null) return;

      final bytes = await file.readAsBytes();
      setState(() {
        _selectedMediaBytes = bytes;
        _selectedMediaName = file.name;
        _selectedIsPhoto = true;
        _scanResult = null;
      });
      HapticFeedback.lightImpact();
    } catch (e) {
      _showErrorSnackBar('Failed to pick image: $e');
    }
  }

  Future<void> _takeCameraPhoto() async {
    try {
      final XFile? file = await _picker.pickImage(
        source: ImageSource.camera,
      );
      if (file == null) return;

      final bytes = await file.readAsBytes();
      setState(() {
        _selectedMediaBytes = bytes;
        _selectedMediaName = 'Camera Photo';
        _selectedIsPhoto = true;
        _scanResult = null;
      });
      HapticFeedback.lightImpact();
    } catch (e) {
      _showErrorSnackBar('Camera error: $e');
    }
  }

  Future<void> _captureScreenFrame() async {
    try {
      final bytes = await ScreenCaptureService().captureSingleFrame();
      if (bytes == null || bytes.isEmpty) {
        _showErrorSnackBar(
            'Screen capture returned no frame. Ensure monitoring permission is granted.');
        return;
      }

      setState(() {
        _selectedMediaBytes = bytes;
        _selectedMediaName = 'Live Screen Frame';
        _selectedIsPhoto = false;
        _scanResult = null;
      });
      HapticFeedback.mediumImpact();
    } catch (e) {
      _showErrorSnackBar('Screen frame capture error: $e');
    }
  }

  void _showErrorSnackBar(String msg) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(msg, style: GoogleFonts.inter(color: Colors.white)),
        backgroundColor: context.ac.danger,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  // ── Run Forensic Scan ──────────────────────────────────────────────────────

  Future<void> _runForensicScan() async {
    final state = context.read<AppState>();

    // If Custom Media Mode
    if (_sourceMode == ScanSourceMode.customMedia) {
      if (_selectedMediaBytes == null) {
        _showErrorSnackBar('Choose a photo or capture your screen first.');
        return;
      }

      setState(() {
        _isScanning = true;
        _scanProgress = 0.15;
        _scanResult = null;
        _scanningStage = 'Finding faces…';
      });

      try {
        final apiService =
            DetectionApiService.getInstance(state.settings.backendUrl);

        // Progress stage simulation for smooth HCI feedback while network processes
        await Future.delayed(const Duration(milliseconds: 300));
        if (mounted) {
          setState(() {
            _scanProgress = 0.50;
            _scanningStage = 'Analyzing the image…';
          });
        }

        final result = await apiService.analyzeFrame(
          imageBytes: _selectedMediaBytes!,
          sourceApp: _selectedMediaName ?? 'Forensic Lab Upload',
          stillPhoto: _selectedIsPhoto,
          faceEnabled: _faceEnabled,
          aiEnabled: _aiEnabled,
        );

        if (mounted) {
          setState(() {
            _scanProgress = 0.85;
            _scanningStage = 'Almost done…';
          });
        }
        await Future.delayed(const Duration(milliseconds: 250));

        if (result != null) {
          await LocalDbService.instance.insertDetection(result);
          state.addDetectionResult(result);

          // Pop-up heads-up notification over screen if AI deepfake detected
          if (result.isDeepfake) {
            final pct = (result.confidence * 100).round();
            await ScreenCaptureService().showThreatPopNotification(
              title:
                  '${DetectionResult.fakeTypeTitle(result.fakeType)} detected ($pct%)',
              content:
                  '${result.fakeTypeExplanation} (${_selectedMediaName ?? "uploaded media"})',
              appName: _selectedMediaName ?? 'Forensic Lab Upload',
            );
          }

          setState(() {
            _isScanning = false;
            _scanProgress = 1.0;
            _scanResult = result;
            _scanningStage = 'Done';
          });
          HapticFeedback.mediumImpact();
        } else {
          setState(() {
            _isScanning = false;
            _scanningStage = 'Inspection failed. Check backend connection.';
          });
          _showErrorSnackBar(
              'Could not reach backend detection server at ${state.settings.backendUrl}');
        }
      } catch (e) {
        setState(() {
          _isScanning = false;
          _scanningStage = 'Error: $e';
        });
        _showErrorSnackBar('Detection error: $e');
      }
      return;
    }

    // Preset Demo Mode
    final preset = _presets[_selectedPresetIndex];
    setState(() {
      _isScanning = true;
      _scanProgress = 0.0;
      _scanResult = null;
      _scanningStage = 'Finding faces…';
    });

    await Future.delayed(const Duration(milliseconds: 350));
    if (!mounted) return;
    setState(() {
      _scanProgress = 0.40;
      _scanningStage = 'Analyzing the image…';
    });

    await Future.delayed(const Duration(milliseconds: 400));
    if (!mounted) return;
    setState(() {
      _scanProgress = 0.75;
      _scanningStage = 'Almost done…';
    });

    await Future.delayed(const Duration(milliseconds: 350));
    if (!mounted) return;

    final isFake = preset['isFake'] as bool;
    final conf = (preset['confidence'] as num).toDouble();

    final result = DetectionResult(
      isDeepfake: isFake,
      confidence: conf,
      label: isFake ? 'DEEPFAKE' : 'REAL',
      fakeType: !isFake
          ? null
          : (preset['category'] == 'Fully AI-Generated'
              ? 'AI_GENERATED'
              : 'FACE_DEEPFAKE'),
      facesDetected: 1,
      faceResults: [
        FaceResult(
          confidence: conf,
          box: const [0.15, 0.20, 0.80, 0.80],
          spatialScore: isFake ? 0.92 : 0.16,
          frequencyScore: isFake ? 0.89 : 0.22,
          landmarkScore: isFake ? 0.87 : 0.14,
        ),
      ],
      inferenceTimeMs: 24.5,
      modelVersion: 'EfficientNet-B4 + MTCNN Face Extraction',
      threshold: state.settings.sensitivityThreshold,
      sourceApp: preset['app'] as String,
      spatialArtifactScore: isFake ? 0.93 : 0.18,
      frequencyArtifactScore: isFake ? 0.90 : 0.21,
      blendingScore: isFake ? 0.88 : 0.15,
      notes: preset['notes'] as String,
      timestamp: DateTime.now(),
    );

    state.addDetectionResult(result);

    if (isFake) {
      final pct = (conf * 100).round();
      await ScreenCaptureService().showThreatPopNotification(
        title:
            '${DetectionResult.fakeTypeTitle(result.fakeType)} detected ($pct%)',
        content: '${result.fakeTypeExplanation} (${preset["app"]})',
        appName: preset['app'] as String?,
      );
    }

    setState(() {
      _isScanning = false;
      _scanProgress = 1.0;
      _scanResult = result;
      _scanningStage = 'Done';
    });
    HapticFeedback.mediumImpact();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: RefreshIndicator(
        onRefresh: () async {
          setState(() {
            _scanResult = null;
          });
        },
        color: context.ac.primary,
        backgroundColor: context.ac.card,
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(
            parent: BouncingScrollPhysics(),
          ),
          slivers: [
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 100),
              sliver: SliverList(
                delegate: SliverChildListDelegate([
                  // Mode Selector Tabs (Upload Real Media vs Demo Presets)
                  _buildModeSelector(),
                  const SizedBox(height: 16),

                  if (_sourceMode == ScanSourceMode.customMedia) ...[
                    // Custom Media Input Bar
                    _buildMediaInputSelector(),
                    const SizedBox(height: 16),

                    // Media Preview Box
                    if (_selectedMediaBytes != null) _buildMediaPreviewBox(),
                  ] else ...[
                    // Demo Presets Selection
                    _buildPresetSelector(),
                  ],

                  const SizedBox(height: 18),

                  // Detection Target Selector (Both / Deepfakes / AI Media)
                  _buildDetectionModeCard(),
                  const SizedBox(height: 18),

                  // Execution Button & Progress
                  _buildScanActionButton(),
                  const SizedBox(height: 20),

                  // Scan Result & Explainable AI (XAI) Report
                  if (_scanResult != null) _buildResultReportCard(),
                  if (_scanResult != null) ...[
                    const SizedBox(height: 10),
                    const EstimateNote(),
                  ],
                  // Feedback loop: real scans only (not the simulated presets)
                  if (_scanResult != null &&
                      _sourceMode == ScanSourceMode.customMedia &&
                      _selectedMediaBytes != null) ...[
                    const SizedBox(height: 16),
                    FeedbackBar(
                      key: ObjectKey(_scanResult),
                      predictedLabel: _scanResult!.label,
                      predictedFakeType: _scanResult!.fakeType,
                      mediaType: _selectedIsPhoto ? 'photo' : 'frame',
                      detectionId: _scanResult!.recordId,
                      scores: {
                        'face': _scanResult!.faceSwapRisk,
                        'ai': _scanResult!.aiGeneratedScore,
                      },
                      bytes: _selectedMediaBytes,
                      fileName: _selectedIsPhoto
                          ? (_selectedMediaName ?? 'photo.jpg')
                          : 'frame.jpg',
                    ),
                  ],
                ]),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDetectionModeCard() {
    final c = context.ac;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: c.card,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: c.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.tune_rounded, color: c.primary, size: 18),
              const SizedBox(width: 8),
              Text(
                'Detection target',
                style: GoogleFonts.inter(
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                  color: c.text,
                ),
              ),
              const Spacer(),
              Text(
                _faceEnabled && _aiEnabled
                    ? 'Both Active'
                    : (_faceEnabled ? 'Faces Only' : 'AI Media Only'),
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: c.primary,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: SegmentedButton<String>(
              showSelectedIcon: false,
              style: SegmentedButton.styleFrom(
                side: BorderSide(color: c.border),
                selectedBackgroundColor: c.primary.withValues(alpha: 0.14),
                selectedForegroundColor: c.primary,
                foregroundColor: c.textMuted,
                padding: const EdgeInsets.symmetric(vertical: 8),
              ),
              segments: const [
                ButtonSegment(
                  value: 'both',
                  icon: Icon(Icons.auto_awesome_rounded, size: 16),
                  label: Text('Both'),
                ),
                ButtonSegment(
                  value: 'deepfake',
                  icon: Icon(Icons.face_retouching_natural_rounded, size: 16),
                  label: Text('Deepfakes'),
                ),
                ButtonSegment(
                  value: 'ai',
                  icon: Icon(Icons.smart_toy_rounded, size: 16),
                  label: Text('AI Media'),
                ),
              ],
              selected: {_currentDetectionMode},
              onSelectionChanged: _isScanning
                  ? null
                  : (sel) => _onDetectionModeChanged(sel.first),
            ),
          ),
        ],
      ),
    );
  }

  // ── Mode Switcher ──────────────────────────────────────────────────────────

  Widget _buildModeSelector() {
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: context.ac.card,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: context.ac.border),
      ),
      child: Row(
        children: [
          Expanded(
            child: GestureDetector(
              onTap: () =>
                  setState(() => _sourceMode = ScanSourceMode.customMedia),
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 9),
                decoration: BoxDecoration(
                  color: _sourceMode == ScanSourceMode.customMedia
                      ? context.ac.primary
                      : Colors.transparent,
                  borderRadius: BorderRadius.circular(9),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      Icons.photo_library_rounded,
                      size: 16,
                      color: _sourceMode == ScanSourceMode.customMedia
                          ? Colors.white
                          : context.ac.textMuted,
                    ),
                    const SizedBox(width: 8),
                    Text(
                      'My media',
                      style: GoogleFonts.inter(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: _sourceMode == ScanSourceMode.customMedia
                            ? Colors.white
                            : context.ac.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          Expanded(
            child: GestureDetector(
              onTap: () =>
                  setState(() => _sourceMode = ScanSourceMode.demoPresets),
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 9),
                decoration: BoxDecoration(
                  color: _sourceMode == ScanSourceMode.demoPresets
                      ? context.ac.primary
                      : Colors.transparent,
                  borderRadius: BorderRadius.circular(9),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      Icons.science_outlined,
                      size: 16,
                      color: _sourceMode == ScanSourceMode.demoPresets
                          ? Colors.white
                          : context.ac.textMuted,
                    ),
                    const SizedBox(width: 8),
                    Text(
                      'Samples',
                      style: GoogleFonts.inter(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: _sourceMode == ScanSourceMode.demoPresets
                            ? Colors.white
                            : context.ac.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  // ── Custom Media Input Action Cards ────────────────────────────────────────

  Widget _buildMediaInputSelector() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Choose what to check',
          style: GoogleFonts.inter(
            fontSize: 14,
            fontWeight: FontWeight.w700,
            color: context.ac.text,
          ),
        ),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: _buildInputOptionTile(
                icon: Icons.photo_library_rounded,
                title: 'Gallery',
                subtitle: 'Choose a photo',
                color: context.ac.info,
                onTap: _isScanning ? null : _pickFromGallery,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _buildInputOptionTile(
                icon: Icons.camera_alt_rounded,
                title: 'Camera',
                subtitle: 'Take a photo',
                color: const Color(0xFF8B5CF6),
                onTap: _isScanning ? null : _takeCameraPhoto,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _buildInputOptionTile(
                icon: Icons.screenshot_monitor_rounded,
                title: 'Screen',
                subtitle: 'Capture screen',
                color: context.ac.success,
                onTap: _isScanning ? null : _captureScreenFrame,
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildInputOptionTile({
    required IconData icon,
    required String title,
    required String subtitle,
    required Color color,
    required VoidCallback? onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 8),
        decoration: BoxDecoration(
          color: context.ac.card,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: context.ac.border),
        ),
        child: Column(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.15),
                shape: BoxShape.circle,
              ),
              child: Icon(icon, color: color, size: 20),
            ),
            const SizedBox(height: 6),
            Text(
              title,
              style: GoogleFonts.inter(
                fontSize: 12.5,
                fontWeight: FontWeight.w700,
                color: context.ac.text,
              ),
            ),
            Text(
              subtitle,
              style: GoogleFonts.inter(
                fontSize: 11.5,
                color: context.ac.textFaint,
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ── Selected Media Preview Box ─────────────────────────────────────────────

  Widget _buildMediaPreviewBox() {
    return Container(
      decoration: BoxDecoration(
        color: context.ac.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: context.ac.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 12, 14, 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Icon(Icons.check_circle_rounded,
                        color: context.ac.success, size: 16),
                    const SizedBox(width: 6),
                    Text(
                      _selectedMediaName ?? 'Selected Frame',
                      style: GoogleFonts.inter(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: context.ac.text,
                      ),
                    ),
                  ],
                ),
                GestureDetector(
                  onTap: () => setState(() {
                    _selectedMediaBytes = null;
                    _selectedMediaName = null;
                    _scanResult = null;
                  }),
                  child: Text(
                    'Clear',
                    style: GoogleFonts.inter(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: context.ac.danger,
                    ),
                  ),
                ),
              ],
            ),
          ),
          ClipRRect(
            borderRadius:
                const BorderRadius.vertical(bottom: Radius.circular(20)),
            child: Image.memory(
              _selectedMediaBytes!,
              height: 220,
              width: double.infinity,
              fit: BoxFit.cover,
            ),
          ),
        ],
      ),
    );
  }

  // ── Preset Selector ────────────────────────────────────────────────────────

  Widget _buildPresetSelector() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Pick a sample',
          style: GoogleFonts.inter(
            fontSize: 15,
            fontWeight: FontWeight.w700,
            color: context.ac.text,
          ),
        ),
        const SizedBox(height: 10),
        ...List.generate(_presets.length, (index) {
          final p = _presets[index];
          final isSelected = _selectedPresetIndex == index;
          final pColor = p['color'] as Color;

          return GestureDetector(
            onTap: _isScanning
                ? null
                : () => setState(() => _selectedPresetIndex = index),
            child: Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: isSelected
                    ? pColor.withValues(alpha: 0.12)
                    : context.ac.card,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: isSelected
                      ? pColor.withValues(alpha: 0.6)
                      : context.ac.border,
                  width: isSelected ? 1.5 : 1.0,
                ),
              ),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: pColor.withValues(alpha: 0.18),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(p['icon'] as IconData, color: pColor, size: 20),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          p['title'] as String,
                          style: GoogleFonts.inter(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: context.ac.text,
                          ),
                        ),
                        Text(
                          p['category'] as String,
                          style: GoogleFonts.inter(
                            fontSize: 11.5,
                            color: context.ac.textFaint,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Icon(
                    isSelected
                        ? Icons.radio_button_checked_rounded
                        : Icons.radio_button_off_rounded,
                    color: isSelected ? pColor : context.ac.textFaint,
                    size: 20,
                  ),
                ],
              ),
            ),
          );
        }),
      ],
    );
  }

  // ── Action Button ──────────────────────────────────────────────────────────

  Widget _buildScanActionButton() {
    return Column(
      children: [
        SizedBox(
          width: double.infinity,
          height: 54,
          child: ElevatedButton.icon(
            onPressed: _isScanning ? null : _runForensicScan,
            icon: _isScanning
                ? const SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.5,
                      color: Colors.white,
                    ),
                  )
                : const Icon(Icons.search_rounded, size: 22),
            label: Text(
              _isScanning ? 'Checking…' : 'Check for deepfakes',
              style: GoogleFonts.inter(
                fontSize: 16,
                fontWeight: FontWeight.w700,
              ),
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: context.ac.primary,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
              ),
            ),
          ),
        ),
        if (_isScanning) ...[
          const SizedBox(height: 14),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              value: _scanProgress,
              backgroundColor: context.ac.cardAlt,
              valueColor: AlwaysStoppedAnimation<Color>(context.ac.primary),
              minHeight: 5,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _scanningStage,
            style: GoogleFonts.inter(
              fontSize: 12,
              color: context.ac.textMuted,
            ),
            textAlign: TextAlign.center,
          ),
        ],
      ],
    );
  }

  // ── Result & Explainable AI (XAI) Report Card ─────────────────────────────

  Widget _buildResultReportCard() {
    final res = _scanResult!;
    final isFake = res.isDeepfake;
    final themeColor = isFake ? context.ac.danger : context.ac.success;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: context.ac.card,
        borderRadius: BorderRadius.circular(20),
        border:
            Border.all(color: themeColor.withValues(alpha: 0.4), width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Verdict Header
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: themeColor.withValues(alpha: 0.15),
                  shape: BoxShape.circle,
                ),
                child: Icon(
                  isFake
                      ? Icons.warning_amber_rounded
                      : Icons.verified_user_rounded,
                  color: themeColor,
                  size: 26,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      isFake
                          ? 'Likely ${DetectionResult.fakeTypeTitle(res.fakeType).toLowerCase()}'
                          : 'Looks authentic',
                      style: GoogleFonts.inter(
                        fontSize: 14,
                        fontWeight: FontWeight.w800,
                        color: themeColor,
                      ),
                    ),
                    Text(
                      '${res.facesDetected} face(s) found · ${res.inferenceTimeMs.toStringAsFixed(0)} ms',
                      style: GoogleFonts.inter(
                        fontSize: 11.5,
                        color: context.ac.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),

          // Confidence Gauge
          ConfidenceGauge(
            confidence: res.confidence,
            isDeepfake: res.isDeepfake,
            height: 12,
          ),
          const SizedBox(height: 16),

          // Risk Decomposition Header
          Row(
            children: [
              Expanded(
                child: Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  decoration: BoxDecoration(
                    color: context.ac.cardAlt,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: (res.faceSwapRisk >= 0.50
                              ? context.ac.danger
                              : context.ac.success)
                          .withValues(alpha: 0.4),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Face-Swap Risk',
                        style: GoogleFonts.inter(
                            fontSize: 11,
                            color: context.ac.textMuted,
                            fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${(res.faceSwapRisk * 100).toStringAsFixed(1)}%',
                        style: GoogleFonts.inter(
                          fontSize: 16,
                          fontWeight: FontWeight.w800,
                          color: res.faceSwapRisk >= 0.50
                              ? context.ac.danger
                              : context.ac.success,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  decoration: BoxDecoration(
                    color: context.ac.cardAlt,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: (res.aiGeneratedRisk >= 0.50
                              ? context.ac.danger
                              : context.ac.success)
                          .withValues(alpha: 0.4),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'AI-Generated Risk',
                        style: GoogleFonts.inter(
                            fontSize: 11,
                            color: context.ac.textMuted,
                            fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${(res.aiGeneratedRisk * 100).toStringAsFixed(1)}%',
                        style: GoogleFonts.inter(
                          fontSize: 16,
                          fontWeight: FontWeight.w800,
                          color: res.aiGeneratedRisk >= 0.50
                              ? context.ac.danger
                              : context.ac.success,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Explainable AI (XAI) Breakdown Grid
          Text(
            'Why we think so',
            style: GoogleFonts.inter(
              fontSize: 13.5,
              fontWeight: FontWeight.w700,
              color: context.ac.text,
            ),
          ),
          const SizedBox(height: 10),

          _buildXaiMetricRow(
            label: 'AI-generated check',
            score: res.aiGeneratedScore,
            description: 'Signs the image was made by an AI generator',
          ),
          const SizedBox(height: 8),
          _buildXaiMetricRow(
            label: 'Face manipulation check',
            score: res.spatialArtifactScore,
            description: 'Signs a face was swapped or edited',
          ),
          const SizedBox(height: 8),
          _buildXaiMetricRow(
            label: 'Hidden pixel patterns',
            score: res.frequencyArtifactScore,
            description: 'Unnatural patterns left behind by generators',
          ),
          const SizedBox(height: 8),
          _buildXaiMetricRow(
            label: 'Edges and skin texture',
            score: res.blendingScore,
            description: 'Visible seams around the face, unnatural skin detail',
          ),
          const SizedBox(height: 14),

          // Diagnostic Notes
          if (res.notes != null && res.notes!.isNotEmpty) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: context.ac.cardAlt,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.psychology_outlined,
                      size: 18, color: context.ac.primary),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      res.notes!,
                      style: GoogleFonts.inter(
                        fontSize: 12,
                        color: context.ac.textMuted,
                        height: 1.35,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
          ],

          // View Full Forensic Report Button
          SizedBox(
            width: double.infinity,
            height: 48,
            child: OutlinedButton.icon(
              onPressed: () {
                DetectionDetailSheet.show(context, res);
              },
              icon: const Icon(Icons.analytics_outlined, size: 18),
              label: Text(
                'See full report',
                style: GoogleFonts.inter(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                ),
              ),
              style: OutlinedButton.styleFrom(
                foregroundColor: context.ac.text,
                side: BorderSide(
                  color: themeColor.withValues(alpha: 0.6),
                  width: 1.2,
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildXaiMetricRow({
    required String label,
    required double score,
    required String description,
  }) {
    final percent = (score * 100).round();
    final Color barColor = score > 0.65
        ? context.ac.danger
        : score > 0.40
            ? context.ac.warning
            : context.ac.success;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              label,
              style: GoogleFonts.inter(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: context.ac.text,
              ),
            ),
            Text(
              '$percent%',
              style: GoogleFonts.inter(
                fontSize: 12,
                fontWeight: FontWeight.w800,
                color: barColor,
              ),
            ),
          ],
        ),
        const SizedBox(height: 4),
        ClipRRect(
          borderRadius: BorderRadius.circular(4),
          child: LinearProgressIndicator(
            value: score,
            backgroundColor: context.ac.cardAlt,
            valueColor: AlwaysStoppedAnimation<Color>(barColor),
            minHeight: 5,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          description,
          style: GoogleFonts.inter(
            fontSize: 11.5,
            color: context.ac.textFaint,
          ),
        ),
      ],
    );
  }
}
