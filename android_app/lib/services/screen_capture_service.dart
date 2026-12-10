// screen_capture_service.dart — High-Fidelity Screen Capture & AI Monitoring Service.
//
// Architecture (Android 14+ Compliant):
//   - Delegates projection to native ScreenCaptureService foreground service
//   - Dispatches live color-coded HCI status events (CAPTURING, EVALUATING, AUTHENTIC, NO_FACE, THREAT_FLAGGED)
//   - Emits timestamped activity feed ticker events for real-time visibility
//   - Displays persistent floating status pill over external apps (Instagram, YouTube, Reels, TikTok)
//   - Expands to Crimson Alert Card upon deepfake detection
//   - Dynamically updates native foreground notification in notification shade
//   - Synchronizes forensic logs to SQLite database

import 'dart:async';
import 'package:flutter/services.dart';
import 'package:flutter_background_service/flutter_background_service.dart';
import 'package:flutter_overlay_window/flutter_overlay_window.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:logger/logger.dart';

import '../models/detection_result.dart';
import 'detection_api_service.dart';
import 'local_db_service.dart';

final _log = Logger();
const MethodChannel _nativeChannel =
    MethodChannel('com.trueframe/screen_capture');

// ── Live HCI Status States ───────────────────────────────────────────────────

enum MonitoringStatus {
  idle,
  capturing,
  evaluating,
  authentic,
  noFace,
  threatFlagged,
}

class ActivityEvent {
  final DateTime timestamp;
  final String message;
  final MonitoringStatus status;

  ActivityEvent({
    required this.timestamp,
    required this.message,
    required this.status,
  });

  Map<String, dynamic> toJson() => {
        'timestamp': timestamp.toIso8601String(),
        'message': message,
        'status': status.name,
      };

  factory ActivityEvent.fromJson(Map<String, dynamic> json) => ActivityEvent(
        timestamp: DateTime.tryParse(json['timestamp'] as String? ?? '') ??
            DateTime.now(),
        message: json['message'] as String? ?? '',
        status: MonitoringStatus.values.firstWhere(
          (e) => e.name == json['status'],
          orElse: () => MonitoringStatus.idle,
        ),
      );
}

// ── Native Capture Helper ─────────────────────────────────────────────────────

Future<Uint8List?> _captureFrameNative() async {
  try {
    final bytes = await _nativeChannel.invokeMethod<Uint8List>('captureFrame');
    return bytes;
  } catch (e) {
    _log.e('Native captureFrame error: $e');
    return null;
  }
}

// ── Legacy Background Service Hook (if invoked by boot/service) ──────────────

@pragma('vm:entry-point')
void onStart(ServiceInstance service) async {
  // Provided for flutter_background_service registration
}

// ── Main ScreenCaptureService Manager ─────────────────────────────────────────

class ScreenCaptureService {
  static final ScreenCaptureService _instance =
      ScreenCaptureService._internal();
  factory ScreenCaptureService() => _instance;
  ScreenCaptureService._internal();

  final _service = FlutterBackgroundService();
  bool _isRunning = false;
  Timer? _captureTimer;
  int _frameCount = 0;
  int _threatCount = 0;
  int _consecutiveFailures = 0;
  bool _inFlight = false;

  final _statusStreamController = StreamController<ActivityEvent>.broadcast();
  Stream<ActivityEvent> get activityStream => _statusStreamController.stream;

  final _detectionStreamController =
      StreamController<Map<String, dynamic>?>.broadcast();
  Stream<Map<String, dynamic>?> get detectionStream =>
      _detectionStreamController.stream;

  bool get isRunning => _isRunning;
  int get frameCount => _frameCount;
  int get threatCount => _threatCount;

  /// Initialize service configuration.
  Future<void> initialize() async {
    try {
      await _service.configure(
        androidConfiguration: AndroidConfiguration(
          onStart: onStart,
          autoStart: false,
          isForegroundMode: true,
          notificationChannelId: 'trueframe_capture_channel',
          initialNotificationTitle: 'TrueFrame-X Active Guard',
          initialNotificationContent: 'System ready for screen protection...',
          foregroundServiceNotificationId: 9001,
        ),
        iosConfiguration: IosConfiguration(autoStart: false),
      );
    } catch (_) {}
  }

