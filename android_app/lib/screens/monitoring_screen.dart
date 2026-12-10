// monitoring_screen.dart — Real-time monitoring radar, HCI status visibility, & live feed.
//
// HCI Design Principles Applied:
//   - Nielsen Heuristic #1 (Visibility of System Status): Dedicated color-coded Live Status Bar
//     [CAPTURING (Cyan), AI EVALUATION (Purple), AUTHENTIC (Emerald), NO FACE (Amber), THREAT (Crimson)]
//   - Visual & Tactile Heartbeat: Radar pulse + Shutter flash ring animation + Haptic feedback
//   - Live Session Metrics: Real-time counters for Frames, Faces, Threats, and Session Time (MM:SS)
//   - Real-Time Activity Feed / Ticker: Live timestamped event stream of all capture & inference events
//   - Error Prevention & Friendly Recovery: Clear guidance when backend/permissions are missing

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../theme/app_theme.dart';
import '../services/app_state.dart';
import '../services/screen_capture_service.dart';
import '../models/detection_result.dart';
import '../widgets/detection_card.dart';
import '../widgets/confidence_gauge.dart';
import '../widgets/detection_detail_sheet.dart';

class MonitoringScreen extends StatefulWidget {
  const MonitoringScreen({super.key});

  @override
  State<MonitoringScreen> createState() => _MonitoringScreenState();
}

