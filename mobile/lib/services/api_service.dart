import 'package:dio/dio.dart';
import '../models/assignment.dart';
import '../models/scan_result.dart';
import '../models/notification_model.dart';
import '../config.dart';

class AppException implements Exception {
  final String code;
  final String message;

  AppException({required this.code, required this.message});

  @override
  String toString() => 'AppException(code: $code, message: $message)';
}

class ApiService {
  late final Dio _dio;

  ApiService() {
    _dio = Dio(BaseOptions(
      baseUrl: AppConfig.baseUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 10),
    ));
  }

  void updateBaseUrl(String url) {
    _dio.options.baseUrl = url;
  }

  Future<Assignment> getRoute(int guardId, String date) async {
    try {
      final response = await _dio.get(
        '/guard/route',
        queryParameters: {'guard_id': guardId, 'date': date},
      );
      return Assignment.fromJson(response.data);
    } on DioException catch (e) {
      _handleDioError(e);
      rethrow;
    }
  }

  Future<ScanResult> postScan({
    required int guardId,
    required String nfcTagId,
    required double lat,
    required double lng,
    required DateTime scannedAt,
  }) async {
    try {
      final response = await _dio.post(
        '/scan',
        data: {
          'guard_id': guardId,
          'nfc_tag_id': nfcTagId,
          'lat': lat,
          'lng': lng,
          'scanned_at': scannedAt.toIso8601String(),
        },
      );
      return ScanResult.fromJson(response.data);
    } on DioException catch (e) {
      _handleDioError(e);
      rethrow;
    }
  }

  Future<void> registerFcmToken(int guardId, String token) async {
    try {
      await _dio.post(
        '/guard/fcm-token',
        data: {'guard_id': guardId, 'fcm_token': token},
      );
    } on DioException catch (e) {
      _handleDioError(e);
      rethrow;
    }
  }

  Future<List<GuardNotification>> listNotifications(int guardId) async {
    try {
      final response = await _dio.get(
        '/admin/notifications',
        queryParameters: {'guard_id': guardId},
      );
      return (response.data as List)
          .map((n) => GuardNotification.fromJson(n))
          .toList();
    } on DioException catch (e) {
      _handleDioError(e);
      rethrow;
    }
  }

  void _handleDioError(DioException e) {
    if (e.response != null && e.response!.data is Map) {
      final data = e.response!.data;
      if (data['error'] == true) {
        throw AppException(
          code: data['code'] ?? 'UNKNOWN_ERROR',
          message: data['message'] ?? 'An unexpected error occurred',
        );
      }
    }
    throw AppException(
      code: 'NETWORK_ERROR',
      message: e.message ?? 'Network connection failed',
    );
  }
}