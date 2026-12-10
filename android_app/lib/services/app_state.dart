// app_state.dart — Central state management using Provider.
// Handles live detection stream, local SQLite sync, simulation mode, and settings.

import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/detection_result.dart';
import '../services/detection_api_service.dart';
import '../services/local_db_service.dart';

class AppState extends ChangeNotifier {
  // ── Settings ───────────────────────────────────────────────────────────────
  AppSettings _settings = const AppSettings();
  AppSettings get settings => _settings;

  // ── Navigation State ───────────────────────────────────────────────────────
  int _currentTabIndex = 0;
  int get currentTabIndex => _currentTabIndex;

  void setTabIndex(int index) {
    if (_currentTabIndex != index) {
      _currentTabIndex = index;
      notifyListeners();
    }
  }

  // ── Monitoring State ───────────────────────────────────────────────────────
  bool _isMonitoring = false;
  bool get isMonitoring => _isMonitoring;

  Timer? _simulationTimer;

  // ── Detection History ──────────────────────────────────────────────────────
  List<DetectionResult> _history = [];
  List<DetectionResult> get history => _history;

  // ── Last Detection ─────────────────────────────────────────────────────────
  DetectionResult? _lastResult;
  DetectionResult? get lastResult => _lastResult;

  // ── Stats ──────────────────────────────────────────────────────────────────
  DetectionStats? _stats;
  DetectionStats? get stats => _stats;

  // ── Backend Status ─────────────────────────────────────────────────────────
  bool _backendOnline = false;
  bool get backendOnline => _backendOnline;

  int _latencyMs = 0;
  int get latencyMs => _latencyMs;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  // ── Initialization ─────────────────────────────────────────────────────────

  Future<void> initialize() async {
    await _loadSettings();
    await _loadLocalHistory();
    await checkBackendHealth();
    // Pre-populate with sample realistic forensic data if empty for first run demo
    if (_history.isEmpty && _settings.demoMode) {
      _generateSampleInitialData();
    }
  }

  // ── Settings Management ────────────────────────────────────────────────────

  Future<void> _loadSettings() async {
    final prefs = await SharedPreferences.getInstance();
    final json = prefs.getString('app_settings');
    if (json != null) {
      try {
        _settings = AppSettings.fromJson(
          jsonDecode(json) as Map<String, dynamic>,
        );
      } catch (_) {
        _settings = const AppSettings();
      }
    }
    notifyListeners();
  }

  Future<void> updateSettings(AppSettings newSettings) async {
    _settings = newSettings;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('app_settings', jsonEncode(newSettings.toJson()));

    // Also save individual keys for background service access
    await prefs.setString('backendUrl', newSettings.backendUrl);
    await prefs.setInt(
        'captureIntervalSeconds', newSettings.captureIntervalSeconds);
    await prefs.setDouble(
        'sensitivityThreshold', newSettings.sensitivityThreshold);
    await prefs.setString('themeMode', newSettings.themeMode); // read by the overlay

    // Update API service base URL
    DetectionApiService.getInstance(newSettings.backendUrl)
        .updateBaseUrl(newSettings.backendUrl);

    notifyListeners();
  }

  // ── Monitoring & Simulation ────────────────────────────────────────────────

  void setMonitoring(bool value) {
    _isMonitoring = value;
    if (_isMonitoring && _settings.demoMode) {
      _startSimulationFeed();
    } else {
      _stopSimulationFeed();
    }
    notifyListeners();
  }

  void _startSimulationFeed() {
    _simulationTimer?.cancel();
    _simulationTimer = Timer.periodic(
      Duration(seconds: _settings.captureIntervalSeconds),
      (_) {
        if (!_isMonitoring) return;
        final sim = generateSimulatedDetection();
        addDetectionResult(sim);
      },
    );
  }

  void _stopSimulationFeed() {
    _simulationTimer?.cancel();
    _simulationTimer = null;
  }