  /// Request native MediaProjection permission and start capture & floating notifier.
  Future<bool> startMonitoring() async {
    try {
      // 1. Request MediaProjection permission from MainActivity & ScreenCaptureService
      final bool granted =
          await _nativeChannel.invokeMethod<bool>('startCapture') ?? false;
      if (!granted) {
        _log.w('MediaProjection permission was not granted by user.');
        return false;
      }

      // 2. Request System Alert Window overlay permission if not yet granted
      try {
        final overlayGranted = await FlutterOverlayWindow.isPermissionGranted();
        if (!overlayGranted) {
          await FlutterOverlayWindow.requestPermission();
        }
      } catch (e) {
        _log.w('Overlay permission check error: $e');
      }

      // 3. Immediately display the Floating Status Pill over other apps
      await _showFloatingStatusPill();

      // 4. Start active monitoring loop
      _isRunning = true;
      _frameCount = 0;
      _threatCount = 0;

      _statusStreamController.add(ActivityEvent(
        timestamp: DateTime.now(),
        message:
            'Active Guard initiated · MediaProjection & Floating Notifier online',
        status: MonitoringStatus.capturing,
      ));

      _startActiveLoop();
      return true;
    } catch (e) {
      _log.e('Failed to start monitoring: $e');
      return false;
    }
  }

