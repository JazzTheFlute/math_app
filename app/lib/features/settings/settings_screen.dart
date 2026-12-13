import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api_client.dart';
import '../../core/state.dart';
import '../onboarding/onboarding_screen.dart';

class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends ConsumerState<SettingsScreen> {
  late TextEditingController _urlController;
  late TextEditingController _codeController;
  final TextEditingController _nameController = TextEditingController();
  bool _testingConnection = false;
  String? _connectionStatus;
  bool _saving = false;
  bool _initializedName = false;

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(text: ref.read(serverUrlProvider));
    _codeController = TextEditingController(text: ref.read(accessCodeProvider));
  }

  @override
  void dispose() {
    _urlController.dispose();
    _codeController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  Future<void> _saveAndTestUrl() async {
    final url = MathApiClient.normalizeServerUrl(_urlController.text);
    final code = _codeController.text.trim();
    if (url.isEmpty) return;
    _urlController.text = url;
    setState(() {
      _testingConnection = true;
      _connectionStatus = null;
    });
    await ref.read(accessCodeProvider.notifier).setCode(code);
    await ref.read(serverUrlProvider.notifier).setUrl(url);
    try {
      final client = MathApiClient(baseUrl: url, accessCode: code);
      final ok = await client.checkHealth();
      if (!ok) {
        setState(() => _connectionStatus = 'Server responded unexpectedly');
        return;
      }
      await client.fetchProfile();
      setState(() => _connectionStatus = 'Connected to $url');
      ref.invalidate(profileProvider);
      ref.invalidate(topicsProvider);
      ref.invalidate(qotdProvider);
      ref.invalidate(dueReviewsProvider);
    } on ApiException catch (err) {
      if (err.statusCode == 401) {
        setState(() => _connectionStatus = 'Connected to server, but Access Code is missing or incorrect.');
      } else {
        setState(() => _connectionStatus = 'Connection failed: $err');
      }
    } catch (err) {
      setState(() => _connectionStatus = 'Connection failed: $err');
    } finally {
      if (mounted) setState(() => _testingConnection = false);
    }
  }

  Future<void> _updateStreakMode(String mode) async {
    setState(() => _saving = true);
    try {
      await ref.read(profileProvider.notifier).updateSettings(streakResetMode: mode);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _saveName() async {
    final name = _nameController.text.trim();
    if (name.isEmpty) return;
    setState(() => _saving = true);
    try {
      await ref.read(profileProvider.notifier).updateSettings(displayName: name);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Display name saved')));
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final profileAsync = ref.watch(profileProvider);
    final profile = profileAsync.asData?.value;
    if (profile != null && !_initializedName) {
      _nameController.text = profile.displayName;
      _initializedName = true;
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 720),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Backend Server & Access Code', style: Theme.of(context).textTheme.titleMedium),
                      const SizedBox(height: 6),
                      const Text(
                        'Enter your cloud URL (https://your-app.onrender.com) and personal access code, or your desktop/Tailscale IP.',
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _urlController,
                        keyboardType: TextInputType.url,
                        decoration: const InputDecoration(
                          labelText: 'FastAPI Server URL',
                          hintText: 'https://your-app.onrender.com',
                          border: OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _codeController,
                        obscureText: true,
                        decoration: const InputDecoration(
                          labelText: 'Personal Access Code (if set)',
                          hintText: 'Leave blank for local PC without code',
                          border: OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          ActionChip(
                            label: const Text('Localhost (127.0.0.1:8000)'),
                            onPressed: () => _urlController.text = 'http://127.0.0.1:8000',
                          ),
                          ActionChip(
                            label: const Text('Android Emulator (10.0.2.2:8000)'),
                            onPressed: () => _urlController.text = 'http://10.0.2.2:8000',
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      FilledButton.icon(
                        onPressed: _testingConnection ? null : _saveAndTestUrl,
                        icon: const Icon(Icons.sync),
                        label: Text(_testingConnection ? 'Testing (up to 60s if waking)...' : 'Save & Test Connection'),
                      ),
                      if (_connectionStatus != null) ...[
                        const SizedBox(height: 8),
                        Text(_connectionStatus!),
                      ],
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              if (profile != null) ...[
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Wrong-Answer Streak Behavior', style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: 6),
                        const Text(
                          'Choose whether missing a question steps your topic streak back by 1 (Soft, default) or resets it to 0 (Strict).',
                        ),
                        const SizedBox(height: 12),
                        SegmentedButton<String>(
                          segments: const [
                            ButtonSegment(
                              value: 'soft',
                              label: Text('Soft Step-Back (-1)'),
                              icon: Icon(Icons.trending_down),
                            ),
                            ButtonSegment(
                              value: 'strict',
                              label: Text('Strict Reset (0)'),
                              icon: Icon(Icons.restart_alt),
                            ),
                          ],
                          selected: {profile.streakResetMode},
                          onSelectionChanged: _saving
                              ? null
                              : (selection) => _updateStreakMode(selection.first),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Learner Profile', style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: TextField(
                                controller: _nameController,
                                decoration: const InputDecoration(
                                  labelText: 'Display Name',
                                  border: OutlineInputBorder(),
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            FilledButton(
                              onPressed: _saving ? null : _saveName,
                              child: const Text('Save'),
                            ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        Wrap(
                          spacing: 12,
                          runSpacing: 8,
                          children: [
                            OutlinedButton.icon(
                              onPressed: () {
                                Navigator.of(context).push(
                                  MaterialPageRoute<void>(builder: (_) => const OnboardingScreen()),
                                );
                              },
                              icon: const Icon(Icons.tune),
                              label: const Text('Re-run Diagnostic or Switch Starting Tier'),
                            ),
                            OutlinedButton.icon(
                              onPressed: _saving
                                  ? null
                                  : () async {
                                      setState(() => _saving = true);
                                      try {
                                        final res = await ref.read(apiClientProvider).backupToDrive();
                                        if (context.mounted) {
                                          ScaffoldMessenger.of(context).showSnackBar(
                                            SnackBar(content: Text(res.message)),
                                          );
                                        }
                                      } catch (err) {
                                        if (context.mounted) {
                                          ScaffoldMessenger.of(context).showSnackBar(
                                            SnackBar(content: Text('Backup failed: $err')),
                                          );
                                        }
                                      } finally {
                                        if (mounted) setState(() => _saving = false);
                                      }
                                    },
                              icon: const Icon(Icons.cloud_upload_outlined),
                              label: const Text('Backup Progress to Drive'),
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