  /// Generate a high-fidelity synthetic detection result for immediate interactive testing.
  DetectionResult generateSimulatedDetection({
    String? preferredApp,
    bool? forceDeepfake,
  }) {
    final rnd = Random();
    final apps = ['Instagram Reels', 'TikTok', 'YouTube Shorts', 'X (Twitter)', 'WhatsApp'];
    final sourceApp = preferredApp ?? apps[rnd.nextInt(apps.length)];

    final isDeepfake = forceDeepfake ?? (rnd.nextDouble() < 0.45);
    final confidence = isDeepfake
        ? 0.72 + (rnd.nextDouble() * 0.26) // 72% - 98%
        : 0.08 + (rnd.nextDouble() * 0.35); // 8% - 43%

    final latency = 28.0 + (rnd.nextDouble() * 32.0); // 28ms - 60ms

    final result = DetectionResult(
      isDeepfake: isDeepfake,
      confidence: confidence,
      label: isDeepfake ? 'DEEPFAKE' : 'REAL',
      facesDetected: 1,
      faceResults: [
        FaceResult(
          confidence: confidence,
          box: [0.18, 0.22, 0.75, 0.78],
          spatialScore: isDeepfake ? 0.85 + rnd.nextDouble() * 0.12 : 0.15 + rnd.nextDouble() * 0.15,
          frequencyScore: isDeepfake ? 0.78 + rnd.nextDouble() * 0.18 : 0.20 + rnd.nextDouble() * 0.12,
          landmarkScore: isDeepfake ? 0.82 + rnd.nextDouble() * 0.14 : 0.12 + rnd.nextDouble() * 0.18,
        ),
      ],
      inferenceTimeMs: latency,
      modelVersion: 'EfficientNet-B4 + FFT Dual-Branch',
      threshold: _settings.sensitivityThreshold,
      sourceApp: sourceApp,
      spatialArtifactScore: isDeepfake ? 0.84 + (rnd.nextDouble() * 0.14) : 0.18 + (rnd.nextDouble() * 0.15),
      frequencyArtifactScore: isDeepfake ? 0.81 + (rnd.nextDouble() * 0.16) : 0.22 + (rnd.nextDouble() * 0.14),
      blendingScore: isDeepfake ? 0.79 + (rnd.nextDouble() * 0.17) : 0.15 + (rnd.nextDouble() * 0.18),
      notes: isDeepfake
          ? 'Anomalies detected in frequency domain (FFT) & facial boundary blending.'
          : 'Natural biometric micro-textures & coherent frequency spectrum verified.',
      timestamp: DateTime.now(),
    );

    return result;
  }

  void _generateSampleInitialData() async {
    final samples = [
      DetectionResult(
        isDeepfake: true,
        confidence: 0.942,
        label: 'DEEPFAKE',
        facesDetected: 1,
        faceResults: const [],
        inferenceTimeMs: 36.4,
        modelVersion: 'EfficientNet-B4 Dual-Branch',
        threshold: 0.75,
        sourceApp: 'Instagram Reels',
        spatialArtifactScore: 0.93,
        frequencyArtifactScore: 0.91,
        blendingScore: 0.89,
        notes: 'Face-swap manipulation detected. Blending artifacts around jawline.',
        timestamp: DateTime.now().subtract(const Duration(minutes: 8)),
      ),
      DetectionResult(
        isDeepfake: false,
        confidence: 0.184,
        label: 'REAL',
        facesDetected: 1,
        faceResults: const [],
        inferenceTimeMs: 41.2,
        modelVersion: 'EfficientNet-B4 Dual-Branch',
        threshold: 0.75,
        sourceApp: 'YouTube Shorts',
        spatialArtifactScore: 0.15,
        frequencyArtifactScore: 0.22,
        blendingScore: 0.12,
        notes: 'Authentic camera sensor noise and natural lighting patterns.',
        timestamp: DateTime.now().subtract(const Duration(minutes: 24)),
      ),
      DetectionResult(
        isDeepfake: true,
        confidence: 0.876,
        label: 'DEEPFAKE',
        facesDetected: 1,
        faceResults: const [],
        inferenceTimeMs: 38.9,
        modelVersion: 'EfficientNet-B4 Dual-Branch',
        threshold: 0.75,
        sourceApp: 'TikTok',
        spatialArtifactScore: 0.88,
        frequencyArtifactScore: 0.84,
        blendingScore: 0.86,
        notes: 'High frequency spectral anomalies in 2D FFT transform.',
        timestamp: DateTime.now().subtract(const Duration(hours: 1, minutes: 15)),
      ),
    ];

    for (final s in samples) {
      await LocalDbService.instance.insertDetection(s);
    }
    await _loadLocalHistory();
  }

