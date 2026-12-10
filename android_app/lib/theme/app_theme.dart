// app_theme.dart — Material 3 light + dark theme and semantic colour tokens.
//
// Screens read colours through `context.ac` (AppColors) instead of hard-coding hex values, so
// every surface works in both modes:
//   bg / surface / card   page background, bars, raised cards
//   border                hairlines and outlines
//   text / textMuted / textFaint   primary, secondary and hint text/icons
//   primary / success / danger / warning / info   brand and status colours
//   onColor               text/icons drawn on a filled primary/danger/success surface (always white)

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

@immutable
class AppColors extends ThemeExtension<AppColors> {
  final Color bg;
  final Color surface;
  final Color card;
  final Color cardAlt;
  final Color border;
  final Color text;
  final Color textMuted;
  final Color textFaint;
  final Color primary;
  final Color success;
  final Color danger;
  final Color warning;
  final Color info;
  final Color onColor;

  const AppColors({
    required this.bg,
    required this.surface,
    required this.card,
    required this.cardAlt,
    required this.border,
    required this.text,
    required this.textMuted,
    required this.textFaint,
    required this.primary,
    required this.success,
    required this.danger,
    required this.warning,
    required this.info,
    this.onColor = Colors.white,
  });

  static const dark = AppColors(
    bg: Color(0xFF0A0D14),
    surface: Color(0xFF0E131F),
    card: Color(0xFF141A29),
    cardAlt: Color(0xFF1B2335),
    border: Color(0x14FFFFFF),
    text: Color(0xFFF1F5F9),
    textMuted: Color(0xFF9AA6BA),
    textFaint: Color(0xFF64708A),
    primary: Color(0xFF6366F1),
    success: Color(0xFF10B981),
    danger: Color(0xFFF43F5E),
    warning: Color(0xFFF59E0B),
    info: Color(0xFF06B6D4),
  );

  static const light = AppColors(
    bg: Color(0xFFF5F6FA),
    surface: Color(0xFFFFFFFF),
    card: Color(0xFFFFFFFF),
    cardAlt: Color(0xFFF0F2F8),
    border: Color(0xFFE3E6EF),
    text: Color(0xFF0F172A),
    textMuted: Color(0xFF475569),
    textFaint: Color(0xFF8793A8),
    primary: Color(0xFF4F46E5),
    success: Color(0xFF059669),
    danger: Color(0xFFE11D48),
    warning: Color(0xFFD97706),
    info: Color(0xFF0891B2),
  );

  @override
  AppColors copyWith({Color? bg}) => this;

  @override
  AppColors lerp(ThemeExtension<AppColors>? other, double t) {
    if (other is! AppColors) return this;
    Color l(Color a, Color b) => Color.lerp(a, b, t)!;
    return AppColors(
      bg: l(bg, other.bg),
      surface: l(surface, other.surface),
      card: l(card, other.card),
      cardAlt: l(cardAlt, other.cardAlt),
      border: l(border, other.border),
      text: l(text, other.text),
      textMuted: l(textMuted, other.textMuted),
      textFaint: l(textFaint, other.textFaint),
      primary: l(primary, other.primary),
      success: l(success, other.success),
      danger: l(danger, other.danger),
      warning: l(warning, other.warning),
      info: l(info, other.info),
    );
  }
}

extension AppColorsContext on BuildContext {
  AppColors get ac => Theme.of(this).extension<AppColors>()!;
}

class AppTheme {
  static ThemeData light() => _build(Brightness.light, AppColors.light);
  static ThemeData dark() => _build(Brightness.dark, AppColors.dark);

  static ThemeData _build(Brightness b, AppColors c) {
    final base = ThemeData(brightness: b, useMaterial3: true);
    final scheme = ColorScheme.fromSeed(
      seedColor: c.primary,
      brightness: b,
    ).copyWith(
      primary: c.primary,
      onPrimary: Colors.white,
      secondary: c.success,
      surface: c.surface,
      onSurface: c.text,
      error: c.danger,
      outline: c.border,
    );
    final text = GoogleFonts.interTextTheme(base.textTheme).apply(
      bodyColor: c.text,
      displayColor: c.text,
    );

    return base.copyWith(
      extensions: [c],
      colorScheme: scheme,
      scaffoldBackgroundColor: c.bg,
      textTheme: text.copyWith(
        headlineLarge: text.headlineLarge?.copyWith(fontSize: 26, fontWeight: FontWeight.w800),
        headlineMedium: text.headlineMedium?.copyWith(fontSize: 20, fontWeight: FontWeight.w700),
        titleLarge: text.titleLarge?.copyWith(fontSize: 17, fontWeight: FontWeight.w700),
        titleMedium: text.titleMedium?.copyWith(fontSize: 15, fontWeight: FontWeight.w600),
        bodyLarge: text.bodyLarge?.copyWith(fontSize: 15, color: c.textMuted),
        bodyMedium: text.bodyMedium?.copyWith(fontSize: 13, color: c.textMuted),
        labelLarge: text.labelLarge?.copyWith(fontSize: 14, fontWeight: FontWeight.w600),
      ),
      cardTheme: CardThemeData(
        color: c.card,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: BorderSide(color: c.border),
        ),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: c.bg,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: GoogleFonts.inter(
          fontSize: 20,
          fontWeight: FontWeight.w700,
          color: c.text,
        ),
        iconTheme: IconThemeData(color: c.textMuted),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: c.primary,
          foregroundColor: Colors.white,
          minimumSize: const Size(0, 48),
          padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: GoogleFonts.inter(fontSize: 15, fontWeight: FontWeight.w700),
          elevation: 0,
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(0, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: GoogleFonts.inter(fontSize: 15, fontWeight: FontWeight.w700),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: c.text,
          minimumSize: const Size(0, 48),
          side: BorderSide(color: c.border),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: GoogleFonts.inter(fontSize: 15, fontWeight: FontWeight.w600),
        ),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith(
          (s) => s.contains(WidgetState.selected) ? Colors.white : c.textFaint,
        ),
        trackColor: WidgetStateProperty.resolveWith(
          (s) => s.contains(WidgetState.selected) ? c.primary : c.cardAlt,
        ),
        trackOutlineColor: WidgetStateProperty.resolveWith(
          (s) => s.contains(WidgetState.selected) ? Colors.transparent : c.border,
        ),
      ),
      dividerTheme: DividerThemeData(color: c.border, thickness: 1, space: 1),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: c.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        height: 68,
        indicatorColor: c.primary.withValues(alpha: b == Brightness.dark ? 0.22 : 0.12),
        iconTheme: WidgetStateProperty.resolveWith(
          (s) => IconThemeData(
            size: 24,
            color: s.contains(WidgetState.selected) ? c.primary : c.textFaint,
          ),
        ),
        labelTextStyle: WidgetStateProperty.resolveWith(
          (s) => GoogleFonts.inter(
            fontSize: 12,
            fontWeight: s.contains(WidgetState.selected) ? FontWeight.w700 : FontWeight.w500,
            color: s.contains(WidgetState.selected) ? c.primary : c.textFaint,
          ),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: b == Brightness.dark ? c.cardAlt : const Color(0xFF1F2937),
        contentTextStyle: GoogleFonts.inter(color: Colors.white, fontSize: 13),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: c.card,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
        ),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(color: c.primary),
    );
  }
}
