// history_screen.dart — Detection history log (Tab 4).
// Features search filters, CSV/JSON export, detail inspection (via DetectionCard), and pull-to-refresh.

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';

import '../services/app_state.dart';
import '../models/detection_result.dart';
import '../theme/app_theme.dart';
import '../widgets/detection_card.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  String _filterType = 'All'; // 'All' | 'Deepfakes' | 'Authentic'
  String _filterApp = 'All Apps';
  String _searchQuery = '';
  final TextEditingController _searchController = TextEditingController();

  final List<String> _apps = [
    'All Apps',
    'Instagram Reels',
    'TikTok',
    'YouTube Shorts',
    'X (Twitter)',
    'WhatsApp',
    'Scanner',
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<AppState>().refreshHistory();
    });
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final state = context.watch<AppState>();
    var records = state.history;

    // Apply Filter Type
    if (_filterType == 'Deepfakes') {
      records = records.where((r) => r.isDeepfake).toList();
    } else if (_filterType == 'Authentic') {
      records = records.where((r) => !r.isDeepfake && !r.noFace && !r.isError).toList();
    }

    // Apply App Filter
    if (_filterApp != 'All Apps') {
      records = records
          .where((r) =>
              r.sourceApp?.toLowerCase().contains(_filterApp.toLowerCase().split(' ').first) ??
              false)
          .toList();
    }

    // Apply Search Query
    if (_searchQuery.isNotEmpty) {
      records = records.where((r) {
        final q = _searchQuery.toLowerCase();
        final matchApp = r.sourceApp?.toLowerCase().contains(q) ?? false;
        final matchLabel = r.displayLabel.toLowerCase().contains(q);
        final matchNotes = r.notes?.toLowerCase().contains(q) ?? false;
        return matchApp || matchLabel || matchNotes;
      }).toList();
    }

    return Scaffold(
      body: RefreshIndicator(
        onRefresh: () async {
          await context.read<AppState>().refreshHistory();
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
                'History',
                style: GoogleFonts.inter(
                  fontSize: 22,
                  fontWeight: FontWeight.w800,
                  color: c.text,
                ),
              ),
              floating: true,
              backgroundColor: c.bg,
              actions: [
                IconButton(
                  icon: Icon(Icons.file_download_outlined, color: c.textMuted),
                  tooltip: 'Export report',
                  onPressed: () => _showExportDialog(context, state),
                ),
                IconButton(
                  icon: Icon(Icons.delete_sweep_outlined, color: c.textMuted),
                  tooltip: 'Clear history',
                  onPressed: () => _confirmClear(context),
                ),
                const SizedBox(width: 4),
              ],
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 100),
              sliver: SliverList(
                delegate: SliverChildListDelegate([
                  // ── Summary Row ──────────────────────────────────────────
                  _SummaryRow(records: state.history),
                  const SizedBox(height: 16),

                  // ── Search Bar ───────────────────────────────────────────
                  TextField(
                    controller: _searchController,
                    onChanged: (v) => setState(() => _searchQuery = v.trim()),
                    style: GoogleFonts.inter(color: c.text, fontSize: 14),
                    decoration: InputDecoration(
                      hintText: 'Search by app or result',
                      hintStyle: GoogleFonts.inter(color: c.textFaint, fontSize: 14),
                      prefixIcon: Icon(Icons.search_rounded, color: c.textFaint, size: 22),
                      suffixIcon: _searchQuery.isNotEmpty
                          ? IconButton(
                              icon: Icon(Icons.clear_rounded, color: c.textFaint, size: 20),
                              onPressed: () {
                                _searchController.clear();
                                setState(() => _searchQuery = '');
                              },
                            )
                          : null,
                      filled: true,
                      fillColor: c.card,
                      contentPadding:
                          const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(16),
                        borderSide: BorderSide(color: c.border),
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(16),
                        borderSide: BorderSide(color: c.border),
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(16),
                        borderSide: BorderSide(color: c.primary, width: 1.5),
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),

                  // ── Filter Chips ─────────────────────────────────────────
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      children: [
                        _FilterPill(
                          label: 'All (${state.history.length})',
                          isSelected: _filterType == 'All',
                          color: c.primary,
                          onTap: () => setState(() => _filterType = 'All'),
                        ),
                        const SizedBox(width: 8),
                        _FilterPill(
                          label: 'Deepfakes (${state.totalDeepfakes})',
                          isSelected: _filterType == 'Deepfakes',
                          color: c.danger,
                          onTap: () => setState(() => _filterType = 'Deepfakes'),
                        ),
                        const SizedBox(width: 8),
                        _FilterPill(
                          label: 'Authentic (${state.totalAuthentic})',
                          isSelected: _filterType == 'Authentic',
                          color: c.success,
                          onTap: () => setState(() => _filterType = 'Authentic'),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),

                  // ── Results Count + app filter ──────────────────────────
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        '${records.length} ${records.length == 1 ? 'result' : 'results'}',
                        style: GoogleFonts.inter(color: c.textFaint, fontSize: 13),
                      ),
                      DropdownButtonHideUnderline(
                        child: DropdownButton<String>(
                          value: _filterApp,
                          dropdownColor: c.card,
                          borderRadius: BorderRadius.circular(16),
                          icon: Icon(Icons.expand_more_rounded, color: c.primary),
                          style: GoogleFonts.inter(
                              color: c.primary,
                              fontSize: 13,
                              fontWeight: FontWeight.w600),
                          items: _apps
                              .map((a) => DropdownMenuItem(
                                    value: a,
                                    child: Text(a),
                                  ))
                              .toList(),
                          onChanged: (v) =>
                              setState(() => _filterApp = v ?? 'All Apps'),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),

                  // ── List ───────────────────────────────────────────────────
                  if (state.isLoading)
                    Center(
                        child: Padding(
                      padding: const EdgeInsets.all(32),
                      child: CircularProgressIndicator(color: c.primary),
                    ))
                  else if (records.isEmpty)
                    _EmptyHistory(filterType: _filterType)
                  else
                    ...records.map(
                      (r) => Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: DetectionCard(result: r, compact: false),
                      ),
                    ),
                ]),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showExportDialog(BuildContext context, AppState state) {
    final c = context.ac;
    showModalBottomSheet(
      context: context,
      backgroundColor: c.card,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
      ),
      builder: (_) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Export your results',
                style: GoogleFonts.inter(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                  color: c.text,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Copy your full history, including scores and timing, to share or save.',
                style: GoogleFonts.inter(fontSize: 13, color: c.textMuted),
              ),
              const SizedBox(height: 12),
              ListTile(
                contentPadding: EdgeInsets.zero,
                minTileHeight: 56,
                leading: Icon(Icons.table_chart_rounded, color: c.success),
                title: Text('Copy as spreadsheet (CSV)',
                    style: GoogleFonts.inter(color: c.text, fontSize: 15)),
                onTap: () {
                  Clipboard.setData(ClipboardData(text: state.exportHistoryAsCsv()));
                  Navigator.pop(context);
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('CSV report copied to clipboard')),
                  );
                },
              ),
              ListTile(
                contentPadding: EdgeInsets.zero,
                minTileHeight: 56,
                leading: Icon(Icons.code_rounded, color: c.primary),
                title: Text('Copy as data (JSON)',
                    style: GoogleFonts.inter(color: c.text, fontSize: 15)),
                onTap: () {
                  Clipboard.setData(ClipboardData(text: state.exportHistoryAsJson()));
                  Navigator.pop(context);
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('JSON data copied to clipboard')),
                  );
                },
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _confirmClear(BuildContext context) {
    final c = context.ac;
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        backgroundColor: c.card,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
        title: Text('Clear history?',
            style: GoogleFonts.inter(color: c.text, fontWeight: FontWeight.w700)),
        content: Text(
          'This deletes all saved results from this device. It can’t be undone.',
          style: GoogleFonts.inter(color: c.textMuted, fontSize: 14),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text('Cancel', style: TextStyle(color: c.textMuted)),
          ),
          TextButton(
            onPressed: () {
              context.read<AppState>().clearHistory();
              Navigator.pop(context);
            },
            child: Text('Delete all', style: TextStyle(color: c.danger)),
          ),
        ],
      ),
    );
  }
}

