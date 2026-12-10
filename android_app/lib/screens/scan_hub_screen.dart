// scan_hub_screen.dart — "Scan" tab: one entry point for checking a photo/frame or a video clip.
// Wraps the existing ScannerScreen (image) and VideoAnalyzerScreen (video) behind a segmented switch.

import 'package:flutter/material.dart';

import '../theme/app_theme.dart';
import 'scanner_screen.dart';
import 'video_analyzer_screen.dart';

class ScanHubScreen extends StatefulWidget {
  const ScanHubScreen({super.key});

  @override
  State<ScanHubScreen> createState() => _ScanHubScreenState();
}

class _ScanHubScreenState extends State<ScanHubScreen> {
  int _mode = 0; // 0 = image, 1 = video

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Scaffold(
      backgroundColor: c.bg,
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
              child: SizedBox(
                width: double.infinity,
                child: SegmentedButton<int>(
                  showSelectedIcon: false,
                  style: SegmentedButton.styleFrom(
                    visualDensity: VisualDensity.comfortable,
                    side: BorderSide(color: c.border),
                    selectedBackgroundColor: c.primary.withValues(alpha: 0.14),
                    selectedForegroundColor: c.primary,
                    foregroundColor: c.textMuted,
                  ),
                  segments: const [
                    ButtonSegment(
                      value: 0,
                      icon: Icon(Icons.image_search_rounded),
                      label: Text('Photo'),
                    ),
                    ButtonSegment(
                      value: 1,
                      icon: Icon(Icons.movie_filter_rounded),
                      label: Text('Video'),
                    ),
                  ],
                  selected: {_mode},
                  onSelectionChanged: (s) => setState(() => _mode = s.first),
                ),
              ),
            ),
            Expanded(
              child: IndexedStack(
                index: _mode,
                children: const [
                  ScannerScreen(),
                  VideoAnalyzerScreen(),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
