// home_screen.dart — Home tab: protection status, quick actions, summary and recent checks.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';

import '../services/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/stat_card.dart';
import '../widgets/detection_card.dart';
import '../widgets/trend_chart.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _isRefreshing = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _refreshDashboard();
    });
  }

  Future<void> _refreshDashboard() async {
    setState(() => _isRefreshing = true);
    final state = context.read<AppState>();
    await Future.wait([
      state.checkBackendHealth(),
      state.refreshStats(),
      state.refreshHistory(),
    ]);
    if (mounted) setState(() => _isRefreshing = false);
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final c = context.ac;

    return Scaffold(
      backgroundColor: c.bg,
      body: SafeArea(
        bottom: false,
        child: RefreshIndicator(
          onRefresh: _refreshDashboard,
          color: c.primary,
          backgroundColor: c.card,
          child: CustomScrollView(
            physics: const AlwaysScrollableScrollPhysics(
              parent: BouncingScrollPhysics(),
            ),
            slivers: [
              SliverToBoxAdapter(child: _Header(refreshing: _isRefreshing, onRefresh: _refreshDashboard)),
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                sliver: SliverList(
                  delegate: SliverChildListDelegate([
                    const _StatusHero(),
                    const SizedBox(height: 24),
                    const _SectionTitle('Check something'),
                    const SizedBox(height: 12),
                    const _ActionCards(),
                    const SizedBox(height: 24),
                    const _SectionTitle('Your activity'),
                    const SizedBox(height: 12),
                    const _StatsRow(),
                    const SizedBox(height: 12),
                    TrendChart(history: state.history),
                    const SizedBox(height: 24),
                    const _RecentChecks(),
                  ]),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ── Header ─────────────────────────────────────────────────────────────────────

class _Header extends StatelessWidget {
  final bool refreshing;
  final VoidCallback onRefresh;
  const _Header({required this.refreshing, required this.onRefresh});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 16, 8, 12),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: c.primary,
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Icon(Icons.shield_rounded, color: Colors.white, size: 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'TrueFrame-X',
                  style: GoogleFonts.inter(
                    fontSize: 20,
                    fontWeight: FontWeight.w800,
                    color: c.text,
                  ),
                ),
                Text(
                  'Spot deepfakes and AI videos',
                  style: GoogleFonts.inter(fontSize: 12.5, color: c.textMuted),
                ),
              ],
            ),
          ),
          IconButton(
            tooltip: 'Refresh',
            onPressed: refreshing ? null : onRefresh,
            icon: refreshing
                ? SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(strokeWidth: 2, color: c.primary),
                  )
                : Icon(Icons.refresh_rounded, color: c.textMuted),
          ),
        ],
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  final String text;
  const _SectionTitle(this.text);

  @override
  Widget build(BuildContext context) {
    return Text(
      text,
      style: GoogleFonts.inter(
        fontSize: 17,
        fontWeight: FontWeight.w700,
        color: context.ac.text,
      ),
    );
  }
}

// ── Status hero ────────────────────────────────────────────────────────────────

class _StatusHero extends StatelessWidget {
  const _StatusHero();

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final c = context.ac;
    final isMonitoring = state.isMonitoring;
    final online = state.backendOnline || state.settings.demoMode;

    final List<Color> gradient;
    final IconData icon;
    final String title;
    final String subtitle;
    final String cta;
    final int tab;

    if (isMonitoring) {
      gradient = [c.danger, const Color(0xFFBE123C)];
      icon = Icons.radar_rounded;
      title = 'Monitoring is on';
      subtitle = 'Watching your screen for fake faces and AI-made video.';
      cta = 'Open monitor';
      tab = 1;
    } else if (online) {
      gradient = [c.primary, const Color(0xFF7C3AED)];
      icon = Icons.verified_user_rounded;
      title = 'Ready to check';
      subtitle = 'Pick a photo or video, or turn on live monitoring.';
      cta = 'Check a video or photo';
      tab = 2;
    } else {
      gradient = [const Color(0xFF64748B), const Color(0xFF334155)];
      icon = Icons.cloud_off_rounded;
      title = 'Server is offline';
      subtitle = 'Start the analysis server, then pull down to refresh.';
      cta = 'Open settings';
      tab = 4;
    }

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: gradient,
        ),
        borderRadius: BorderRadius.circular(24),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.18),
                  shape: BoxShape.circle,
                ),
                child: Icon(icon, color: Colors.white, size: 26),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Text(
                  title,
                  style: GoogleFonts.inter(
                    fontSize: 20,
                    fontWeight: FontWeight.w800,
                    color: Colors.white,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Text(
            subtitle,
            style: GoogleFonts.inter(
              fontSize: 14,
              height: 1.4,
              color: Colors.white.withValues(alpha: 0.88),
            ),
          ),
          const SizedBox(height: 18),
          SizedBox(
            width: double.infinity,
            child: FilledButton(
              onPressed: () => state.setTabIndex(tab),
              style: FilledButton.styleFrom(
                backgroundColor: Colors.white,
                foregroundColor: gradient.first,
              ),
              child: Text(cta),
            ),
          ),
        ],
      ),
    );
  }
}