  /// Active capture & analysis loop.
  void _startActiveLoop() async {
    final prefs = await SharedPreferences.getInstance();
    var backendUrl =
        prefs.getString('backendUrl') ?? 'https://customer-niece-catty.ngrok-free.dev';
    // The server-side scroll/reel state machine assumes frames only a moment apart;
    // 3 s gaps make consecutive frames different shots and miss most swipes.
    final intervalSec = prefs.getInt('captureIntervalSeconds') ?? 1;

    final apiService = DetectionApiService.getInstance(backendUrl);
    final dbService = LocalDbService.instance;
    await dbService.init();

    final sessionId = DateTime.now().millisecondsSinceEpoch.toString();

    _captureTimer?.cancel();
    _captureTimer = Timer.periodic(Duration(seconds: intervalSec), (_) async {
      // Timer.periodic does not wait for the previous async tick: a slow request (the
      // backend logged up to 7 s) would otherwise overlap the next one and reach the
      // per-session reel state out of order.
      if (!_isRunning || _inFlight) return;
      _inFlight = true;

      try {
        // 1. CAPTURING Status
        _statusStreamController.add(ActivityEvent(
          timestamp: DateTime.now(),
          message: 'Acquiring screen frame (proportional 1080p)...',
          status: MonitoringStatus.capturing,
        ));

        final frameBytes = await _captureFrameNative();
        if (frameBytes == null) {
          _statusStreamController.add(ActivityEvent(
            timestamp: DateTime.now(),
            message: 'Awaiting frame buffer from display...',
            status: MonitoringStatus.idle,
          ));
          return;
        }

        _frameCount++;

        // 2. AI EVALUATION Status
        _statusStreamController.add(ActivityEvent(
          timestamp: DateTime.now(),
          message:
              'Frame #$_frameCount · MTCNN face extraction & AI inference...',
          status: MonitoringStatus.evaluating,
        ));

        // Send to backend
        final DetectionResult? result = await apiService.analyzeFrame(
          imageBytes: frameBytes,
          sessionId: sessionId,
          faceEnabled: prefs.getBool('faceEnabled') ?? true,
          aiEnabled: prefs.getBool('aiEnabled') ?? true,
        );

        if (result == null) {
          _consecutiveFailures++;
          _statusStreamController.add(ActivityEvent(
            timestamp: DateTime.now(),
            message:
                'Frame #$_frameCount · Connection attempt failed (retry #$_consecutiveFailures)',
            status: MonitoringStatus.idle,
          ));

          if (_consecutiveFailures >= 2) {
            _updateNotification(
              '⚠️ TrueFrame-X Guard Warning',
              'Backend server not responding at $backendUrl',
            );
          }
          return;
        }

        _consecutiveFailures = 0;

        // Store locally & emit
        await dbService.insertDetection(result);
        _detectionStreamController.add(result.toJson());

        // 3. Reel-Level Analysis & Scroll-Triggered Evaluation
        final curPercent = (result.confidence * 100).round();

        // Check if user scrolled to a new reel (or transition occurred)
        if (result.isReelTransition && result.finalizedReelVerdict != null) {
          final isReelFake = result.finalizedReelVerdict == 'DEEPFAKE';
          final isReelReal = result.finalizedReelVerdict == 'REAL';
          final reelConf = result.finalizedReelConfidence ?? result.confidence;
          final reelPercent = (reelConf * 100).round();
          final prevReelIdx = result.reelIndex - 1;

          if (isReelFake) {
            _threatCount++;
            _statusStreamController.add(ActivityEvent(
              timestamp: DateTime.now(),
              message:
                  'Reel #$prevReelIdx: ${DetectionResult.fakeTypeTitle(result.finalizedReelFakeType)} ($reelPercent% confidence)',
              status: MonitoringStatus.threatFlagged,
            ));

            _updateNotification(
              result.notificationTitle ??
                  'Reel #$prevReelIdx: ${DetectionResult.fakeTypeTitle(result.finalizedReelFakeType)}',
              result.notificationBody ??
                  result.finalizedReelNotes ??
                  'Manipulated facial features detected across reel ($reelPercent%)',
            );

            // Trigger Pop-up Alert over active app on scroll
            await showThreatPopNotification(
              title: result.notificationTitle ??
                  'Reel #$prevReelIdx: ${DetectionResult.fakeTypeTitle(result.finalizedReelFakeType)} ($reelPercent%)',
              content: result.notificationBody ??
                  result.finalizedReelNotes ??
                  'Synthetic media identified across reel. Multi-frame consensus confirmed.',
              appName: result.sourceApp,
            );

            if (result.hapticVibration) {
              HapticFeedback.heavyImpact();
            }

            // Expand floating overlay
            await triggerFloatingOverlay(
              confidence: reelConf,
              sourceApp: result.sourceApp ?? 'Social Media',
              faces: result.facesDetected,
              fakeType: result.finalizedReelFakeType ?? result.fakeType,
            );
          } else if (isReelReal) {
            _statusStreamController.add(ActivityEvent(
              timestamp: DateTime.now(),
              message:
                  '✅ REEL #$prevReelIdx VERDICT: Authentic human media verified',
              status: MonitoringStatus.authentic,
            ));

            _updatePillStatus('✅ Reel #$prevReelIdx Authentic');
            _updateNotification(
              result.notificationTitle ?? '🟢 TrueFrame-X Active Guard',
              result.notificationBody ??
                  'Reel #$prevReelIdx verified authentic (100% human biometric signatures)',
            );
          } else {
            // UNCERTAIN or NO_FACE
            _statusStreamController.add(ActivityEvent(
              timestamp: DateTime.now(),
              message: 'ℹ️ REEL #$prevReelIdx: ${result.finalizedReelVerdict}',
              status: MonitoringStatus.noFace,
            ));
            _updatePillStatus(
                'Reel #$prevReelIdx · ${result.finalizedReelVerdict}');
          }
        } else {
          // While actively watching current reel (no scroll yet)
          // Maintain unobtrusive status pill WITHOUT loud false alarm pop-ups
          if (result.noFace) {
            _statusStreamController.add(ActivityEvent(
              timestamp: DateTime.now(),
              message:
                  'Reel #${result.reelIndex} · Standby (no face in frame #${result.reelFramesCount})',
              status: MonitoringStatus.noFace,
            ));
            _updatePillStatus('Reel #${result.reelIndex} · Standby');
          } else {
            _statusStreamController.add(ActivityEvent(
              timestamp: DateTime.now(),
              message:
                  'Reel #${result.reelIndex} · Frame #${result.reelFramesCount} analyzed ($curPercent%)',
              status: result.isDeepfake
                  ? MonitoringStatus.evaluating
                  : MonitoringStatus.authentic,
            ));

            final statusText =
                'Reel #${result.reelIndex} · Analyzing (${result.reelFramesCount} frames)';
            _updatePillStatus(statusText);
            _updateNotification(
              '🟢 TrueFrame-X Active Guard',
              'Reel #${result.reelIndex} · $statusText ($curPercent%)',
            );
          }
        }
      } catch (e) {
        _log.e('Active loop error: $e');
      } finally {
        _inFlight = false;
      }
    });
  }

