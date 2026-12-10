// local_db_service.dart — Local SQLite storage for detection history.
// Keeps detections available offline, synced from background service & media scanner.

import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';
import '../models/detection_result.dart';

class LocalDbService {
  static final LocalDbService instance = LocalDbService._internal();
  LocalDbService._internal();

  Database? _db;

  Future<void> init() async {
    if (_db != null) return;
    final dbPath = join(await getDatabasesPath(), 'deepguard_local_v2.db');
    _db = await openDatabase(
      dbPath,
      version: 2,
      onUpgrade: (db, oldVersion, newVersion) async {
        if (oldVersion < 2) {
          await db.execute('ALTER TABLE detections ADD COLUMN fake_type TEXT');
        }
      },
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_id INTEGER,
            is_deepfake INTEGER NOT NULL,
            confidence REAL NOT NULL,
            label TEXT NOT NULL,
            faces_detected INTEGER NOT NULL,
            inference_time_ms REAL,
            model_version TEXT,
            source_app TEXT,
            session_id TEXT,
            spatial_artifact_score REAL,
            frequency_artifact_score REAL,
            blending_score REAL,
            notes TEXT,
            fake_type TEXT,
            created_at TEXT NOT NULL
          )
        ''');
        await db.execute(
          'CREATE INDEX idx_created_at ON detections (created_at DESC)',
        );
      },
    );
  }

  Future<int> insertDetection(DetectionResult result) async {
    if (_db == null) await init();
    return await _db!.insert(
      'detections',
      {
        'record_id': result.recordId,
        'is_deepfake': result.isDeepfake ? 1 : 0,
        'confidence': result.confidence,
        'label': result.label,
        'faces_detected': result.facesDetected,
        'inference_time_ms': result.inferenceTimeMs,
        'model_version': result.modelVersion,
        'source_app': result.sourceApp,
        'spatial_artifact_score': result.spatialArtifactScore,
        'frequency_artifact_score': result.frequencyArtifactScore,
        'blending_score': result.blendingScore,
        'notes': result.notes,
        'fake_type': result.fakeType,
        'created_at': result.timestamp.toIso8601String(),
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<List<DetectionResult>> getRecent({
    int limit = 100,
    bool onlyDeepfakes = false,
  }) async {
    if (_db == null) await init();
    final where = onlyDeepfakes ? 'WHERE is_deepfake = 1' : '';
    final rows = await _db!.rawQuery(
      'SELECT * FROM detections $where ORDER BY created_at DESC LIMIT ?',
      [limit],
    );
    return rows.map(_rowToResult).toList();
  }

  Future<void> deleteDetection(int id) async {
    if (_db == null) await init();
    await _db!.delete('detections', where: 'id = ?', whereArgs: [id]);
  }

  Future<Map<String, dynamic>> getLocalStats() async {
    if (_db == null) await init();
    final totalRow =
        await _db!.rawQuery('SELECT COUNT(*) as cnt FROM detections');
    final fakeRow = await _db!.rawQuery(
      'SELECT COUNT(*) as cnt FROM detections WHERE is_deepfake = 1',
    );
    final total = (totalRow.first['cnt'] as int?) ?? 0;
    final fakes = (fakeRow.first['cnt'] as int?) ?? 0;
    return {
      'total': total,
      'deepfakes': fakes,
      'real': total - fakes,
    };
  }

  Future<void> clearAll() async {
    if (_db == null) await init();
    await _db!.delete('detections');
  }

  DetectionResult _rowToResult(Map<String, dynamic> row) {
    final conf = (row['confidence'] as num).toDouble();
    final isFake = (row['is_deepfake'] as int) == 1;

    return DetectionResult(
      recordId: row['id'] as int? ?? row['record_id'] as int?,
      isDeepfake: isFake,
      confidence: conf,
      label: row['label'] as String,
      facesDetected: row['faces_detected'] as int? ?? 1,
      faceResults: const [],
      inferenceTimeMs: (row['inference_time_ms'] as num? ?? 38.0).toDouble(),
      modelVersion: row['model_version'] as String? ?? 'EfficientNet-B4',
      sourceApp: row['source_app'] as String?,
      threshold: 0.75,
      spatialArtifactScore: (row['spatial_artifact_score'] as num?)?.toDouble() ??
          (isFake ? conf * 0.9 : conf * 0.2),
      frequencyArtifactScore: (row['frequency_artifact_score'] as num?)?.toDouble() ??
          (isFake ? conf * 0.85 : conf * 0.3),
      blendingScore: (row['blending_score'] as num?)?.toDouble() ??
          (isFake ? conf * 0.88 : conf * 0.2),
      notes: row['notes'] as String?,
      fakeType: row['fake_type'] as String?,
      timestamp: DateTime.tryParse(row['created_at'] as String) ?? DateTime.now(),
    );
  }
}
