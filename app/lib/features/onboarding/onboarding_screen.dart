import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/models.dart';
import '../../core/state.dart';
import '../../widgets/math_input_bar.dart';
import '../../widgets/math_renderer.dart';
import '../settings/settings_screen.dart';

class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  PlacementStartModel? _session;
  PlacementStepModel? _latestStep;
  bool _loading = false;
  String? _error;
  final _answerController = TextEditingController();

  static const _tiers = <(String name, String ratingRange, String equiv)>[
    ('Foundations', 'Rating ~200', 'Elementary Arithmetic & Number Sense'),
    ('Intermediate', 'Rating ~700', 'Pre-Algebra, Algebra I & Euclidean Geometry'),
    ('Advanced', 'Rating ~1300', 'Algebra II, Trigonometry & Pre-Calculus'),
    ('Undergraduate', 'Rating ~1900', 'University Calculus, Linear Algebra & Stats'),
    ('Olympiad', 'Rating ~2500+', 'Contest Math & Proof-Level Analysis'),
  ];

  @override
  void dispose() {
    _answerController.dispose();
    super.dispose();
  }

  Future<void> _startDiagnostic() async {
    setState(() {
      _loading = true;
      _error = null;
      _latestStep = null;
    });
    try {
      final started = await ref.read(apiClientProvider).startPlacement(maxSteps: 10);
      setState(() {
        _session = started;
        _answerController.clear();
      });
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _submitDiagnostic(String action) async {
    final sess = _session;
    if (sess == null) return;
    if (action == 'submit' && _answerController.text.trim().isEmpty) return;

    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final step = await ref.read(apiClientProvider).submitPlacementAnswer(
            sess.sessionId,
            action: action,
            answer: action == 'submit' ? _answerController.text.trim() : null,
          );
      setState(() {
        _latestStep = step;
        _answerController.clear();
      });
      if (step.completed) {
        await ref.read(profileProvider.notifier).refreshProfile();
        ref.invalidate(topicsProvider);
        ref.invalidate(qotdProvider);
        ref.invalidate(dueReviewsProvider);
        if (mounted && Navigator.of(context).canPop()) {
          Navigator.of(context).popUntil((route) => route.isFirst);
        }
      }
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _selectManualTier(String tierName) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await ref.read(profileProvider.notifier).startManual(tier: tierName);
      ref.invalidate(dueReviewsProvider);
      if (mounted && Navigator.of(context).canPop()) {
        Navigator.of(context).popUntil((route) => route.isFirst);
      }
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final activeQuestion = _latestStep != null ? _latestStep!.question : _session?.question;
    final currentStep = _latestStep?.step ?? _session?.step ?? 1;
    final maxSteps = _latestStep?.maxSteps ?? _session?.maxSteps ?? 10;
    final currentTier = _latestStep?.tierStatus ?? _session?.tierStatus;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Math App — Find Your Level'),
        actions: [
          IconButton(
            tooltip: 'Settings & Server URL',
            icon: const Icon(Icons.settings_outlined),
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const SettingsScreen()),
              );
            },
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              if (_error != null)
                Card(
                  color: theme.colorScheme.errorContainer,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(_error!, style: TextStyle(color: theme.colorScheme.onErrorContainer)),
                  ),
                ),
              if (_session == null) ...[
                Text(
                  'Welcome! Let’s calibrate your starting point.',
                  style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 8),
                Text(
                  'Take a short adaptive diagnostic so the app gauges your current level automatically, or choose a starting tier below.',
                  style: theme.textTheme.bodyLarge,
                ),
                const SizedBox(height: 20),
                Card(
                  elevation: 1,
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(Icons.auto_graph, color: theme.colorScheme.primary),
                            const SizedBox(width: 10),
                            Text(
                              'Adaptive Placement Quiz',
                              style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w600),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          '10 adaptive questions that adjust upward or downward based on your answers. Includes an "I haven\'t learned this yet" skip button.',
                        ),
                        const SizedBox(height: 16),
                        FilledButton.icon(
                          onPressed: _loading ? null : _startDiagnostic,
                          icon: const Icon(Icons.play_arrow),
                          label: Text(_loading ? 'Starting...' : 'Gauge My Level'),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 24),
                Text(
                  'Or Select a Starting Tier Directly',
                  style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 10),
                ..._tiers.map((tier) {
                  return Card(
                    margin: const EdgeInsets.only(bottom: 10),
                    child: ListTile(
                      title: Text(
                        '${tier.$1}  (${tier.$2})',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                      subtitle: Text(tier.$3),
                      trailing: const Icon(Icons.arrow_forward_ios, size: 16),
                      onTap: _loading ? null : () => _selectManualTier(tier.$1),
                    ),
                  );
                }),
              ] else if (_latestStep?.completed == true) ...[
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(Icons.check_circle, size: 44, color: Colors.green),
                        const SizedBox(height: 12),
                        Text(
                          'Placement Complete!',
                          style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Estimated Level: ${currentTier?.subLevel ?? ''} (Rating ${currentTier?.rating.toStringAsFixed(0) ?? ''})',
                          style: theme.textTheme.titleMedium,
                        ),
                        Text('Academic Equivalent: ${currentTier?.academicEquivalent ?? ''}'),
                      ],
                    ),
                  ),
                ),
              ] else if (activeQuestion != null) ...[
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Diagnostic Question $currentStep of $maxSteps',
                      style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
                    ),
                    if (currentTier != null)
                      Chip(label: Text('Est: ${currentTier.subLevel}')),
                  ],
                ),
                const SizedBox(height: 8),
                LinearProgressIndicator(value: currentStep / maxSteps),
                if (_latestStep?.lastFeedback != null) ...[
                  const SizedBox(height: 12),
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: (_latestStep!.lastIsCorrect == true ? Colors.green : Colors.orange)
                          .withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text('Previous: ${_latestStep!.lastFeedback!}'),
                  ),
                ],
                const SizedBox(height: 16),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${activeQuestion.tier} • ${activeQuestion.topicTitle}',
                          style: theme.textTheme.labelLarge?.copyWith(color: theme.colorScheme.primary),
                        ),
                        const SizedBox(height: 14),
                        MathLatexView(latex: activeQuestion.promptLatex, fontSize: 21),
                        const SizedBox(height: 18),
                        MathInputField(
                          controller: _answerController,
                          enabled: !_loading,
                          onSubmit: () => _submitDiagnostic('submit'),
                        ),
                        const SizedBox(height: 16),
                        Wrap(
                          spacing: 12,
                          runSpacing: 8,
                          children: [
                            FilledButton(
                              onPressed: _loading ? null : () => _submitDiagnostic('submit'),
                              child: Text(_loading ? 'Checking...' : 'Submit Answer'),
                            ),
                            OutlinedButton(
                              onPressed: _loading ? null : () => _submitDiagnostic('idk'),
                              child: const Text("I haven't learned this yet"),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
