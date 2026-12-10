// estimate_note.dart — the "estimate, not proof" notice shown under every verdict (same wording as the video analyzer).

import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

class EstimateNote extends StatelessWidget {
  const EstimateNote({super.key});

  @override
  Widget build(BuildContext context) {
    final c = context.ac;
    return Text(
      'This is an estimate, not proof. New AI generators and heavy compression can cause mistakes.',
      style: TextStyle(fontSize: 12, color: c.textFaint),
    );
  }
}
