// detection_api_service.dart — HTTP client for the DeepGuard backend API.
// Handles base64 encoding, retries, timeout, and error parsing.

import 'dart:convert';
import 'dart:typed_data';
import 'package:dio/dio.dart';
import 'package:logger/logger.dart';
import '../models/detection_result.dart';

class DetectionApiService {
  static DetectionApiService? _instance;
  late final Dio _dio;
  final Logger _log = Logger();

  DetectionApiService._internal(String baseUrl) {
    _dio = Dio(
      BaseOptions(
        baseUrl: baseUrl,
        connectTimeout: const Duration(seconds: 10),
        receiveTimeout: const Duration(seconds: 30),
        sendTimeout: const Duration(seconds: 15),
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
          'ngrok-skip-browser-warning': '1',
          // Injected at build time (build_apk.bat reads backend/.env) so the key never sits in source.
          'X-API-Key': const String.fromEnvironment('TFX_API_KEY'),
        },
      ),
    );

    // Request/response logging in debug mode
    _dio.interceptors.add(LogInterceptor(
      requestBody: false,
      responseBody: false,
      logPrint: (obj) => _log.d(obj),
    ));

    // Retry interceptor
    _dio.interceptors.add(
      InterceptorsWrapper(
        onError: (DioException e, handler) async {
          if (e.type == DioExceptionType.connectionTimeout ||
              e.type == DioExceptionType.receiveTimeout) {
            _log.w('Request timed out, retrying...');
          }
          handler.next(e);
        },
      ),
    );
  }

  static DetectionApiService getInstance(String baseUrl) {
    _instance ??= DetectionApiService._internal(baseUrl);
    return _instance!;
  }

  /// Update base URL if user changes backend address in settings.
  void updateBaseUrl(String baseUrl) {
    _dio.options.baseUrl = baseUrl;
    _log.i('API base URL updated to: $baseUrl');
  }

  // ── Core Detection ─────────────────────────────────────────────────────────

  /// Send a single frame (raw bytes) to the backend for deepfake detection.
  Future<DetectionResult?> analyzeFrame({
    required Uint8List imageBytes,
    String? sourceApp,
    String? deviceId,
    String? sessionId,
    bool scrollHint = false,
    bool faceEnabled = true,
    bool aiEnabled = true,
    bool stillPhoto = false,
  }) async {
    try {
      final base64Image = base64Encode(imageBytes);

      final response = await _dio.post(
        '/api/v1/detect',
        data: {
          'face_enabled': faceEnabled,
          'ai_enabled': aiEnabled,
          'image_base64': base64Image,
          if (sourceApp != null) 'source_app': sourceApp,
          if (deviceId != null) 'device_id': deviceId,
          if (sessionId != null) 'session_id': sessionId,
          'scroll_hint': scrollHint,
          'still_photo': stillPhoto,
        },
      );

      if (response.statusCode == 200) {
        return DetectionResult.fromJson(response.data as Map<String, dynamic>);
      }
    } on DioException catch (e) {
      _log.e('analyzeFrame failed: ${e.message}');
    } catch (e) {
      _log.e('Unexpected error in analyzeFrame: $e');
    }
    return null;
  }

  // ── Video analysis ─────────────────────────────────────────────────────────

  /// Upload a video file; the backend runs the face-deepfake and AI-generated
  /// detectors independently and returns one of four states.
  /// Throws a [String] message on failure so the UI can show it.
  // ── Feedback loop ──────────────────────────────────────────────────────────

  /// Tell the backend whether a verdict was right. [userLabel] is REAL | AI_GENERATED | FACE_DEEPFAKE.
  /// The photo ([bytes]) or video ([filePath]) is uploaded too; the backend keeps it only when the
  /// verdict was wrong, as training data for the next retrain. Returns the backend's reply, or null on failure.
  Future<Map<String, dynamic>?> submitFeedback({
    required String userLabel,
    required String predictedLabel,
    required String mediaType, // photo | video | frame
    String? predictedFakeType,
    int? detectionId,
    Map<String, double?>? scores,
    Uint8List? bytes,
    String? filePath,
    String? fileName,
  }) async {
    try {
      final form = FormData.fromMap({
        'user_label': userLabel,
        'predicted_label': predictedLabel,
        'media_type': mediaType,
        if (predictedFakeType != null) 'predicted_fake_type': predictedFakeType,
        if (detectionId != null) 'detection_id': detectionId.toString(),
        if (scores != null) 'scores': jsonEncode(scores),
        if (bytes != null)
          'file':
              MultipartFile.fromBytes(bytes, filename: fileName ?? 'photo.jpg')
        else if (filePath != null)
          'file': await MultipartFile.fromFile(filePath, filename: fileName),
      });
      final response = await _dio.post(
        '/api/v1/feedback',
        data: form,
        options: Options(sendTimeout: const Duration(minutes: 5)),
      );
      return response.data as Map<String, dynamic>;
    } catch (e) {
      _log.e('submitFeedback failed: $e');
      return null;
    }
  }

  Future<VideoAnalysisResult> analyzeVideo({
    required String filePath,
    required String fileName,
    bool faceEnabled = true,
    bool aiEnabled = true,
    String mode = 'balanced',
    String sensitivity = 'medium',
    void Function(double)? onUploadProgress,
  }) async {
    try {
      final form = FormData.fromMap({
        'file': await MultipartFile.fromFile(filePath, filename: fileName),
        'face_enabled': faceEnabled.toString(),
        'ai_enabled': aiEnabled.toString(),
        'mode': mode,
        'sensitivity': sensitivity,
      });
      final response = await _dio.post(
        '/api/v1/analyze/video',
        data: form,
        options: Options(
          sendTimeout: const Duration(minutes: 5),
          receiveTimeout: const Duration(minutes: 5),
        ),
        onSendProgress: (sent, total) {
          if (total > 0) onUploadProgress?.call(sent / total);
        },
      );
      return VideoAnalysisResult.fromJson(
          response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      final detail =
          e.response?.data is Map ? (e.response!.data as Map)['detail'] : null;
      throw detail?.toString() ?? e.message ?? 'Could not reach the backend';
    }
  }

  // ── History ────────────────────────────────────────────────────────────────

  /// Fetch paginated detection history.
  Future<List<DetectionResult>> getHistory({
    int skip = 0,
    int limit = 50,
    bool onlyDeepfakes = false,
    String? sourceApp,
  }) async {
    try {
      final response = await _dio.get(
        '/api/v1/history',
        queryParameters: {
          'skip': skip,
          'limit': limit,
          'only_deepfakes': onlyDeepfakes,
          if (sourceApp != null) 'source_app': sourceApp,
        },
      );

      if (response.statusCode == 200) {
        final data = response.data as Map<String, dynamic>;
        final records = data['records'] as List? ?? [];
        return records
            .map((r) => DetectionResult.fromJson(r as Map<String, dynamic>))
            .toList();
      }
    } on DioException catch (e) {
      _log.e('getHistory failed: ${e.message}');
    }
    return [];
  }

  /// Fetch aggregate detection statistics.
  Future<DetectionStats?> getStats({int hours = 24}) async {
    try {
      final response = await _dio.get(
        '/api/v1/history/stats',
        queryParameters: {'hours': hours},
      );
      if (response.statusCode == 200) {
        return DetectionStats.fromJson(response.data as Map<String, dynamic>);
      }
    } on DioException catch (e) {
      _log.e('getStats failed: ${e.message}');
    }
    return null;
  }

  // ── Health ──────────────────────────────────────────────────────────────────

  /// Ping the backend and check if it's reachable and model is loaded.
  Future<Map<String, dynamic>?> healthCheck() async {
    try {
      final response = await _dio.get(
        '/health',
        options: Options(receiveTimeout: const Duration(seconds: 5)),
      );
      if (response.statusCode == 200) {
        return response.data as Map<String, dynamic>;
      }
    } on DioException catch (e) {
      _log.w('Health check failed: ${e.message}');
    }
    return null;
  }

  /// Returns true if the backend is reachable.
  Future<bool> isBackendReachable() async {
    final health = await healthCheck();
    return health != null && health['status'] == 'healthy';
  }
}