class _FilterPill extends StatelessWidget {
  final String label;
  final bool isSelected;
  final Color color;
  final VoidCallback onTap;

  const _FilterPill({
    required this.label,
    required this.isSelected,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Material(
      color: isSelected ? color.withValues(alpha: 0.14) : c.card,
      shape: StadiumBorder(
        side: BorderSide(
          color: isSelected ? color.withValues(alpha: 0.7) : c.border,
        ),
      ),
      child: InkWell(
        customBorder: const StadiumBorder(),
        onTap: onTap,
        child: Container(
          constraints: const BoxConstraints(minHeight: 40),
          padding: const EdgeInsets.symmetric(horizontal: 16),
          alignment: Alignment.center,
          child: Text(
            label,
            style: GoogleFonts.inter(
              fontSize: 13,
              fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
              color: isSelected ? color : c.textMuted,
            ),
          ),
        ),
      ),
    );
  }
}

class _SummaryRow extends StatelessWidget {
  final List<DetectionResult> records;
  const _SummaryRow({required this.records});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    final total = records.length;
    final deepfakes = records.where((r) => r.isDeepfake).length;
    final rate = total > 0 ? (deepfakes / total * 100).toStringAsFixed(1) : '0.0';

    return Row(
      children: [
        _SummaryChip(label: 'Checked', value: total.toString(), color: c.primary),
        const SizedBox(width: 10),
        _SummaryChip(label: 'Flagged', value: deepfakes.toString(), color: c.danger),
        const SizedBox(width: 10),
        _SummaryChip(label: 'Flag rate', value: '$rate%', color: c.warning),
      ],
    );
  }
}

class _SummaryChip extends StatelessWidget {
  final String label, value;
  final Color color;
  const _SummaryChip(
      {required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 14),
        decoration: BoxDecoration(
          color: c.card,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: c.border),
        ),
        child: Column(
          children: [
            Text(value,
                style: GoogleFonts.inter(
                    fontWeight: FontWeight.w800, fontSize: 20, color: color)),
            const SizedBox(height: 2),
            Text(label,
                style: GoogleFonts.inter(fontSize: 12, color: c.textMuted)),
          ],
        ),
      ),
    );
  }
}

class _EmptyHistory extends StatelessWidget {
  final String filterType;
  const _EmptyHistory({required this.filterType});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 48, horizontal: 24),
      child: Center(
        child: Column(
          children: [
            Container(
              width: 88,
              height: 88,
              decoration: BoxDecoration(
                color: c.primary.withValues(alpha: 0.10),
                shape: BoxShape.circle,
              ),
              child: Icon(Icons.history_toggle_off_rounded, size: 40, color: c.primary),
            ),
            const SizedBox(height: 18),
            Text(
              filterType == 'Deepfakes'
                  ? 'No deepfakes found'
                  : 'Nothing here yet',
              style: GoogleFonts.inter(
                  color: c.text, fontSize: 17, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 6),
            Text(
              'Scan a photo or video, or turn on live monitoring, and your results will show up here.',
              style: GoogleFonts.inter(color: c.textMuted, fontSize: 13, height: 1.4),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}
