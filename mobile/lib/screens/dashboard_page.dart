import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../providers/auth_provider.dart';
import '../providers/tour_provider.dart';
import '../main.dart'; // SettingsPage

class DashboardPage extends ConsumerWidget {
  final int guardId;

  const DashboardPage({super.key, required this.guardId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final tourAsyncValue = ref.watch(tourProvider(guardId));

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Tour'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const SettingsPage()),
              );
            },
          ),
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () {
              ref.read(authProvider.notifier).logout();
            },
          ),
        ],
      ),
      body: tourAsyncValue.when(
        data: (assignment) {
          return RefreshIndicator(
            onRefresh: () async {
              await ref.read(tourProvider(guardId).notifier).fetchTour();
            },
            child: ListView.builder(
              itemCount: assignment.checkpoints.length,
              itemBuilder: (context, index) {
                final cp = assignment.checkpoints[index];
                IconData icon;
                Color color;
                
                switch (cp.status) {
                  case 'done':
                    icon = Icons.check_circle;
                    color = Colors.green;
                    break;
                  case 'missed':
                    icon = Icons.cancel;
                    color = Colors.red;
                    break;
                  default: // pending
                    icon = Icons.radio_button_unchecked;
                    color = Colors.grey;
                }

                return ListTile(
                  leading: Icon(icon, color: color, size: 32),
                  title: Text(cp.name, style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('Status: \${cp.status}\\nExpected: \${cp.timeWindow ?? "Anytime"}'),
                  isThreeLine: true,
                );
              },
            ),
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, stackTrace) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text('Error: \$error', textAlign: TextAlign.center, style: const TextStyle(color: Colors.red)),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () {
                  ref.read(tourProvider(guardId).notifier).fetchTour();
                },
                child: const Text('Retry'),
              )
            ],
          ),
        ),
      ),
    );
  }
}
