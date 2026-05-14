import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:dio/dio.dart';
import 'package:tag_tour/services/api_service.dart';
import 'package:tag_tour/models/assignment.dart';
import 'package:tag_tour/models/scan_result.dart';

class MockAdapter extends HttpClientAdapter {
  late ResponseBody Function(RequestOptions options) _handler;

  void setHandler(ResponseBody Function(RequestOptions options) handler) {
    _handler = handler;
  }

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    return _handler(options);
  }

  @override
  void close({bool force = false}) {}
}

void main() {
  late ApiService apiService;
  late MockAdapter mockAdapter;
  late Dio dio;

  setUp(() {
    dio = Dio(BaseOptions(baseUrl: 'http://test.com'));
    mockAdapter = MockAdapter();
    dio.httpClientAdapter = mockAdapter;
    apiService = ApiService(dio);
  });

  group('getRoute', () {
    test('returns Assignment on success', () async {
      final jsonResponse = {
        'assignment_id': 1,
        'route_name': 'Test Route',
        'route_type': 'sequential',
        'shift_start': '08:00',
        'shift_end': '16:00',
        'expected_minutes_total': 60,
        'checkpoints': [
          {'id': 1, 'name': 'CP1', 'order_index': 1, 'status': 'pending'}
        ],
        'completion_percentage': 0.0,
        'is_complete': false
      };

      mockAdapter.setHandler((options) {
        return ResponseBody.fromString(
          jsonEncode(jsonResponse),
          200,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });

      final result = await apiService.getRoute(1, '2025-01-15');

      expect(result, isA<Assignment>());
      expect(result.assignmentId, 1);
      expect(result.checkpoints.length, 1);
    });

    test('throws AppException on 404 error', () async {
      mockAdapter.setHandler((options) {
        return ResponseBody.fromString(
          jsonEncode({'error': true, 'code': 'GUARD_NOT_FOUND', 'message': 'Not found'}),
          404,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });

      try {
        await apiService.getRoute(1, '2025-01-15');
        fail('Should have thrown');
      } on AppException catch (e) {
        expect(e.code, 'GUARD_NOT_FOUND');
      }
    });
  });

  group('postScan', () {
    test('returns ScanResult on success', () async {
      final jsonResponse = {
        'success': true,
        'checkpoint_name': 'CP1',
        'next_checkpoint': 'CP2',
        'completion_percentage': 50.0,
        'is_route_complete': false,
        'suspicious_timestamp': false
      };

      mockAdapter.setHandler((options) {
        return ResponseBody.fromString(
          jsonEncode(jsonResponse),
          200,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });

      final result = await apiService.postScan(
        guardId: 1,
        nfcTagId: 'TAG1',
        lat: 1.0,
        lng: 2.0,
        scannedAt: DateTime.now(),
      );

      expect(result, isA<ScanResult>());
      expect(result.success, true);
    });

    test('throws AppException with specific code on API error', () async {
      mockAdapter.setHandler((options) {
        return ResponseBody.fromString(
          jsonEncode({'error': true, 'code': 'OUT_OF_ORDER', 'message': 'Wait'}),
          400,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });

      try {
        await apiService.postScan(
          guardId: 1,
          nfcTagId: 'TAG1',
          lat: 1.0,
          lng: 2.0,
          scannedAt: DateTime.now(),
        );
        fail('Should have thrown');
      } on AppException catch (e) {
        expect(e.code, 'OUT_OF_ORDER');
      }
    });
  });
}
