import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'core/api_client.dart';
import 'core/state.dart';
import 'features/home/home_screen.dart';
import 'features/onboarding/onboarding_screen.dart';
import 'features/settings/settings_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  String? savedUrl;
  String? savedCode;
  try {
    final prefs = await SharedPreferences.getInstance();
    savedUrl = prefs.getString('math_app_server_url');
    savedCode = prefs.getString('math_app_access_code');
  } catch (_) {}

  runApp(
    ProviderScope(
      overrides: [
        initialServerUrlProvider.overrideWithValue(savedUrl),
        initialAccessCodeProvider.overrideWithValue(savedCode),
      ],
      child: const MathAppRoot(),
    ),
  );
}

class MathAppRoot extends ConsumerWidget {
  const MathAppRoot({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final serverUrl = ref.watch(serverUrlProvider);

    return MaterialApp(
      title: 'Math App',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: serverUrl.isEmpty
          ? const _ServerSetupScreen()
          : _ConnectedHomeGate(serverUrl: serverUrl),
    );
  }
}

class _ConnectedHomeGate extends ConsumerWidget {
  const _ConnectedHomeGate({required this.serverUrl});

  final String serverUrl;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profileAsync = ref.watch(profileProvider);

    return profileAsync.when(
      loading: () => Scaffold(
        appBar: AppBar(title: const Text('Math App')),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const CircularProgressIndicator(),
                const SizedBox(height: 16),
                Text(
                  'Connecting to $serverUrl...',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 8),
                Text(
                  'If your free cloud server was asleep, waking it up may take 30–60 seconds.',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const SettingsScreen()),
                    );
                  },
                  icon: const Icon(Icons.settings),
                  label: const Text('Change Server / Access Code'),
                ),
              ],
            ),
          ),
        ),
      ),
      error: (err, _) => _ConnectionErrorScreen(
        serverUrl: serverUrl,
        error: err.toString(),
        isAuthError: err is ApiException && err.statusCode == 401,
        onRetry: () => ref.read(profileProvider.notifier).refreshProfile(),
      ),
      data: (profile) => profile.isOnboarded
          ? HomeScreen(profile: profile)
          : const OnboardingScreen(),
    );
  }
}

class _ServerSetupScreen extends ConsumerStatefulWidget {
  const _ServerSetupScreen();

  @override
  ConsumerState<_ServerSetupScreen> createState() => _ServerSetupScreenState();
}

class _ServerSetupScreenState extends ConsumerState<_ServerSetupScreen> {
  final _urlController = TextEditingController();
  final _codeController = TextEditingController();
  bool _testing = false;
  String? _error;

  @override
  void dispose() {
    _urlController.dispose();
    _codeController.dispose();
    super.dispose();
  }

  Future<void> _connect([String? overrideUrl]) async {
    final raw = MathApiClient.normalizeServerUrl(overrideUrl ?? _urlController.text);
    final code = _codeController.text.trim();
    if (raw.isEmpty) {
      setState(() => _error = 'Please enter your Server URL first.');
      return;
    }
    setState(() {
      _testing = true;
      _error = null;
    });
    try {
      final client = MathApiClient(baseUrl: raw, accessCode: code);
      final ok = await client.checkHealth();
      if (!ok) {
        setState(() => _error = 'Server at $raw did not return status ok.');
        return;
      }
      await client.fetchProfile();
      await ref.read(accessCodeProvider.notifier).setCode(code);
      await ref.read(serverUrlProvider.notifier).setUrl(raw);
      ref.invalidate(profileProvider);
    } on ApiException catch (err) {
      if (err.statusCode == 401) {
        setState(() => _error = 'This server requires your Personal Access Code (or the code entered was wrong).');
      } else {
        setState(() => _error = err.toString());
      }
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Connect to Math App Server')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 480),
          child: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              const Icon(Icons.cloud_done_outlined, size: 52, color: Colors.indigo),
              const SizedBox(height: 16),
              Text(
                'Enter Your Math App Server',
                style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              Text(
                'Paste your cloud web address (e.g. https://your-app.onrender.com) and personal access code, or use a local PC address (e.g. http://192.168.1.50:8000).',
                style: theme.textTheme.bodyMedium,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              TextField(
                controller: _urlController,
                keyboardType: TextInputType.url,
                onSubmitted: (_) => _connect(),
                decoration: const InputDecoration(
                  labelText: 'Server URL',
                  hintText: 'https://your-app.onrender.com',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _codeController,
                obscureText: true,
                onSubmitted: (_) => _connect(),
                decoration: const InputDecoration(
                  labelText: 'Personal Access Code (if set)',
                  hintText: 'Required for public cloud servers',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  ActionChip(
                    label: const Text('Emulator (10.0.2.2:8000)'),
                    onPressed: _testing ? null : () => _connect('http://10.0.2.2:8000'),
                  ),
                ],
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: theme.colorScheme.errorContainer,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(_error!, style: TextStyle(color: theme.colorScheme.onErrorContainer)),
                ),
              ],
              const SizedBox(height: 18),
              FilledButton.icon(
                onPressed: _testing ? null : () => _connect(),
                icon: const Icon(Icons.link),
                label: Text(_testing ? 'Connecting (up to 60s if waking up)...' : 'Connect'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ConnectionErrorScreen extends StatelessWidget {
  const _ConnectionErrorScreen({
    required this.serverUrl,
    required this.error,
    required this.isAuthError,
    required this.onRetry,
  });

  final String serverUrl;
  final String error;
  final bool isAuthError;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Math App')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 520),
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(isAuthError ? Icons.lock_outline : Icons.cloud_off, size: 56, color: Colors.indigo),
                const SizedBox(height: 16),
                Text(
                  isAuthError
                      ? 'Personal Access Code Required'
                      : 'Cannot reach backend at $serverUrl',
                  style: Theme.of(context).textTheme.titleLarge,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 8),
                Text(
                  error,
                  style: Theme.of(context).textTheme.bodySmall,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 20),
                Wrap(
                  spacing: 12,
                  runSpacing: 8,
                  children: [
                    FilledButton.icon(
                      onPressed: onRetry,
                      icon: const Icon(Icons.refresh),
                      label: const Text('Retry'),
                    ),
                    OutlinedButton.icon(
                      onPressed: () {
                        Navigator.of(context).push(
                          MaterialPageRoute<void>(builder: (_) => const SettingsScreen()),
                        );
                      },
                      icon: const Icon(Icons.settings),
                      label: Text(isAuthError ? 'Enter Access Code' : 'Configure Server URL'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