  // ── Detection Results Handling ─────────────────────────────────────────────

  Future<void> addDetectionResult(DetectionResult result) async {
    _lastResult = result;
    _history.insert(0, result);
    if (_history.length > 500) {
      _history = _history.sublist(0, 500);
    }

    try {
      await LocalDbService.instance.insertDetection(result);
    } catch (_) {}

    notifyListeners();
  }

  Future<void> deleteHistoryItem(int recordId) async {
    await LocalDbService.instance.deleteDetection(recordId);
    _history.removeWhere((r) => r.recordId == recordId);
    if (_lastResult?.recordId == recordId) {
      _lastResult = _history.isNotEmpty ? _history.first : null;
    }
    notifyListeners();
  }

  Future<void> _loadLocalHistory() async {
    final db = LocalDbService.instance;
    await db.init();
    _history = await db.getRecent(limit: 150);
    notifyListeners();
  }

  Future<void> refreshHistory() async {
    _isLoading = true;
    notifyListeners();
    await _loadLocalHistory();
    _isLoading = false;
    notifyListeners();
  }

  Future<void> refreshStats() async {
    final api = DetectionApiService.getInstance(_settings.backendUrl);
    _stats = await api.getStats(hours: 24);
    notifyListeners();
  }

  Future<void> clearHistory() async {
    await LocalDbService.instance.clearAll();
    _history = [];
    _lastResult = null;
    notifyListeners();
  }

  // ── Backend Health ─────────────────────────────────────────────────────────

  Future<void> checkBackendHealth() async {
    final sw = Stopwatch()..start();
    final api = DetectionApiService.getInstance(_settings.backendUrl);
    _backendOnline = await api.isBackendReachable();
    sw.stop();
    _latencyMs = _backendOnline ? sw.elapsedMilliseconds : 0;
    notifyListeners();
  }

  // ── Stats Helpers ──────────────────────────────────────────────────────────

  int get totalAnalyzed => _history.length;
  int get totalDeepfakes => _history.where((r) => r.isDeepfake).length;
  int get totalAuthentic => _history.where((r) => !r.isDeepfake && !r.noFace && !r.isError).length;
  double get deepfakeRate =>
      totalAnalyzed > 0 ? totalDeepfakes / totalAnalyzed : 0.0;
  double get avgLatencyMs {
    if (_history.isEmpty) return 38.5;
    final total = _history.fold<double>(0.0, (acc, r) => acc + r.inferenceTimeMs);
    return total / _history.length;
  }

  // ── Export Report ──────────────────────────────────────────────────────────

  String exportHistoryAsJson() {
    return const JsonEncoder.withIndent('  ')
        .convert(_history.map((e) => e.toJson()).toList());
  }

  String exportHistoryAsCsv() {
    final buffer = StringBuffer();
    buffer.writeln('ID,Timestamp,Label,Confidence,SourceApp,LatencyMs,ModelVersion,SpatialScore,FreqScore,BlendingScore');
    for (final r in _history) {
      buffer.writeln(
        '${r.recordId ?? 0},'
        '"${r.timestamp.toIso8601String()}",'
        '"${r.label}",'
        '${(r.confidence * 100).toStringAsFixed(1)}%,'
        '"${r.sourceApp ?? 'N/A'}",'
        '${r.inferenceTimeMs.toStringAsFixed(1)},'
        '"${r.modelVersion}",'
        '${(r.spatialArtifactScore * 100).toStringAsFixed(1)}%,'
        '${(r.frequencyArtifactScore * 100).toStringAsFixed(1)}%,'
        '${(r.blendingScore * 100).toStringAsFixed(1)}%',
      );
    }
    return buffer.toString();
  }

  @override
  void dispose() {
    _simulationTimer?.cancel();
    super.dispose();
  }
}
