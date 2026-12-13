import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/models.dart';
import '../../core/state.dart';
import '../explainer/explainer_screen.dart';
import '../practice/quiz_screen.dart';
import '../settings/settings_screen.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key, required this.profile});

  final Profile profile;

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  int _tabIndex = 0;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.of(context).size.width;
    final useRail = width >= 840;

    final body = switch (_tabIndex) {
      0 => _DashboardTab(profile: widget.profile),
      1 => _CurriculumTab(profile: widget.profile),
      _ => const SettingsScreen(),
    };

    if (useRail) {
      return Scaffold(
        body: Row(
          children: [
            NavigationRail(
              selectedIndex: _tabIndex,
              onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
              labelType: NavigationRailLabelType.all,
              destinations: const [
                NavigationRailDestination(
                  icon: Icon(Icons.dashboard_outlined),
                  selectedIcon: Icon(Icons.dashboard),
                  label: Text('Dashboard'),
                ),
                NavigationRailDestination(
                  icon: Icon(Icons.account_tree_outlined),
                  selectedIcon: Icon(Icons.account_tree),
                  label: Text('Topics'),
                ),
                NavigationRailDestination(
                  icon: Icon(Icons.settings_outlined),
                  selectedIcon: Icon(Icons.settings),
                  label: Text('Settings'),
                ),
              ],
            ),
            const VerticalDivider(width: 1),
            Expanded(child: body),
          ],
        ),
      );
    }

    return Scaffold(
      body: body,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Dashboard'),
          NavigationDestination(icon: Icon(Icons.account_tree_outlined), label: 'Topics'),
          NavigationDestination(icon: Icon(Icons.settings_outlined), label: 'Settings'),
        ],
      ),
    );
  }
}

class _DashboardTab extends ConsumerWidget {
  const _DashboardTab({required this.profile});

  final Profile profile;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final topicsAsync = ref.watch(topicsProvider);
    final qotdAsync = ref.watch(qotdProvider);
    final dueReviewsAsync = ref.watch(dueReviewsProvider);
    final tier = profile.tierStatus;

    TopicProgressModel? activeTopic;
    final topics = topicsAsync.asData?.value ?? const <TopicProgressModel>[];
    for (final t in topics) {
      if (t.topicId == profile.activeTopicId) {
        activeTopic = t;
        break;
      }
    }

