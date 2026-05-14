import 'package:shared_preferences/shared_preferences.dart';

const String kDefaultApiBaseUrl = 'http://10.0.2.2:8000';

class AppConfig {
  static Future<void> init() async {
    _prefs = await SharedPreferences.getInstance();
  }

  static SharedPreferences? _prefs;

  static String get baseUrl {
    final prefs = _prefs;
    if (prefs == null) return kDefaultApiBaseUrl;
    return prefs.getString('api_base_url') ?? kDefaultApiBaseUrl;
  }

  static Future<void> setBaseUrl(String url) async {
    final prefs = _prefs;
    if (prefs == null) return;
    await prefs.setString('api_base_url', url);
  }

  static Future<void> resetBaseUrl() async {
    final prefs = _prefs;
    if (prefs == null) return;
    await prefs.remove('api_base_url');
  }
}