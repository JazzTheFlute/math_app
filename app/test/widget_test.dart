import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:math_app_client/core/api_client.dart';
import 'package:math_app_client/core/models.dart';
import 'package:math_app_client/core/state.dart';
import 'package:math_app_client/features/home/home_screen.dart';
import 'package:math_app_client/features/onboarding/onboarding_screen.dart';

Profile _sampleProfile({bool isOnboarded = true}) {
  return Profile(
    id: 1,
    displayName: 'Test Learner',
    rating: 750.0,
    tierStatus: const TierStatus(
      tier: 'Intermediate',
      tierIndex: 2,
      subLevel: 'Intermediate 2.2',
      progressInTier: 0.25,
      rating: 750.0,
      academicEquivalent: 'Pre-Algebra, Algebra I & Euclidean Geometry',
      nextTier: 'Advanced',
      nextTierRating: 1200.0,
    ),
    isOnboarded: isOnboarded,
    activeTopicId: 'linear_equations',
    streakResetMode: 'soft',
    dailyStreak: 4,
    lastQotdDate: '2026-12-12',
  );
}

void main() {
  test('MathApiClient parses profile JSON cleanly', () async {
    final mockHttp = MockClient((req) async {
      expect(req.url.path, '/api/v1/profile');
      return http.Response(
        jsonEncode({
          'id': 1,
          'display_name': 'Learner',
          'rating': 200.0,
          'tier_status': {
            'tier': 'Foundations',
            'tier_index': 1,
            'sub_level': 'Foundations 1.3',
            'progress_in_tier': 0.333,
            'rating': 200.0,
            'academic_equivalent': 'Elementary Arithmetic & Number Sense',
            'next_tier': 'Intermediate',
            'next_tier_rating': 600.0,
          },
          'is_onboarded': false,
          'active_topic_id': 'arithmetic_ops',
          'streak_reset_mode': 'soft',
          'daily_streak': 0,
          'last_qotd_date': null,
        }),
        200,
      );
    });
    final client = MathApiClient(baseUrl: 'http://127.0.0.1:8000', client: mockHttp);
    final profile = await client.fetchProfile();
    expect(profile.streakResetMode, 'soft');
    expect(profile.tierStatus.tier, 'Foundations');
  });

  test('MathApiClient normalizes URLs, sends X-Access-Code, and preserves 401 status', () async {
    expect(MathApiClient.normalizeServerUrl('math-app.onrender.com/'), 'https://math-app.onrender.com');
    expect(MathApiClient.normalizeServerUrl('192.168.1.50:8000/'), 'http://192.168.1.50:8000');

    final mockHttp = MockClient((req) async {
      if (req.headers['X-Access-Code'] != 'secret-pin') {
        return http.Response(jsonEncode({'detail': 'Invalid or missing access code'}), 401);
      }
      return http.Response(jsonEncode({'status': 'ok', 'auth_required': true}), 200);
    });

    final goodClient = MathApiClient(
      baseUrl: 'math-app.onrender.com',
      accessCode: 'secret-pin',
      client: mockHttp,
    );
    expect(await goodClient.checkHealth(), true);

    final badClient = MathApiClient(
      baseUrl: 'https://math-app.onrender.com',
      accessCode: 'wrong',
      client: mockHttp,
    );
    await expectLater(
      badClient.checkHealth(),
      throwsA(isA<ApiException>().having((e) => e.statusCode, 'statusCode', 401)),
    );
  });

  testWidgets('OnboardingScreen shows diagnostic and tier options', (tester) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: MaterialApp(home: OnboardingScreen()),
      ),
    );
    expect(find.text('Gauge My Level'), findsOneWidget);
    expect(find.textContaining('Foundations'), findsOneWidget);
    await tester.scrollUntilVisible(find.textContaining('Olympiad'), 200);
    expect(find.textContaining('Olympiad'), findsOneWidget);
  });

  testWidgets('HomeScreen displays tier, academic equivalent, QotD, and active topic', (tester) async {
    final profile = _sampleProfile();
    final mockTopics = [
      const TopicProgressModel(
        topicId: 'linear_equations',
        title: 'Linear Equations',
        branch: 'algebra',
        tier: 'Intermediate',
        difficultyWeight: 3,
        prerequisites: ['fractions_ratios'],
        streak: 2,
        streakTarget: 4,
        mastered: false,
        placedCleared: false,
        unlocked: true,
        attemptsCount: 2,
        correctCount: 2,
      ),
    ];
    const mockQotd = QotdModel(
      quizDate: '2026-12-12',
      completed: false,
      dailyStreak: 4,
      question: QuestionModel(
        topicId: 'linear_equations',
        topicTitle: 'Linear Equations',
        branch: 'algebra',
        tier: 'Intermediate',
        difficultyWeight: 3,
        complexity: 0.5,
        promptText: 'Solve for x: 2x + 3 = 9',
        promptLatex: r'2x + 3 = 9',
        answerType: 'number',
      ),
      solutionSteps: [],
    );

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          topicsProvider.overrideWith(() => _FakeTopicsNotifier(mockTopics)),
          qotdProvider.overrideWith(() => _FakeQotdNotifier(mockQotd)),
          dueReviewsProvider.overrideWith(() => _FakeDueReviewsNotifier()),
        ],
        child: MaterialApp(home: HomeScreen(profile: profile)),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Intermediate 2.2'), findsOneWidget);
    expect(find.textContaining('Pre-Algebra, Algebra I & Euclidean Geometry'), findsOneWidget);
    expect(find.text('Linear Equations'), findsOneWidget);
    expect(find.text('Mastery Streak: 2 / 4 consecutive correct'), findsOneWidget);
    expect(find.text('4d QotD'), findsOneWidget);
  });
}

class _FakeTopicsNotifier extends TopicsNotifier {
  _FakeTopicsNotifier(this._items);
  final List<TopicProgressModel> _items;
  @override
  Future<List<TopicProgressModel>> build() async => _items;
}

class _FakeQotdNotifier extends QotdNotifier {
  _FakeQotdNotifier(this._qotd);
  final QotdModel _qotd;
  @override
  Future<QotdModel> build() async => _qotd;
}

class _FakeDueReviewsNotifier extends DueReviewsNotifier {
  @override
  Future<List<ReviewDueModel>> build() async => const [];
}
