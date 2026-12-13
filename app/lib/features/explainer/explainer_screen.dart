import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/models.dart';
import '../../core/state.dart';
import '../../widgets/math_renderer.dart';

class ExplainerScreen extends StatelessWidget {
  const ExplainerScreen({super.key, required this.topicId});

  final String topicId;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Concept Deep-Dive')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 820),
          child: ConceptDeepDiveBody(topicId: topicId),
        ),
      ),
    );
  }
}

class ConceptDeepDiveBody extends ConsumerStatefulWidget {
  const ConceptDeepDiveBody({super.key, required this.topicId});

  final String topicId;

  @override
  ConsumerState<ConceptDeepDiveBody> createState() => _ConceptDeepDiveBodyState();
}

class _ConceptDeepDiveBodyState extends ConsumerState<ConceptDeepDiveBody> {
  int _revealedSteps = 1;
  final _sandboxController = TextEditingController();
  String _operation = 'simplify';
  SandboxResultModel? _sandboxResult;
  String? _sandboxError;
  bool _runningSandbox = false;

  @override
  void dispose() {
    _sandboxController.dispose();
    super.dispose();
  }

  Future<void> _runSandbox([String? overrideExpr]) async {
    final expr = (overrideExpr ?? _sandboxController.text).trim();
    if (expr.isEmpty) return;
    if (overrideExpr != null) _sandboxController.text = overrideExpr;
    setState(() {
      _runningSandbox = true;
      _sandboxError = null;
    });
    try {
      final res = await ref.read(apiClientProvider).evaluateSandbox(expr, _operation);
      setState(() => _sandboxResult = res);
    } catch (err) {
      setState(() => _sandboxError = err.toString());
    } finally {
      if (mounted) setState(() => _runningSandbox = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final detailAsync = ref.watch(topicDetailProvider(widget.topicId));
    final theme = Theme.of(context);

    return detailAsync.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (err, _) => Center(child: Padding(padding: const EdgeInsets.all(20), child: Text('Failed to load concept guide: $err'))),
      data: (detail) {
        final guide = detail.conceptGuide;
        final totalSteps = guide.workedExampleSteps.length;
        final visibleCount = _revealedSteps.clamp(0, totalSteps);

        return ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              '${guide.tier} • ${guide.branch.toUpperCase()} • d=${guide.difficultyWeight}',
              style: theme.textTheme.labelLarge?.copyWith(color: theme.colorScheme.primary),
            ),
            const SizedBox(height: 6),
            Text(
              guide.title,
              style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 16),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Core Intuition', style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 8),
                    Text(guide.intuition, style: theme.textTheme.bodyLarge),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Key Rules & Formulas', style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 12),
                    ...guide.rulesLatex.map(
                      (rule) => Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: MathLatexView(latex: rule, fontSize: 18),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Worked Example', style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 8),
                    MixedMathText(text: guide.workedExampleProblem),
                    const SizedBox(height: 12),
                    ...List.generate(visibleCount, (idx) {
                      final step = guide.workedExampleSteps[idx];
                      return Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: theme.colorScheme.surfaceContainerHighest.withValues(alpha: 0.4),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('Step ${idx + 1}: ${step.explanation}', style: theme.textTheme.bodyMedium),
                            const SizedBox(height: 6),
                            MathLatexView(latex: step.mathLatex, fontSize: 17),
                          ],
                        ),
                      );
                    }),
                    if (visibleCount < totalSteps)
                      Wrap(
                        spacing: 10,
                        children: [
                          FilledButton.tonal(
                            onPressed: () => setState(() => _revealedSteps = visibleCount + 1),
                            child: const Text('Reveal Next Step'),
                          ),
                          TextButton(
                            onPressed: () => setState(() => _revealedSteps = totalSteps),
                            child: const Text('Show All Steps'),
                          ),
                        ],
                      ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Common Pitfalls', style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 8),
                    ...guide.commonPitfalls.map(
                      (pitfall) => Padding(
                        padding: const EdgeInsets.only(bottom: 6),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Icon(Icons.warning_amber_rounded, size: 18, color: Colors.orange),
                            const SizedBox(width: 8),
                            Expanded(child: Text(pitfall)),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Interactive SymPy Sandbox', style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 6),
                    const Text('Experiment with your own expression or tap an example below.'),
                    const SizedBox(height: 10),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      children: guide.sandboxExamples.map((ex) {
                        return ActionChip(
                          label: Text(ex, style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
                          onPressed: () => _runSandbox(ex),
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 10),
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(value: 'simplify', label: Text('Simplify')),
                        ButtonSegment(value: 'factor', label: Text('Factor')),
                        ButtonSegment(value: 'expand', label: Text('Expand')),
                        ButtonSegment(value: 'evaluate', label: Text('Eval')),
                      ],
                      selected: {_operation},
                      onSelectionChanged: (sel) => setState(() => _operation = sel.first),
                    ),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _sandboxController,
                            onSubmitted: (_) => _runSandbox(),
                            decoration: const InputDecoration(
                              hintText: 'e.g. (x + 2)^2 or sqrt(72)',
                              border: OutlineInputBorder(),
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        FilledButton(
                          onPressed: _runningSandbox ? null : () => _runSandbox(),
                          child: Text(_runningSandbox ? '...' : 'Run'),
                        ),
                      ],
                    ),
                    if (_sandboxError != null) ...[
                      const SizedBox(height: 8),
                      Text(_sandboxError!, style: TextStyle(color: theme.colorScheme.error)),
                    ],
                    if (_sandboxResult != null) ...[
                      const SizedBox(height: 12),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: theme.colorScheme.primaryContainer.withValues(alpha: 0.35),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('Result (${_sandboxResult!.operation}):', style: theme.textTheme.labelMedium),
                            const SizedBox(height: 6),
                            MathLatexView(latex: _sandboxResult!.resultLatex, fontSize: 19),
                            const SizedBox(height: 4),
                            SelectableText(
                              _sandboxResult!.result,
                              style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}