// ── Quick actions ──────────────────────────────────────────────────────────────

class _ActionCards extends StatelessWidget {
  const _ActionCards();

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final c = context.ac;
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            child: _ActionCard(
              icon: Icons.document_scanner_rounded,
              color: c.info,
              title: 'Scan',
              subtitle: 'Photo or video from your phone',
              onTap: () => state.setTabIndex(2),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: _ActionCard(
              icon: Icons.radar_rounded,
              color: state.isMonitoring ? c.danger : c.primary,
              title: 'Live monitor',
              subtitle: state.isMonitoring ? 'On — tap to manage' : 'Watch while you scroll',
              onTap: () => state.setTabIndex(1),
            ),
          ),
        ],
      ),
    );
  }
}

class _ActionCard extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  const _ActionCard({
    required this.icon,
    required this.color,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Material(
      color: c.card,
      borderRadius: BorderRadius.circular(20),
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: c.border),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Icon(icon, color: color, size: 24),
              ),
              const SizedBox(height: 14),
              Text(
                title,
                style: GoogleFonts.inter(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: c.text,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                subtitle,
                style: GoogleFonts.inter(fontSize: 12.5, height: 1.35, color: c.textMuted),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ── Stats ──────────────────────────────────────────────────────────────────────

class _StatsRow extends StatelessWidget {
  const _StatsRow();

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final c = context.ac;

    return Row(
      children: [
        Expanded(
          child: StatCard(
            label: 'Checked',
            value: state.totalAnalyzed.toString(),
            icon: Icons.analytics_outlined,
            color: c.primary,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: StatCard(
            label: 'Flagged',
            value: state.totalDeepfakes.toString(),
            icon: Icons.flag_rounded,
            color: c.danger,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: StatCard(
            label: 'Flag rate',
            value: '${(state.deepfakeRate * 100).toStringAsFixed(1)}%',
            icon: Icons.pie_chart_outline_rounded,
            color: c.warning,
          ),
        ),
      ],
    );
  }
}

// ── Recent checks ──────────────────────────────────────────────────────────────

class _RecentChecks extends StatelessWidget {
  const _RecentChecks();

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final c = context.ac;
    final recent = state.history.take(4).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const _SectionTitle('Recent checks'),
            TextButton(
              onPressed: () => state.setTabIndex(3),
              child: Text(
                'See all',
                style: GoogleFonts.inter(
                  color: c.primary,
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        if (recent.isEmpty)
          const _EmptyState()
        else
          ...recent.map((r) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: DetectionCard(result: r, compact: true),
              )),
      ],
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState();

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
      decoration: BoxDecoration(
        color: c.card,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: c.border),
      ),
      child: Column(
        children: [
          Icon(Icons.inbox_outlined, size: 44, color: c.textFaint),
          const SizedBox(height: 12),
          Text(
            'Nothing checked yet',
            style: GoogleFonts.inter(
              color: c.text,
              fontSize: 16,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            'Scan a photo or video, or start live monitoring. Results show up here.',
            textAlign: TextAlign.center,
            style: GoogleFonts.inter(color: c.textMuted, fontSize: 13, height: 1.4),
          ),
        ],
      ),
    );
  }
}
