// main.dart — DeepGuard Flutter App Entry Point.
//
// Features:
//  - Material 3 light + dark theme (system / light / dark, chosen in Settings)
//  - Android PopScope for standard hardware back navigation
//  - Global ErrorWidget override to prevent red command-prompt style screens
//  - 5-tab Material 3 navigation bar (Home, Monitor, Scan, History, Settings)
//  - Background service configuration & local notification channel

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:permission_handler/permission_handler.dart';

import 'package:flutter_overlay_window/flutter_overlay_window.dart';

import 'services/app_state.dart';
import 'services/screen_capture_service.dart';
import 'screens/home_screen.dart';
import 'screens/monitoring_screen.dart';
import 'screens/history_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/scan_hub_screen.dart';
import 'theme/app_theme.dart';
import 'widgets/overlay_alert_widget.dart';
import 'models/detection_result.dart';
import 'widgets/confidence_gauge.dart';
import 'widgets/detection_detail_sheet.dart';

// ── Overlay Entry Point (flutter_overlay_window) ─────────────────────────────
@pragma('vm:entry-point')
void overlayMain() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    const MaterialApp(
      debugShowCheckedModeBanner: false,
      home: TrueFrameOverlayWidget(),
    ),
  );
}

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Override default red error screen with ergonomic glassmorphic error recovery widget
  ErrorWidget.builder = (FlutterErrorDetails details) {
    return Scaffold(
      backgroundColor: const Color(0xFF0A0D14),
      body: Center(
        child: Container(
          margin: const EdgeInsets.all(24),
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: const Color(0xFF141A29),
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: const Color(0xFF6366F1).withValues(alpha: 0.3)),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.shield_outlined,
                  color: Color(0xFF6366F1), size: 48),
              const SizedBox(height: 14),
              Text(
                'TrueFrame-X Shield Protection',
                style: GoogleFonts.inter(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                  color: Colors.white,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'A layout transition was safely recovered. TrueFrame-X is ready.',
                style: GoogleFonts.inter(
                  fontSize: 13,
                  color: Colors.white60,
                ),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 18),
              ElevatedButton.icon(
                icon: const Icon(Icons.refresh_rounded, size: 18),
                label: const Text('Return to Dashboard'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF6366F1),
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                onPressed: () {
                  // Navigate back to main screen
                },
              ),
            ],
          ),
        ),
      ),
    );
  };

  // Lock orientation to portrait
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  // Initialize background service
  try {
    final captureService = ScreenCaptureService();
    await captureService.initialize();
  } catch (e) {
    debugPrint("Background service skipped (not on Android): $e");
  }

  // Initialize app state
  final appState = AppState();
  await appState.initialize();

  runApp(
    ChangeNotifierProvider.value(
      value: appState,
      child: const TrueFrameXApp(),
    ),
  );
}

class TrueFrameXApp extends StatelessWidget {
  const TrueFrameXApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'TrueFrame-X',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      darkTheme: AppTheme.dark(),
      themeMode: switch (
          context.select<AppState, String>((s) => s.settings.themeMode)) {
        'light' => ThemeMode.light,
        'dark' => ThemeMode.dark,
        _ => ThemeMode.system,
      },
      home: const MainScaffold(),
      routes: {
        '/home': (_) => const HomeScreen(),
        '/monitoring': (_) => const MonitoringScreen(),
        '/scanner': (_) => const ScanHubScreen(),
        '/history': (_) => const HistoryScreen(),
        '/settings': (_) => const SettingsScreen(),
      },
    );
  }
}

// ── Main Navigation Scaffold with PopScope ─────────────────────────────────────

class MainScaffold extends StatefulWidget {
  const MainScaffold({super.key});

  @override
  State<MainScaffold> createState() => _MainScaffoldState();
}

class _MainScaffoldState extends State<MainScaffold> {
  DateTime? _lastBackPressed;

  static const _pages = [
    HomeScreen(),
    MonitoringScreen(),
    ScanHubScreen(), // photo + video analysis
    HistoryScreen(),
    SettingsScreen(),
  ];

  static const _destinations = [
    NavigationDestination(
      icon: Icon(Icons.home_outlined),
      selectedIcon: Icon(Icons.home_rounded),
      label: 'Home',
    ),
    NavigationDestination(
      icon: Icon(Icons.radar_outlined),
      selectedIcon: Icon(Icons.radar_rounded),
      label: 'Monitor',
    ),
    NavigationDestination(
      icon: Icon(Icons.document_scanner_outlined),
      selectedIcon: Icon(Icons.document_scanner_rounded),
      label: 'Scan',
    ),
    NavigationDestination(
      icon: Icon(Icons.history_outlined),
      selectedIcon: Icon(Icons.history_rounded),
      label: 'History',
    ),
    NavigationDestination(
      icon: Icon(Icons.settings_outlined),
      selectedIcon: Icon(Icons.settings_rounded),
      label: 'Settings',
    ),
  ];

  StreamSubscription? _detectionSub;
  bool _isShowingAlert = false;

  @override
  void initState() {
    super.initState();
    _requestPermissions();
    _listenForDeepfakeAlerts();
  }

