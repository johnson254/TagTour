import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/assignment.dart';
import '../models/checkpoint.dart';
import '../services/api_service.dart';
import '../services/notification_service.dart';
import '../main.dart'; // apiServiceProvider

final tourProvider = StateNotifierProvider.family<TourNotifier, AsyncValue<Assignment>, int>((ref, guardId) {
  final api = ref.read(apiServiceProvider);
  return TourNotifier(api, guardId);
});

class TourNotifier extends StateNotifier<AsyncValue<Assignment>> {
  final ApiService _api;
  final int _guardId;

  TourNotifier(this._api, this._guardId) : super(const AsyncValue.loading()) {
    fetchTour();
  }

  Future<void> fetchTour() async {
    state = const AsyncValue.loading();
    try {
      final now = DateTime.now();
      final dateStr = "\${now.year}-\${now.month.toString().padLeft(2, '0')}-\${now.day.toString().padLeft(2, '0')}";
      final assignment = await _api.getRoute(_guardId, dateStr);
      state = AsyncValue.data(assignment);
      _checkNotifications(assignment);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  void _checkNotifications(Assignment assignment) {
    bool hasMissed = false;
    Checkpoint? nextPending;
    
    for (var cp in assignment.checkpoints) {
      if (cp.status == 'missed') {
        hasMissed = true;
      }
      if (cp.status == 'pending' && nextPending == null) {
        nextPending = cp;
      }
    }

    if (hasMissed) {
      NotificationService().showNotification(
        id: 1,
        title: 'Missed Tour Checkpoint!',
        body: 'You have missed one or more checkpoints. Please check your route.',
      );
    }

    if (nextPending != null) {
      String timeStr = nextPending.timeWindow != null ? " at \${nextPending.timeWindow}" : "";
      NotificationService().showNotification(
        id: 2,
        title: 'Upcoming Checkpoint',
        body: 'Next checkpoint: \${nextPending.name}\$timeStr',
      );
    }
  }
}