class _MonitoringScreenState extends State<MonitoringScreen>
    with TickerProviderStateMixin {
  final _captureService = ScreenCaptureService();
  StreamSubscription? _resultSub;
  StreamSubscription? _activitySub;

  late AnimationController _pulseController;
  late Animation<double> _pulseAnim;

  late AnimationController _shutterController;
  late Animation<double> _shutterAnim;

  // Live HCI System Status
  MonitoringStatus _currentStatus = MonitoringStatus.idle;
  String _threatTitle = 'Possible deepfake';
  String _statusMessage = 'Ready · Tap radar to start background guard';

  // Detection Target Preferences (Both / Deepfakes / AI Video)
  bool _faceEnabled = true;
  bool _aiEnabled = true;

  // Live Session Metrics
  int _sessionFrames = 0;
  int _sessionFaces = 0;
  int _sessionThreats = 0;
  int _sessionSeconds = 0;
  Timer? _sessionTimer;
  Timer? _simCycleTimer;

  // Real-Time Activity Feed
  final List<ActivityEvent> _activityLog = [];
  final ScrollController _tickerScrollController = ScrollController();

  @override
  void initState() {
    super.initState();

    // Radar pulse animation
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1400),
    )..repeat(reverse: true);
    _pulseAnim = Tween<double>(begin: 0.94, end: 1.06).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );

    // Shutter flash animation (optical feedback during frame grab)
    _shutterController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 350),
    );
    _shutterAnim = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(parent: _shutterController, curve: Curves.easeOutQuad),
    );

    _listenToStreams();
    _loadDetectionPrefs();
  }

  Future<void> _loadDetectionPrefs() async {
    final p = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _faceEnabled = p.getBool('faceEnabled') ?? true;
      _aiEnabled = p.getBool('aiEnabled') ?? true;
    });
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

  void _listenToStreams() {
    // Listen to detection results
    _resultSub = _captureService.detectionStream.listen((data) {
      if (data == null || !mounted) return;
      final result = DetectionResult.fromJson(data);
      _handleNewDetection(result);
    });

    // Listen to real-time activity events
    _activitySub = _captureService.activityStream.listen((event) {
      if (!mounted) return;
      setState(() {
        _currentStatus = event.status;
        _statusMessage = event.message;
        _addActivityLog(event);
      });

      if (event.status == MonitoringStatus.capturing) {
        _triggerShutterFlash();
      }
    });
  }

  void _handleNewDetection(DetectionResult result) {
    setState(() {
      _sessionFrames++;
      _sessionFaces += result.facesDetected;
      if (result.isDeepfake) _sessionThreats++;

      if (result.isDeepfake) {
        _currentStatus = MonitoringStatus.threatFlagged;
        _threatTitle = result.possibleTitle;
        _statusMessage =
            '${result.possibleTitle} · ${result.confidencePercent}% confidence';
        HapticFeedback.heavyImpact();
      } else if (result.noFace) {
        _currentStatus = MonitoringStatus.noFace;
        _statusMessage = 'Standby · No face in view on current screen';
      } else {
        _currentStatus = MonitoringStatus.authentic;
        _statusMessage =
            'Verified authentic (${100 - result.confidencePercent}% human)';
      }
    });

    context.read<AppState>().addDetectionResult(result);
  }

  void _addActivityLog(ActivityEvent event) {
    _activityLog.insert(0, event);
    if (_activityLog.length > 40) {
      _activityLog.removeLast();
    }
  }

  void _triggerShutterFlash() {
    _shutterController.forward(from: 0.0);
    HapticFeedback.lightImpact();
  }

  Future<void> _toggleMonitoring() async {
    final state = context.read<AppState>();

    if (state.isMonitoring) {
      // ── Stop Monitoring ────────────────────────────────────────────────
      _stopSessionTimer();
      _simCycleTimer?.cancel();
      await _captureService.stopMonitoring();
      state.setMonitoring(false);

      setState(() {
        _currentStatus = MonitoringStatus.idle;
        _statusMessage = 'Guard paused · Tap radar to resume';
      });

      _addActivityLog(ActivityEvent(
        timestamp: DateTime.now(),
        message: 'Active Guard stopped. Total frames: $_sessionFrames',
        status: MonitoringStatus.idle,
      ));
    } else {
      // ── Start Monitoring ───────────────────────────────────────────────
      // Reset session metrics
      setState(() {
        _sessionFrames = 0;
        _sessionFaces = 0;
        _sessionThreats = 0;
        _sessionSeconds = 0;
      });
      _startSessionTimer();

      // If Demo Mode is enabled, run high-fidelity simulated forensics
      if (state.settings.demoMode) {
        state.setMonitoring(true);
        _startSimulationCycle(state);

        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Protection is running in demo mode'),
            duration: Duration(seconds: 2),
          ),
        );
        return;
      }

      // Check backend health for real mode
      if (!state.backendOnline) {
        _stopSessionTimer();
        _showBackendOfflineDialog();
        return;
      }

      // Launch native MediaProjection and background service
      final started = await _captureService.startMonitoring();
      if (started) {
        state.setMonitoring(true);
        setState(() {
          _currentStatus = MonitoringStatus.capturing;
          _statusMessage = 'Acquiring screen frames via MediaProjection...';
        });
      } else {
        _stopSessionTimer();
        _showPermissionDialog();
      }
    }
  }

  void _startSessionTimer() {
    _sessionTimer?.cancel();
    _sessionTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() => _sessionSeconds++);
    });
  }

  void _stopSessionTimer() {
    _sessionTimer?.cancel();
    _sessionTimer = null;
  }

  void _startSimulationCycle(AppState state) {
    _simCycleTimer?.cancel();
    final interval = state.settings.captureIntervalSeconds;

    _simCycleTimer = Timer.periodic(Duration(seconds: interval), (_) async {
      if (!state.isMonitoring || !mounted) return;

      // 1. Capturing stage
      setState(() {
        _currentStatus = MonitoringStatus.capturing;
        _statusMessage = 'Acquiring screen frame (proportional 1080p)...';
      });
      _triggerShutterFlash();

      _addActivityLog(ActivityEvent(
        timestamp: DateTime.now(),
        message: 'Frame #${_sessionFrames + 1} captured from screen stream',
        status: MonitoringStatus.capturing,
      ));

      await Future.delayed(const Duration(milliseconds: 350));
      if (!mounted) return;

      // 2. AI Evaluation stage
      setState(() {
        _currentStatus = MonitoringStatus.evaluating;
        _statusMessage =
            'Frame #${_sessionFrames + 1} · MTCNN crop & EfficientNet-B4 inference...';
      });

      _addActivityLog(ActivityEvent(
        timestamp: DateTime.now(),
        message: 'Running dual-branch spatial & 2D FFT classification',
        status: MonitoringStatus.evaluating,
      ));

      await Future.delayed(const Duration(milliseconds: 400));
      if (!mounted) return;

      // 3. Verdict stage
      final simResult = state.generateSimulatedDetection();
      _handleNewDetection(simResult);

      _addActivityLog(ActivityEvent(
        timestamp: DateTime.now(),
        message: simResult.isDeepfake
            ? '⚠️ Flagged synthetic media: ${simResult.confidencePercent}% certainty'
            : 'Verified authentic: ${simResult.displayLabel}',
        status: simResult.isDeepfake
            ? MonitoringStatus.threatFlagged
            : MonitoringStatus.authentic,
      ));

      // Trigger overlay if deepfake in demo mode
      if (simResult.isDeepfake && state.settings.overlayEnabled) {
        _captureService.triggerFloatingOverlay(
          confidence: simResult.confidence,
          sourceApp: simResult.sourceApp,
          faces: simResult.facesDetected,
          fakeType: simResult.fakeType,
        );
      }
    });
  }

  String _formatSessionTime(int totalSeconds) {
    final minutes = (totalSeconds ~/ 60).toString().padLeft(2, '0');
    final seconds = (totalSeconds % 60).toString().padLeft(2, '0');
    return '$minutes:$seconds';
  }

  void _showBackendOfflineDialog() {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        backgroundColor: context.ac.card,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
        title: Text('Server offline',
            style: GoogleFonts.inter(
                color: context.ac.text, fontWeight: FontWeight.w700)),
        content: Text(
          'TrueFrame-X cannot reach the Python inference server.\n\n'
          'Would you like to enable Demo / Simulation Mode to test all live detection UI, overlays, and HCI features immediately?',
          style: GoogleFonts.inter(color: context.ac.textMuted, fontSize: 14),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text('Cancel', style: TextStyle(color: context.ac.textMuted)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: context.ac.primary,
            ),
            onPressed: () {
              Navigator.pop(context);
              context.read<AppState>().updateSettings(
                    context.read<AppState>().settings.copyWith(demoMode: true),
                  );
              _toggleMonitoring();
            },
            child: const Text('Enable Demo Mode'),
          ),
        ],
      ),
    );
  }

  void _showPermissionDialog() {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        backgroundColor: context.ac.card,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
        title: Text('Permission needed',
            style: GoogleFonts.inter(
                color: context.ac.text, fontWeight: FontWeight.w700)),
        content: Text(
          'TrueFrame-X requires MediaProjection screen capture and notification permissions to analyze active video feeds.\n\n'
          'Please ensure screen recording is authorized when prompted by Android.',
          style: GoogleFonts.inter(color: context.ac.textMuted, fontSize: 14),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text('Cancel', style: TextStyle(color: context.ac.textMuted)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: context.ac.primary,
            ),
            onPressed: () {
              Navigator.pop(context);
              _toggleMonitoring();
            },
            child: const Text('Try Again'),
          ),
        ],
      ),
    );
  }

  @override
  void dispose() {
    _resultSub?.cancel();
    _activitySub?.cancel();
    _sessionTimer?.cancel();
    _simCycleTimer?.cancel();
    _pulseController.dispose();
    _shutterController.dispose();
    _tickerScrollController.dispose();
    super.dispose();
  }

  Widget _buildDetectionModeCard() {
    final c = context.ac;
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: c.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: c.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: c.primary.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(Icons.tune_rounded, color: c.primary, size: 20),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Detection target',
                      style: GoogleFonts.inter(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                        color: c.text,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      'Choose what TrueFrame-X checks on screen',
                      style: TextStyle(fontSize: 12.5, color: c.textMuted),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          SizedBox(
            width: double.infinity,
            child: SegmentedButton<String>(
              showSelectedIcon: false,
              style: SegmentedButton.styleFrom(
                side: BorderSide(color: c.border),
                selectedBackgroundColor: c.primary.withValues(alpha: 0.14),
                selectedForegroundColor: c.primary,
                foregroundColor: c.textMuted,
                padding: const EdgeInsets.symmetric(vertical: 10),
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
                  label: Text('AI Video'),
                ),
              ],
              selected: {_currentDetectionMode},
              onSelectionChanged: (sel) => _onDetectionModeChanged(sel.first),
            ),
          ),
          const Divider(height: 24),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            dense: true,
            title: Text(
              'Face deepfakes',
              style: TextStyle(fontWeight: FontWeight.w600, color: c.text, fontSize: 14),
            ),
            subtitle: Text(
              'Swapped or manipulated human faces (CLIP ViT-L/14)',
              style: TextStyle(fontSize: 12, color: c.textMuted),
            ),
            value: _faceEnabled,
            onChanged: (v) {
              if (!v && !_aiEnabled) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Enable at least one detector.')),
                );
                return;
              }
              _saveDetectionPrefs(face: v);
            },
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            dense: true,
            title: Text(
              'AI-generated video',
              style: TextStyle(fontWeight: FontWeight.w600, color: c.text, fontSize: 14),
            ),
            subtitle: Text(
              'Full scenes created by Sora, Veo, Kling, AI-drama',
              style: TextStyle(fontSize: 12, color: c.textMuted),
            ),
            value: _aiEnabled,
            onChanged: (v) {
              if (!v && !_faceEnabled) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Enable at least one detector.')),
                );
                return;
              }
              _saveDetectionPrefs(ai: v);
            },
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final isMonitoring = state.isMonitoring;
    final liveResult = state.lastResult;

    return Scaffold(
      body: RefreshIndicator(
        onRefresh: () async {
          await state.checkBackendHealth();
        },
        color: context.ac.primary,
        backgroundColor: context.ac.card,
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(
            parent: BouncingScrollPhysics(),
          ),
          slivers: [
            SliverAppBar(
              title: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      color: isMonitoring
                          ? context.ac.danger.withValues(alpha: 0.2)
                          : context.ac.primary.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Icon(
                      Icons.radar_rounded,
                      color: isMonitoring
                          ? context.ac.danger
                          : context.ac.primary,
                      size: 18,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Text(
                    'Monitor',
                    style: GoogleFonts.inter(
                      fontSize: 19,
                      fontWeight: FontWeight.w700,
                      color: context.ac.text,
                    ),
                  ),
                ],
              ),
              floating: true,
              backgroundColor: Theme.of(context).scaffoldBackgroundColor,
              actions: [
                if (state.settings.demoMode)
                  Container(
                    margin: const EdgeInsets.only(right: 14),
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: context.ac.primary.withValues(alpha: 0.18),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                          color: context.ac.primary.withValues(alpha: 0.4)),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.science_outlined,
                            size: 13, color: context.ac.primary),
                        const SizedBox(width: 4),
                        Text(
                          'Demo Mode',
                          style: GoogleFonts.inter(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                            color: context.ac.primary,
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 100),
              sliver: SliverList(
                delegate: SliverChildListDelegate([
                  // ── HCI Principle 1: Color-Coded Live Status Bar ───────────
                  _LiveStatusBar(
                    status: _currentStatus,
                    message: _statusMessage,
                    isMonitoring: isMonitoring,
                    threatTitle: _threatTitle,
                  ),
                  const SizedBox(height: 16),

                  // ── Radar Control Widget with Shutter Flash Ring ───────────
                  _RadarWidget(
                    isMonitoring: isMonitoring,
                    pulseAnim: _pulseAnim,
                    shutterAnim: _shutterAnim,
                    currentStatus: _currentStatus,
                    onToggle: _toggleMonitoring,
                  ),
                  const SizedBox(height: 18),

                  // ── Detection Mode Selector (AI / Deepfake / Both) ─────────
                  _buildDetectionModeCard(),
                  const SizedBox(height: 18),

                  // ── Live Session Metrics Bar ──────────────────────────────
                  if (isMonitoring || _sessionFrames > 0) ...[
                    _SessionMetricsBar(
                      frames: _sessionFrames,
                      faces: _sessionFaces,
                      threats: _sessionThreats,
                      elapsed: _formatSessionTime(_sessionSeconds),
                    ),
                    const SizedBox(height: 18),
                  ],

                  // ── Real-Time Activity Feed / Ticker ───────────────────────
                  if (isMonitoring || _activityLog.isNotEmpty) ...[
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Activity',
                          style: GoogleFonts.inter(
                            fontSize: 17,
                            fontWeight: FontWeight.w700,
                            color: context.ac.text,
                          ),
                        ),
                        if (isMonitoring)
                          Row(
                            children: [
                              Container(
                                width: 7,
                                height: 7,
                                decoration: BoxDecoration(
                                  color: context.ac.success,
                                  shape: BoxShape.circle,
                                ),
                              ),
                              const SizedBox(width: 5),
                              Text(
                                'Live',
                                style: GoogleFonts.inter(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w700,
                                  color: context.ac.success,
                                ),
                              ),
                            ],
                          ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    _ActivityFeedWidget(logs: _activityLog),
                    const SizedBox(height: 20),
                  ],

                  // ── Latest Live Result Card ────────────────────────────────
                  if (liveResult != null) ...[
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Latest result',
                          style: GoogleFonts.inter(
                            fontSize: 17,
                            fontWeight: FontWeight.w700,
                            color: context.ac.text,
                          ),
                        ),
                        Text(
                          'Tap for details',
                          style: GoogleFonts.inter(
                            fontSize: 13,
                            color: context.ac.primary,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    _LiveResultCard(result: liveResult),
                    const SizedBox(height: 20),
                  ],

                  // ── Session Feed ──────────────────────────────────────────
                  if (state.history.isNotEmpty) ...[
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Recent detections (${state.history.length})',
                          style: GoogleFonts.inter(
                            fontSize: 17,
                            fontWeight: FontWeight.w700,
                            color: context.ac.text,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    ...state.history.take(6).map(
                          (r) => Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: DetectionCard(result: r, compact: true),
                          ),
                        ),
                  ],

                  // ── Instructions ──────────────────────────────────────────
                  if (!isMonitoring && state.history.isEmpty)
                    _MonitoringInstructions(),
                ]),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ── HCI Principle 1: Color-Coded Live Status Bar ──────────────────────────────

class _LiveStatusBar extends StatelessWidget {
  final MonitoringStatus status;
  final String message;
  final bool isMonitoring;
  final String threatTitle;

  const _LiveStatusBar({
    required this.status,
    required this.message,
    required this.isMonitoring,
    this.threatTitle = 'Possible deepfake',
  });

  @override
  Widget build(BuildContext context) {
    Color barColor;
    IconData barIcon;
    String statusTitle;

    switch (status) {
      case MonitoringStatus.capturing:
        barColor = context.ac.info; // Cyan
        barIcon = Icons.camera_enhance_rounded;
        statusTitle = 'Capturing screen';
        break;
      case MonitoringStatus.evaluating:
        barColor = context.ac.primary; // Purple
        barIcon = Icons.psychology_rounded;
        statusTitle = 'Analysing';
        break;
      case MonitoringStatus.authentic:
        barColor = context.ac.success; // Emerald Green
        barIcon = Icons.verified_user_rounded;
        statusTitle = 'Looks authentic';
        break;
      case MonitoringStatus.noFace:
        barColor = context.ac.warning; // Amber
        barIcon = Icons.face_retouching_off_rounded;
        statusTitle = 'No face in view';
        break;
      case MonitoringStatus.threatFlagged:
        barColor = context.ac.danger; // Crimson Red
        barIcon = Icons.warning_amber_rounded;
        statusTitle = threatTitle;
        break;
      case MonitoringStatus.idle:
        barColor = isMonitoring
            ? context.ac.primary
            : context.ac.textFaint; // Slate
        barIcon = isMonitoring ? Icons.radar_rounded : Icons.shield_outlined;
        statusTitle = isMonitoring ? 'Protection on' : 'Ready';
        break;
    }

    return AnimatedContainer(
      duration: const Duration(milliseconds: 300),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: barColor.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: barColor.withValues(alpha: 0.30)),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: barColor.withValues(alpha: 0.18),
              shape: BoxShape.circle,
            ),
            child: Icon(barIcon, color: barColor, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  statusTitle,
                  style: GoogleFonts.inter(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: barColor,
                  ),
                ),
                Text(
                  message,
                  style: GoogleFonts.inter(
                    fontSize: 13,
                    color: context.ac.textMuted,
                  ),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

// ── Live Session Metrics Bar ──────────────────────────────────────────────────

class _SessionMetricsBar extends StatelessWidget {
  final int frames;
  final int faces;
  final int threats;
  final String elapsed;

  const _SessionMetricsBar({
    required this.frames,
    required this.faces,
    required this.threats,
    required this.elapsed,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 16),
      decoration: BoxDecoration(
        color: context.ac.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: context.ac.border),
      ),
      child: Row(
        children: [
          _MetricItem(label: 'Frames', value: '$frames', color: context.ac.info),
          _divider(context),
          _MetricItem(label: 'Faces', value: '$faces', color: context.ac.primary),
          _divider(context),
          _MetricItem(label: 'Threats', value: '$threats', color: context.ac.danger),
          _divider(context),
          _MetricItem(label: 'Active', value: elapsed, color: context.ac.success),
        ],
      ),
    );
  }

  Widget _divider(BuildContext context) => Container(
        width: 1,
        height: 28,
        color: context.ac.border,
        margin: const EdgeInsets.symmetric(horizontal: 4),
      );
}

class _MetricItem extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _MetricItem({
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        children: [
          Text(
            value,
            style: GoogleFonts.inter(
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: color,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            label,
            style: GoogleFonts.inter(
              fontSize: 12,
              color: context.ac.textMuted,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }
}

// ── Radar Widget with Shutter Flash Ring Animation ────────────────────────────

class _RadarWidget extends StatelessWidget {
  final bool isMonitoring;
  final Animation<double> pulseAnim;
  final Animation<double> shutterAnim;
  final MonitoringStatus currentStatus;
  final VoidCallback onToggle;

  const _RadarWidget({
    required this.isMonitoring,
    required this.pulseAnim,
    required this.shutterAnim,
    required this.currentStatus,
    required this.onToggle,
  });

  @override
  Widget build(BuildContext context) {
    Color ringColor;
    if (!isMonitoring) {
      ringColor = context.ac.primary;
    } else {
      switch (currentStatus) {
        case MonitoringStatus.threatFlagged:
          ringColor = context.ac.danger;
          break;
        case MonitoringStatus.authentic:
          ringColor = context.ac.success;
          break;
        case MonitoringStatus.noFace:
          ringColor = context.ac.warning;
          break;
        case MonitoringStatus.capturing:
          ringColor = context.ac.info;
          break;
        default:
          ringColor = context.ac.primary;
      }
    }

    return Center(
      child: Column(
        children: [
          Stack(
            alignment: Alignment.center,
            children: [
              // Shutter Flash Ring Animation
              AnimatedBuilder(
                animation: shutterAnim,
                builder: (_, __) {
                  final scale = 1.0 + (shutterAnim.value * 0.45);
                  final opacity = (1.0 - shutterAnim.value).clamp(0.0, 1.0);
                  return Transform.scale(
                    scale: scale,
                    child: Container(
                      width: 170,
                      height: 170,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        border: Border.all(
                          color: context.ac.info.withValues(alpha: opacity * 0.8),
                          width: 3.0,
                        ),
                      ),
                    ),
                  );
                },
              ),

              // Main Pulsing Radar Button
              AnimatedBuilder(
                animation: pulseAnim,
                builder: (_, child) => Transform.scale(
                  scale: isMonitoring ? pulseAnim.value : 1.0,
                  child: child,
                ),
                child: GestureDetector(
                  onTap: onToggle,
                  child: Container(
                    width: 170,
                    height: 170,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      gradient: RadialGradient(
                        colors: isMonitoring
                            ? [
                                ringColor.withValues(alpha: 0.22),
                                context.ac.card,
                              ]
                            : [
                                context.ac.primary.withValues(alpha: 0.14),
                                context.ac.card,
                              ],
                      ),
                      border: Border.all(
                        color: ringColor.withValues(alpha: 0.7),
                        width: 2.5,
                      ),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(
                          isMonitoring ? Icons.radar : Icons.play_arrow_rounded,
                          size: 56,
                          color: ringColor,
                        ),
                        const SizedBox(height: 6),
                        Text(
                          isMonitoring ? 'Protection on' : 'Tap to start',
                          style: GoogleFonts.inter(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                            color: ringColor,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            isMonitoring
                ? 'TrueFrame-X is checking media on your screen'
                : 'Start protection to check videos while you scroll',
            style: GoogleFonts.inter(
              fontSize: 14,
              color: context.ac.textMuted,
            ),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}

// ── Real-Time Activity Feed / Ticker ───────────────────────────────────────────

class _ActivityFeedWidget extends StatelessWidget {
  final List<ActivityEvent> logs;
  const _ActivityFeedWidget({required this.logs});

  @override
  Widget build(BuildContext context) {
    if (logs.isEmpty) {
      return Container(
        height: 64,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: context.ac.card,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: context.ac.border),
        ),
        child: Text(
          'Waiting for live events...',
          style: GoogleFonts.inter(color: context.ac.textFaint, fontSize: 13),
        ),
      );
    }

    return Container(
      constraints: const BoxConstraints(maxHeight: 200),
      decoration: BoxDecoration(
        color: context.ac.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: context.ac.border),
      ),
      child: ListView.separated(
        shrinkWrap: true,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        itemCount: logs.length,
        separatorBuilder: (_, __) => Divider(
          color: context.ac.border,
          height: 1,
        ),
        itemBuilder: (context, index) {
          final event = logs[index];
          final timeStr =
              '${event.timestamp.hour.toString().padLeft(2, '0')}:${event.timestamp.minute.toString().padLeft(2, '0')}:${event.timestamp.second.toString().padLeft(2, '0')}';

          Color dotColor;
          switch (event.status) {
            case MonitoringStatus.threatFlagged:
              dotColor = context.ac.danger;
              break;
            case MonitoringStatus.authentic:
              dotColor = context.ac.success;
              break;
            case MonitoringStatus.capturing:
              dotColor = context.ac.info;
              break;
            case MonitoringStatus.evaluating:
              dotColor = context.ac.primary;
              break;
            case MonitoringStatus.noFace:
              dotColor = context.ac.warning;
              break;
            default:
              dotColor = context.ac.textFaint;
          }

          return Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: Row(
              children: [
                Text(
                  timeStr,
                  style: GoogleFonts.robotoMono(
                    fontSize: 11,
                    color: context.ac.textFaint,
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  width: 6,
                  height: 6,
                  decoration: BoxDecoration(
                    color: dotColor,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    event.message,
                    style: GoogleFonts.inter(
                      fontSize: 13,
                      color: context.ac.textMuted,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}

// ── Live Result Card ───────────────────────────────────────────────────────────

class _LiveResultCard extends StatelessWidget {
  final DetectionResult result;
  const _LiveResultCard({required this.result});

  @override
  Widget build(BuildContext context) {
    final isDeepfake = result.isDeepfake;
    final color =
        isDeepfake ? context.ac.danger : context.ac.success;

    return InkWell(
      onTap: () => DetectionDetailSheet.show(context, result),
      borderRadius: BorderRadius.circular(20),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 400),
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: context.ac.card,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: color.withValues(alpha: 0.35)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  isDeepfake
                      ? Icons.warning_amber_rounded
                      : Icons.verified_rounded,
                  color: color,
                  size: 26,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    result.displayLabel,
                    style: GoogleFonts.inter(
                      fontSize: 17,
                      fontWeight: FontWeight.w700,
                      color: context.ac.text,
                    ),
                  ),
                ),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    '${result.confidencePercent}%',
                    style: GoogleFonts.inter(
                      fontSize: 14,
                      fontWeight: FontWeight.w800,
                      color: color,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            ConfidenceGauge(
              confidence: result.confidence,
              isDeepfake: result.isDeepfake,
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                _InfoChip(
                    icon: Icons.face_outlined,
                    label: '${result.facesDetected} face'),
                _InfoChip(
                    icon: Icons.timer_outlined,
                    label: '${result.inferenceTimeMs.toStringAsFixed(0)} ms'),
                _InfoChip(
                    icon: Icons.apps_rounded,
                    label: result.sourceApp ?? 'On screen'),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _InfoChip extends StatelessWidget {
  final IconData icon;
  final String label;

  const _InfoChip({required this.icon, required this.label});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: context.ac.cardAlt,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: context.ac.textMuted),
          const SizedBox(width: 4),
          Text(
            label,
            style: GoogleFonts.inter(fontSize: 12, color: context.ac.textMuted),
          ),
        ],
      ),
    );
  }
}

class _MonitoringInstructions extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(top: 14),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: context.ac.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: context.ac.border),
      ),
      child: Column(
        children: [
          Icon(Icons.security_rounded,
              color: context.ac.primary, size: 32),
          const SizedBox(height: 10),
          Text(
            'How protection works',
            style: GoogleFonts.inter(
              color: context.ac.text,
              fontWeight: FontWeight.w700,
              fontSize: 17,
            ),
          ),
          const SizedBox(height: 12),
          ...[
            '1. Tap the big button to turn protection on',
            '2. Open Instagram Reels, TikTok, YouTube Shorts or a video call',
            '3. TrueFrame-X checks frames on your screen in the background',
            '4. A warning pops up if a video looks like a deepfake',
          ].map(
            (s) => Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(
                s,
                style: GoogleFonts.inter(
                  color: context.ac.textMuted,
                  fontSize: 14,
                  height: 1.4,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