  /// Theme chosen in Settings ('system' | 'light' | 'dark'); the overlay runs in its own
  /// engine and cannot read AppState, so it receives the choice with each message.
  Future<String> _overlayThemeMode() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.reload();
      return prefs.getString('themeMode') ?? 'system';
    } catch (_) {
      return 'system';
    }
  }

  /// Displays the initial compact Floating Status Pill over other apps.
  Future<void> _showFloatingStatusPill() async {
    try {
      final isGranted = await FlutterOverlayWindow.isPermissionGranted();
      if (!isGranted) return;

      final isActive = await FlutterOverlayWindow.isActive();
      if (!isActive) {
        await FlutterOverlayWindow.showOverlay(
          enableDrag: true,
          overlayTitle: "TrueFrame-X Active Guard",
          overlayContent: "Live screen forensics active",
          flag: OverlayFlag.defaultFlag,
          alignment: OverlayAlignment.topCenter,
          positionGravity: PositionGravity.auto,
          height: 75,
          width: WindowSize.matchParent,
        );
      }

      await FlutterOverlayWindow.shareData({
        'themeMode': await _overlayThemeMode(),
        'isThreat': false,
        'status': 'Guarding',
        'message': 'Screen guard active',
      });
    } catch (e) {
      _log.w('Error showing floating status pill: $e');
    }
  }

  /// Update pill status text in overlay.
  Future<void> _updatePillStatus(String status) async {
    try {
      if (await FlutterOverlayWindow.isActive()) {
        await FlutterOverlayWindow.shareData({
          'themeMode': await _overlayThemeMode(),
          'isThreat': false,
          'status': status,
        });
      }
    } catch (_) {}
  }

  /// Update native notification bar text.
  Future<void> _updateNotification(String title, String content) async {
    try {
      await _nativeChannel.invokeMethod('updateNotification', {
        'title': title,
        'content': content,
      });
    } catch (_) {}
  }

  /// Trigger the floating warning card overlay on top of active screen.
  Future<void> triggerFloatingOverlay({
    required double confidence,
    String? sourceApp,
    int faces = 1,
    String? fakeType,
  }) async {
    try {
      final isGranted = await FlutterOverlayWindow.isPermissionGranted();
      if (!isGranted) return;

      final isActive = await FlutterOverlayWindow.isActive();
      if (!isActive) {
        await FlutterOverlayWindow.showOverlay(
          enableDrag: true,
          overlayTitle: "TrueFrame-X Alert",
          overlayContent: "Deepfake manipulation detected on screen",
          flag: OverlayFlag.defaultFlag,
          alignment: OverlayAlignment.topCenter,
          positionGravity: PositionGravity.auto,
          height: 380,
          width: WindowSize.matchParent,
        );
      } else {
        // Resize overlay to fit the expanded warning card
        await FlutterOverlayWindow.resizeOverlay(
          WindowSize.matchParent,
          380,
          true,
        );
      }

      // Share detection data to overlay isolate
      await FlutterOverlayWindow.shareData({
        'themeMode': await _overlayThemeMode(),
        'isThreat': true,
        'confidence': confidence,
        'label': 'DEEPFAKE',
        'fakeType': fakeType,
        'app': sourceApp ?? 'Social Media',
        'faces': faces,
        'timestamp': DateTime.now().toIso8601String(),
      });

      HapticFeedback.heavyImpact();
    } catch (e) {
      _log.e('Error showing overlay: $e');
    }
  }

  /// Trigger immediate Heads-Up Pop-Up notification over whatever app is active.
  Future<void> showThreatPopNotification({
    required String title,
    required String content,
    String? appName,
  }) async {
    try {
      await _nativeChannel.invokeMethod('showThreatNotification', {
        'title': title,
        'content': content,
        if (appName != null) 'appName': appName,
      });
    } catch (e) {
      _log.w('showThreatNotification error: $e');
    }
  }

  /// Stop monitoring and release native resources.
  Future<void> stopMonitoring() async {
    try {
      _isRunning = false;
      _captureTimer?.cancel();
      _captureTimer = null;

      await closeFloatingOverlay();
      await _nativeChannel.invokeMethod('stopCapture');

      _statusStreamController.add(ActivityEvent(
        timestamp: DateTime.now(),
        message: 'Active Guard stopped · Resources released',
        status: MonitoringStatus.idle,
      ));
    } catch (e) {
      _log.e('Stop monitoring error: $e');
    }
  }

  /// Captures a single frame directly via MethodChannel.
  Future<Uint8List?> captureSingleFrame() async {
    return await _captureFrameNative();
  }

  /// Close floating overlay.
  Future<void> closeFloatingOverlay() async {
    try {
      if (await FlutterOverlayWindow.isActive()) {
        await FlutterOverlayWindow.closeOverlay();
      }
    } catch (_) {}
  }

  /// Stream of overlay requests.
  Stream<Map<String, dynamic>?> get overlayStream => _service.on('showOverlay');

  /// Send updated settings.
  Future<void> updateSettings(Map<String, dynamic> settings) async {
    _service.invoke('updateSettings', settings);
  }
}