    return Scaffold(
      appBar: AppBar(
        title: Text('Hi, ${profile.displayName}'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Chip(
              avatar: const Icon(Icons.local_fire_department, color: Colors.deepOrange, size: 18),
              label: Text('${profile.dailyStreak}d QotD'),
            ),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 900),
          child: RefreshIndicator(
            onRefresh: () async {
              await ref.read(profileProvider.notifier).refreshProfile();
              await ref.read(topicsProvider.notifier).refresh();
              await ref.read(qotdProvider.notifier).refresh();
              await ref.read(dueReviewsProvider.notifier).refresh();
            },
            child: ListView(
              padding: const EdgeInsets.all(20),
              children: [
                Card(
                  color: theme.colorScheme.primaryContainer.withValues(alpha: 0.45),
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              tier.subLevel,
                              style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
                            ),
                            Chip(label: Text('Rating ${tier.rating.toStringAsFixed(0)}')),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Academic Standard Equivalent: ${tier.academicEquivalent}',
                          style: theme.textTheme.titleSmall,
                        ),
                        const SizedBox(height: 12),
                        LinearProgressIndicator(
                          value: tier.progressInTier,
                          minHeight: 8,
                          borderRadius: BorderRadius.circular(4),
                        ),
                        if (tier.nextTier != null) ...[
                          const SizedBox(height: 6),
                          Text(
                            'Next milestone: ${tier.nextTier} (${tier.nextTierRating?.toStringAsFixed(0) ?? ''})',
                            style: theme.textTheme.bodySmall,
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                qotdAsync.when(
                  loading: () => const Card(child: Padding(padding: EdgeInsets.all(20), child: LinearProgressIndicator())),
                  error: (err, _) => Card(child: Padding(padding: EdgeInsets.all(16), child: Text('QotD unavailable: $err'))),
                  data: (qotd) => Card(
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  const Icon(Icons.today, color: Colors.indigo),
                                  const SizedBox(width: 8),
                                  Text(
                                    'Question of the Day (${qotd.quizDate})',
                                    style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
                                  ),
                                ],
                              ),
                              Chip(
                                label: Text(
                                  qotd.completed
                                      ? (qotd.isCorrect == true ? 'Solved' : 'Attempted')
                                      : 'Ready',
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Topic: ${qotd.question.topicTitle} • Counts toward topic mastery & daily streak',
                          ),
                          const SizedBox(height: 12),
                          FilledButton.icon(
                            onPressed: () {
                              Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => const QuizScreen(isQotd: true),
                                ),
                              );
                            },
                            icon: Icon(qotd.completed ? Icons.visibility : Icons.quiz),
                            label: Text(qotd.completed ? "Review Today's Quiz" : "Solve Today's Quiz"),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                if (dueReviewsAsync.asData?.value.isNotEmpty ?? false) ...[
                  Card(
                    color: Colors.teal.withValues(alpha: 0.08),
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  const Icon(Icons.history_edu, color: Colors.teal),
                                  const SizedBox(width: 8),
                                  Text(
                                    'Spaced Repetition Review',
                                    style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
                                  ),
                                ],
                              ),
                              Chip(label: Text('${dueReviewsAsync.asData!.value.length} due')),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(
                            'Next up: ${dueReviewsAsync.asData!.value.first.title} (does not break your active topic streak)',
                          ),
                          const SizedBox(height: 12),
                          FilledButton.tonalIcon(
                            onPressed: () {
                              Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => const QuizScreen(isQotd: false, isReview: true),
                                ),
                              );
                            },
                            icon: const Icon(Icons.replay),
                            label: const Text('Start Quick Review'),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                ],
                if (activeTopic != null)
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Current Focus • ${activeTopic.branch.toUpperCase()} (d=${activeTopic.difficultyWeight})',
                            style: theme.textTheme.labelLarge?.copyWith(color: theme.colorScheme.primary),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            activeTopic.title,
                            style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                          ),
                          const SizedBox(height: 10),
                          Text(
                            'Mastery Streak: ${activeTopic.streak} / ${activeTopic.streakTarget} consecutive correct',
                            style: theme.textTheme.bodyMedium,
                          ),
                          const SizedBox(height: 8),
                          LinearProgressIndicator(
                            value: activeTopic.streakTarget > 0
                                ? (activeTopic.streak / activeTopic.streakTarget).clamp(0.0, 1.0)
                                : 0.0,
                            minHeight: 8,
                            borderRadius: BorderRadius.circular(4),
                          ),
                          const SizedBox(height: 16),
                          Wrap(
                            spacing: 12,
                            runSpacing: 8,
                            children: [
                              FilledButton.icon(
                                onPressed: () {
                                  Navigator.of(context).push(
                                    MaterialPageRoute<void>(
                                      builder: (_) => const QuizScreen(isQotd: false),
                                    ),
                                  );
                                },
                                icon: const Icon(Icons.play_arrow),
                                label: const Text('Practice Endless Mode'),
                              ),
                              OutlinedButton.icon(
                                onPressed: () {
                                  Navigator.of(context).push(
                                    MaterialPageRoute<void>(
                                      builder: (_) => ExplainerScreen(topicId: activeTopic!.topicId),
                                    ),
                                  );
                                },
                                icon: const Icon(Icons.menu_book),
                                label: const Text('Concept Deep-Dive'),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _CurriculumTab extends ConsumerStatefulWidget {
  const _CurriculumTab({required this.profile});

  final Profile profile;

  @override
  ConsumerState<_CurriculumTab> createState() => _CurriculumTabState();
}

class _CurriculumTabState extends ConsumerState<_CurriculumTab> {
  bool _treeView = true;

  static const _tierOrder = [
    'Foundations',
    'Intermediate',
    'Advanced',
    'Undergraduate',
    'Olympiad',
  ];

  @override
  Widget build(BuildContext context) {
    final topicsAsync = ref.watch(topicsProvider);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Curriculum & Skill Tree'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: SegmentedButton<bool>(
              segments: const [
                ButtonSegment(value: true, label: Text('Tree'), icon: Icon(Icons.account_tree)),
                ButtonSegment(value: false, label: Text('List'), icon: Icon(Icons.list)),
              ],
              selected: {_treeView},
              onSelectionChanged: (sel) => setState(() => _treeView = sel.first),
            ),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 960),
          child: topicsAsync.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (err, _) => Center(child: Text('Error loading topics: $err')),
            data: (topics) {
              if (!_treeView) {
                return ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: topics.length,
                  itemBuilder: (context, index) => _buildTopicTile(context, topics[index]),
                );
              }
              final titleById = {for (final t in topics) t.topicId: t.title};
              return ListView(
                padding: const EdgeInsets.all(16),
                children: _tierOrder.map((tierName) {
                  final tierTopics = topics.where((t) => t.tier == tierName).toList();
                  if (tierTopics.isEmpty) return const SizedBox.shrink();
                  final clearedCount = tierTopics.where((t) => t.mastered || t.placedCleared).length;
                  return Card(
                    margin: const EdgeInsets.only(bottom: 16),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                tierName,
                                style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                              ),
                              Chip(label: Text('$clearedCount / ${tierTopics.length} cleared')),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Wrap(
                            spacing: 12,
                            runSpacing: 12,
                            children: tierTopics.map((t) => _buildSkillNode(context, t, titleById)).toList(),
                          ),
                        ],
                      ),
                    ),
                  );
                }).toList(),
              );
            },
          ),
        ),
      ),
    );
  }

  Widget _buildSkillNode(BuildContext context, TopicProgressModel t, Map<String, String> titleById) {
    final theme = Theme.of(context);
    final isActive = t.topicId == widget.profile.activeTopicId;
    final Color borderColor = t.mastered
        ? Colors.green
        : (isActive
            ? theme.colorScheme.primary
            : (t.placedCleared
                ? Colors.teal
                : (t.unlocked ? theme.colorScheme.outline : theme.colorScheme.outlineVariant)));
    final prereqText = t.prerequisites.isEmpty
        ? 'Prereqs: None (Entry)'
        : 'Prereqs: ${t.prerequisites.map((id) => titleById[id] ?? id).join(", ")}';

    return Container(
      width: 265,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: borderColor, width: isActive ? 2.2 : 1.2),
        color: isActive
            ? theme.colorScheme.primaryContainer.withValues(alpha: 0.35)
            : (t.mastered ? Colors.green.withValues(alpha: 0.06) : null),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                t.mastered
                    ? Icons.check_circle
                    : (t.unlocked ? Icons.school : Icons.lock_outline),
                size: 18,
                color: borderColor,
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  '${t.branch.toUpperCase()} • d=${t.difficultyWeight}',
                  style: theme.textTheme.labelSmall?.copyWith(color: borderColor),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(t.title, style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600)),
          const SizedBox(height: 6),
          LinearProgressIndicator(
            value: t.streakTarget > 0 ? (t.streak / t.streakTarget).clamp(0.0, 1.0) : 0.0,
            minHeight: 5,
            borderRadius: BorderRadius.circular(3),
          ),
          const SizedBox(height: 4),
          Text(
            t.mastered
                ? 'Mastered'
                : (t.placedCleared ? 'Placed Cleared' : 'Streak ${t.streak}/${t.streakTarget}'),
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: 4),
          Text(
            prereqText,
            style: theme.textTheme.labelSmall?.copyWith(color: theme.colorScheme.onSurfaceVariant),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
          ),
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.end,
            children: [
              IconButton(
                tooltip: 'Concept Deep-Dive',
                icon: const Icon(Icons.menu_book_outlined, size: 18),
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => ExplainerScreen(topicId: t.topicId),
                    ),
                  );
                },
              ),
              if (t.unlocked)
                TextButton(
                  onPressed: () async {
                    await ref.read(profileProvider.notifier).selectTopic(t.topicId);
                    if (context.mounted) {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => const QuizScreen(isQotd: false),
                        ),
                      );
                    }
                  },
                  child: Text(isActive ? 'Practice' : 'Focus'),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildTopicTile(BuildContext context, TopicProgressModel t) {
    final isActive = t.topicId == widget.profile.activeTopicId;
    final statusLabel = t.mastered
        ? 'Mastered'
        : (t.placedCleared
            ? 'Cleared'
            : (isActive ? 'Active' : (t.unlocked ? 'Unlocked' : 'Locked')));
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: CircleAvatar(
          child: Icon(
            t.mastered
                ? Icons.check
                : (t.unlocked ? Icons.school_outlined : Icons.lock_outline),
          ),
        ),
        title: Text(
          t.title,
          style: const TextStyle(fontWeight: FontWeight.w600),
        ),
        subtitle: Text(
          '${t.tier} • ${t.branch} • d=${t.difficultyWeight} • Streak ${t.streak}/${t.streakTarget} • $statusLabel',
        ),
        trailing: Wrap(
          spacing: 6,
          children: [
            IconButton(
              tooltip: 'Concept Deep-Dive',
              icon: const Icon(Icons.menu_book_outlined),
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => ExplainerScreen(topicId: t.topicId),
                  ),
                );
              },
            ),
            if (t.unlocked)
              TextButton(
                onPressed: () async {
                  await ref.read(profileProvider.notifier).selectTopic(t.topicId);
                  if (context.mounted) {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const QuizScreen(isQotd: false),
                      ),
                    );
                  }
                },
                child: Text(isActive ? 'Continue' : 'Focus'),
              ),
          ],
        ),
      ),
    );
  }
}
