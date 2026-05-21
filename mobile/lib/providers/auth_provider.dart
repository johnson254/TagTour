import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

final authProvider = StateNotifierProvider<AuthNotifier, int?>((ref) {
  return AuthNotifier();
});

class AuthNotifier extends StateNotifier<int?> {
  AuthNotifier() : super(null) {
    _loadGuardId();
  }

  Future<void> _loadGuardId() async {
    final prefs = await SharedPreferences.getInstance();
    final guardId = prefs.getInt('guard_id');
    state = guardId;
  }

  Future<void> login(int guardId) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setInt('guard_id', guardId);
    state = guardId;
  }

  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('guard_id');
    state = null;
  }
}
