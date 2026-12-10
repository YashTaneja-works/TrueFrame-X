// settings_screen.dart — App configuration & detection tuning (Tab 5).
// Grouped Material 3 sections: Detection, Alerts, Appearance, Server, Testing, About.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';

import '../services/app_state.dart';
import '../models/detection_result.dart';
import '../theme/app_theme.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late TextEditingController _urlController;
  bool _testingConnection = false;
  String? _connectionStatus;

  @override
  void initState() {
    super.initState();
    final s = context.read<AppState>().settings;
    _urlController = TextEditingController(text: s.backendUrl);
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final state = context.watch<AppState>();
    final settings = state.settings;

    return Scaffold(
      body: RefreshIndicator(
        onRefresh: () async {
          await state.checkBackendHealth();
        },
        color: c.primary,
        backgroundColor: c.card,
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(
            parent: BouncingScrollPhysics(),
          ),
          slivers: [
            SliverAppBar(
              title: Text(
                'Settings',
                style: GoogleFonts.inter(
                  fontSize: 22,
                  fontWeight: FontWeight.w800,
                  color: c.text,
                ),
              ),
              floating: true,
              backgroundColor: c.bg,
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 100),
              sliver: SliverList(
                delegate: SliverChildListDelegate([
                  // ── Detection ─────────────────────────────────────────────
                  const _SectionHeader(title: 'Detection'),
                  _SettingsCard(children: [
                    _SafeSensitivitySliderTile(
                      label: 'Alert sensitivity',
                      subtitle:
                          'How sure the app must be before it warns you about a fake',
                      value: settings.sensitivityThreshold,
                      onChanged: (v) => state.updateSettings(
                          settings.copyWith(sensitivityThreshold: v)),
                    ),
                    const Divider(indent: 16, endIndent: 16),
                    _SliderTile(
                      label: 'Screen check speed',
                      subtitle:
                          'How often live monitoring looks at your screen',
                      value: settings.captureIntervalSeconds.toDouble(),
                      min: 1,
                      max: 10,
                      divisions: 9,
                      valueLabel: 'Every ${settings.captureIntervalSeconds}s',
                      onChanged: (v) => state.updateSettings(
                          settings.copyWith(captureIntervalSeconds: v.round())),
                    ),
                  ]),
                  const SizedBox(height: 24),

                  // ── Alerts ────────────────────────────────────────────────
                  const _SectionHeader(title: 'Alerts'),
                  _SettingsCard(children: [
                    _SwitchTile(
                      icon: Icons.layers_outlined,
                      label: 'Warning pop-up',
                      subtitle:
                          'Show a warning banner on top of the video you’re watching',
                      value: settings.overlayEnabled,
                      onChanged: (v) => state
                          .updateSettings(settings.copyWith(overlayEnabled: v)),
                    ),
                    const Divider(indent: 72, endIndent: 16),
                    _SwitchTile(
                      icon: Icons.notifications_active_outlined,
                      label: 'Notifications',
                      subtitle: 'Send a notification when fake media is found',
                      value: settings.notificationsEnabled,
                      onChanged: (v) => state.updateSettings(
                          settings.copyWith(notificationsEnabled: v)),
                    ),
                    const Divider(indent: 72, endIndent: 16),
                    _SwitchTile(
                      icon: Icons.vibration_rounded,
                      label: 'Vibrate on alert',
                      subtitle:
                          'Buzz your phone when a likely fake is detected',
                      value: settings.vibrationAlerts,
                      onChanged: (v) => state.updateSettings(
                          settings.copyWith(vibrationAlerts: v)),
                    ),
                  ]),
                  const SizedBox(height: 24),

                  // ── Appearance ────────────────────────────────────────────
                  const _SectionHeader(title: 'Appearance'),
                  _SettingsCard(children: [
                    Padding(
                      padding: const EdgeInsets.all(16),
                      child: SizedBox(
                        width: double.infinity,
                        child: SegmentedButton<String>(
                          segments: const [
                            ButtonSegment(
                                value: 'system',
                                icon: Icon(Icons.brightness_auto_outlined),
                                label: Text('System')),
                            ButtonSegment(
                                value: 'light',
                                icon: Icon(Icons.light_mode_outlined),
                                label: Text('Light')),
                            ButtonSegment(
                                value: 'dark',
                                icon: Icon(Icons.dark_mode_outlined),
                                label: Text('Dark')),
                          ],
                          selected: {settings.themeMode},
                          showSelectedIcon: false,
                          onSelectionChanged: (sel) => state.updateSettings(
                              settings.copyWith(themeMode: sel.first)),
                        ),
                      ),
                    ),
                  ]),
                  const SizedBox(height: 24),

                  // ── Server ────────────────────────────────────────────────
                  const _SectionHeader(title: 'Server'),
                  _SettingsCard(children: [
                    _BackendUrlField(
                      controller: _urlController,
                      status: _connectionStatus,
                      latencyMs: state.latencyMs,
                      isTesting: _testingConnection,
                      onTest: _testConnection,
                      onSave: () => _saveUrl(context, settings),
                    ),
                  ]),
                  const SizedBox(height: 24),

                  // ── Testing ───────────────────────────────────────────────
                  const _SectionHeader(title: 'Testing'),
                  _SettingsCard(children: [
                    _SwitchTile(
                      icon: Icons.science_outlined,
                      label: 'Demo mode',
                      subtitle:
                          'Use sample results instead of the server, handy for trying the app offline',
                      value: settings.demoMode,
                      onChanged: (v) =>
                          state.updateSettings(settings.copyWith(demoMode: v)),
                    ),
                  ]),
                  const SizedBox(height: 24),

                  // ── About ─────────────────────────────────────────────────
                  const _SectionHeader(title: 'About'),
                  const _SettingsCard(children: [
                    _InfoTile(label: 'App', value: 'TrueFrame-X v1.2'),
                    Divider(indent: 16, endIndent: 16),
                    _InfoTile(
                        label: 'Face deepfake check',
                        value: 'CLIP ViT-L/14 (fine-tuned)'),
                    Divider(indent: 16, endIndent: 16),
                    _InfoTile(
                        label: 'AI-video check',
                        value: 'CLIP ViT-B/16 + linear probe'),
                    Divider(indent: 16, endIndent: 16),
                    _InfoTile(
                        label: 'Trained on',
                        value: 'FF++, DFDC, Gen-videos, Kinetics-700'),
                    Divider(indent: 16, endIndent: 16),
                    _InfoTile(label: 'Server', value: 'FastAPI + PyTorch'),
                  ]),
                  const SizedBox(height: 12),
                ]),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _testConnection(BuildContext context) async {
    setState(() {
      _testingConnection = true;
      _connectionStatus = null;
    });
    final state = context.read<AppState>();
    await state.updateSettings(
      state.settings.copyWith(backendUrl: _urlController.text.trim()),
    );
    await state.checkBackendHealth();
    setState(() {
      _testingConnection = false;
      _connectionStatus = state.backendOnline
          ? '✅ Connected (${state.latencyMs}ms)'
          : '❌ Unreachable (Check Wi-Fi IP / Server)';
    });
  }

  void _saveUrl(BuildContext context, AppSettings current) {
    context.read<AppState>().updateSettings(
          current.copyWith(backendUrl: _urlController.text.trim()),
        );
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Server address saved')),
    );
  }
}

// ── Safe Sensitivity Slider with Presets & Warning Notification ───────────────

class _SafeSensitivitySliderTile extends StatelessWidget {
  final String label;
  final String subtitle;
  final double value;
  final ValueChanged<double> onChanged;

  const _SafeSensitivitySliderTile({
    required this.label,
    required this.subtitle,
    required this.value,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final clampedValue = value.clamp(0.10, 0.99);
    final percentage = (clampedValue * 100).round();
    final isAbove90 = percentage > 90;
    final accent = isAbove90 ? c.warning : c.primary;

    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                label,
                style: GoogleFonts.inter(
                  color: c.text,
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                ),
              ),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  '$percentage%',
                  style: GoogleFonts.inter(
                    color: accent,
                    fontWeight: FontWeight.w800,
                    fontSize: 13,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            subtitle,
            style: GoogleFonts.inter(
                color: c.textMuted, fontSize: 13, height: 1.3),
          ),
          const SizedBox(height: 8),

          // Safe Slider (Guaranteed bounds 0.10 to 0.99)
          Slider(
            value: clampedValue,
            min: 0.10,
            max: 0.99,
            divisions: 89, // Step by 1% smoothly
            activeColor: accent,
            inactiveColor: c.cardAlt,
            onChanged: (v) => onChanged(v.clamp(0.10, 0.99)),
          ),

          // Presets row
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _PresetButton(
                  label: 'Relaxed 50%',
                  value: 0.50,
                  current: clampedValue,
                  onTap: onChanged),
              _PresetButton(
                  label: 'Balanced 75%',
                  value: 0.75,
                  current: clampedValue,
                  onTap: onChanged),
              _PresetButton(
                  label: 'Strict 90%',
                  value: 0.90,
                  current: clampedValue,
                  onTap: onChanged),
              _PresetButton(
                  label: 'Max 95%',
                  value: 0.95,
                  current: clampedValue,
                  onTap: onChanged),
            ],
          ),

          // Friendly note when set above 90%
          if (isAbove90) ...[
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: c.warning.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(14),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.info_outline_rounded, color: c.warning, size: 20),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Above 90% the app only warns you when it is almost certain, so it may miss some fakes. 70–85% works best for social media.',
                      style: GoogleFonts.inter(
                        fontSize: 12,
                        color: c.textMuted,
                        height: 1.4,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _PresetButton extends StatelessWidget {
  final String label;
  final double value;
  final double current;
  final ValueChanged<double> onTap;

  const _PresetButton({
    required this.label,
    required this.value,
    required this.current,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final isSelected = (current - value).abs() < 0.03;

    return Material(
      color: isSelected ? c.primary.withValues(alpha: 0.14) : c.cardAlt,
      shape: StadiumBorder(
        side: BorderSide(color: isSelected ? c.primary : Colors.transparent),
      ),
      child: InkWell(
        customBorder: const StadiumBorder(),
        onTap: () => onTap(value),
        child: Container(
          constraints: const BoxConstraints(minHeight: 40),
          padding: const EdgeInsets.symmetric(horizontal: 14),
          alignment: Alignment.center,
          child: Text(
            label,
            style: GoogleFonts.inter(
              fontSize: 12,
              fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
              color: isSelected ? c.primary : c.textMuted,
            ),
          ),
        ),
      ),
    );
  }
}

// ── Helper Widgets ─────────────────────────────────────────────────────────────

class _SectionHeader extends StatelessWidget {
  final String title;
  const _SectionHeader({required this.title});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Padding(
      padding: const EdgeInsets.only(bottom: 8, left: 8),
      child: Text(title,
          style: GoogleFonts.inter(
              fontSize: 14, fontWeight: FontWeight.w700, color: c.primary)),
    );
  }
}

class _SettingsCard extends StatelessWidget {
  final List<Widget> children;
  const _SettingsCard({required this.children});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Container(
      decoration: BoxDecoration(
        color: c.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: c.border),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(children: children),
    );
  }
}

class _SwitchTile extends StatelessWidget {
  final IconData icon;
  final String label, subtitle;
  final bool value;
  final ValueChanged<bool> onChanged;

  const _SwitchTile({
    required this.icon,
    required this.label,
    required this.subtitle,
    required this.value,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return SwitchListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      secondary: Container(
        width: 40,
        height: 40,
        decoration: BoxDecoration(
          color: c.primary.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(icon, color: c.primary, size: 22),
      ),
      title: Text(label,
          style: GoogleFonts.inter(
              color: c.text, fontSize: 15, fontWeight: FontWeight.w600)),
      subtitle: Padding(
        padding: const EdgeInsets.only(top: 2),
        child: Text(subtitle,
            style: GoogleFonts.inter(
                color: c.textMuted, fontSize: 13, height: 1.3)),
      ),
      value: value,
      onChanged: onChanged,
    );
  }
}

class _SliderTile extends StatelessWidget {
  final String label, subtitle, valueLabel;
  final double value, min, max;
  final int divisions;
  final ValueChanged<double> onChanged;

  const _SliderTile({
    required this.label,
    required this.subtitle,
    required this.value,
    required this.min,
    required this.max,
    required this.divisions,
    required this.valueLabel,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final clampedVal = value.clamp(min, max);

    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label,
                  style: GoogleFonts.inter(
                      color: c.text,
                      fontSize: 15,
                      fontWeight: FontWeight.w600)),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
                decoration: BoxDecoration(
                  color: c.primary.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(valueLabel,
                    style: GoogleFonts.inter(
                        color: c.primary,
                        fontWeight: FontWeight.w700,
                        fontSize: 13)),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(subtitle,
              style: GoogleFonts.inter(
                  color: c.textMuted, fontSize: 13, height: 1.3)),
          Slider(
            value: clampedVal,
            min: min,
            max: max,
            divisions: divisions,
            activeColor: c.primary,
            inactiveColor: c.cardAlt,
            onChanged: onChanged,
          ),
        ],
      ),
    );
  }
}

class _InfoTile extends StatelessWidget {
  final String label, value;
  const _InfoTile({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return ConstrainedBox(
      constraints: const BoxConstraints(minHeight: 56),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        child: Row(
          children: [
            Text(label,
                style: GoogleFonts.inter(color: c.textMuted, fontSize: 14)),
            const SizedBox(width: 16),
            Expanded(
              child: Text(value,
                  textAlign: TextAlign.end,
                  style: GoogleFonts.inter(
                      color: c.text,
                      fontSize: 14,
                      fontWeight: FontWeight.w600)),
            ),
          ],
        ),
      ),
    );
  }
}

class _BackendUrlField extends StatelessWidget {
  final TextEditingController controller;
  final String? status;
  final int latencyMs;
  final bool isTesting;
  final Function(BuildContext) onTest;
  final VoidCallback onSave;

  const _BackendUrlField({
    required this.controller,
    required this.status,
    required this.latencyMs,
    required this.isTesting,
    required this.onTest,
    required this.onSave,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('Server address',
                  style: GoogleFonts.inter(
                      color: c.text,
                      fontSize: 15,
                      fontWeight: FontWeight.w600)),
              if (latencyMs > 0)
                Text('${latencyMs}ms',
                    style: GoogleFonts.inter(
                        color: c.success,
                        fontSize: 12,
                        fontWeight: FontWeight.w700)),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'Default is the public server. Own PC on Wi-Fi: http://192.168.X.X:8000 · Emulator: http://10.0.2.2:8000',
            style: GoogleFonts.inter(
                color: c.textMuted, fontSize: 13, height: 1.3),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: controller,
            keyboardType: TextInputType.url,
            style: GoogleFonts.inter(color: c.text, fontSize: 14),
            decoration: InputDecoration(
              filled: true,
              fillColor: c.cardAlt,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
                borderSide: BorderSide.none,
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
                borderSide: BorderSide(color: c.primary, width: 1.5),
              ),
              hintText: 'https://customer-niece-catty.ngrok-free.dev',
              hintStyle: GoogleFonts.inter(color: c.textFaint),
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            ),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: isTesting ? null : () => onTest(context),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: c.primary,
                    side: BorderSide(color: c.primary),
                  ),
                  child: isTesting
                      ? SizedBox(
                          height: 18,
                          width: 18,
                          child: CircularProgressIndicator(
                              strokeWidth: 2, color: c.primary))
                      : const Text('Test connection'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: ElevatedButton(
                  onPressed: onSave,
                  child: const Text('Save'),
                ),
              ),
            ],
          ),
          if (status != null) ...[
            const SizedBox(height: 10),
            Text(status!,
                style: GoogleFonts.inter(
                    color: status!.startsWith('✅') ? c.success : c.danger,
                    fontSize: 13,
                    fontWeight: FontWeight.w600)),
          ],
        ],
      ),
    );
  }
}