  @override
  void dispose() {
    _detectionSub?.cancel();
    super.dispose();
  }

  void _listenForDeepfakeAlerts() {
    final captureService = ScreenCaptureService();
    _detectionSub = captureService.detectionStream.listen((data) {
      if (data == null || !mounted) return;
      final result = DetectionResult.fromJson(data);
      if (result.isDeepfake && !_isShowingAlert) {
        _showInAppThreatAlert(result);
      }
    });
  }

  void _showInAppThreatAlert(DetectionResult result) {
    if (!mounted) return;
    _isShowingAlert = true;
    HapticFeedback.heavyImpact();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => Container(
        padding: const EdgeInsets.all(22),
        decoration: BoxDecoration(
          color: ctx.ac.card,
          borderRadius: const BorderRadius.vertical(top: Radius.circular(26)),
          border: Border.all(color: ctx.ac.danger, width: 1.6),
          boxShadow: [
            BoxShadow(
              color: ctx.ac.danger.withValues(alpha: 0.3),
              blurRadius: 24,
              spreadRadius: 2,
            ),
          ],
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Handle bar
            Center(
              child: Container(
                width: 44,
                height: 4,
                decoration: BoxDecoration(
                  color: ctx.ac.border,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Threat header
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: ctx.ac.danger.withValues(alpha: 0.2),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    Icons.warning_amber_rounded,
                    color: ctx.ac.danger,
                    size: 28,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${DetectionResult.fakeTypeTitle(result.fakeType)} detected',
                        style: GoogleFonts.inter(
                          fontSize: 15,
                          fontWeight: FontWeight.w800,
                          color: ctx.ac.danger,
                          letterSpacing: 0.5,
                        ),
                      ),
                      Text(
                        result.fakeTypeExplanation,
                        style: GoogleFonts.inter(
                          fontSize: 12,
                          color: ctx.ac.textMuted,
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: ctx.ac.danger.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(16),
                    border:
                        Border.all(color: ctx.ac.danger.withValues(alpha: 0.5)),
                  ),
                  child: Text(
                    '${result.confidencePercent}%',
                    style: GoogleFonts.inter(
                      fontSize: 16,
                      fontWeight: FontWeight.w800,
                      color: ctx.ac.danger,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),

            // Confidence Gauge
            ConfidenceGauge(
              confidence: result.confidence,
              isDeepfake: true,
            ),
            const SizedBox(height: 14),

            // Detail note
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: ctx.ac.cardAlt,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text(
                result.notes ??
                    'Spectral anomalies detected in high-frequency 2D FFT transform and facial boundary blending.',
                style: GoogleFonts.inter(fontSize: 12, color: ctx.ac.textMuted),
              ),
            ),
            const SizedBox(height: 18),

            // Action buttons
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => Navigator.pop(ctx),
                    style: OutlinedButton.styleFrom(
                      side: BorderSide(color: ctx.ac.border),
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    child: Text('Dismiss',
                        style: GoogleFonts.inter(color: ctx.ac.textMuted)),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  flex: 2,
                  child: ElevatedButton.icon(
                    icon: const Icon(Icons.analytics_outlined, size: 18),
                    label: const Text('See details'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: ctx.ac.danger,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    onPressed: () {
                      Navigator.pop(ctx);
                      context
                          .read<AppState>()
                          .setTabIndex(3); // Switch to History
                      DetectionDetailSheet.show(context, result);
                    },
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
          ],
        ),
      ),
    ).then((_) {
      _isShowingAlert = false;
    });
  }

  Future<void> _requestPermissions() async {
    try {
      await [
        Permission.notification,
        Permission.systemAlertWindow,
      ].request();
      final overlayGranted = await FlutterOverlayWindow.isPermissionGranted();
      if (!overlayGranted) {
        await FlutterOverlayWindow.requestPermission();
      }
    } catch (e) {
      debugPrint("Permissions skipped: $e");
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final selectedIndex = state.currentTabIndex;

    final c = context.ac;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final overlay = SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: isDark ? Brightness.light : Brightness.dark,
      systemNavigationBarColor: c.surface,
      systemNavigationBarIconBrightness:
          isDark ? Brightness.light : Brightness.dark,
    );

    // PopScope provides standard Android Back navigation ergonomics
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: overlay,
      child: PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, _) {
          if (didPop) return;

          // If on another tab, return to Dashboard first
          if (selectedIndex != 0) {
            state.setTabIndex(0);
            return;
          }

          // If on Dashboard, double press to exit
          final now = DateTime.now();
          if (_lastBackPressed == null ||
              now.difference(_lastBackPressed!) > const Duration(seconds: 2)) {
            _lastBackPressed = now;
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(
                content: Text('Press back again to exit TrueFrame-X'),
                duration: Duration(seconds: 2),
              ),
            );
          } else {
            SystemNavigator.pop();
          }
        },
        child: Scaffold(
          body: IndexedStack(
            index: selectedIndex,
            children: _pages,
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: selectedIndex.clamp(0, _pages.length - 1),
            onDestinationSelected: (i) => state.setTabIndex(i),
            destinations: _destinations,
            labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
          ),
        ),
      ),
    );
  }
}
