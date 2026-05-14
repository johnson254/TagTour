class ScanResult {
  final bool success;
  final String checkpointName;
  final String? nextCheckpoint;
  final double completionPercentage;
  final bool isRouteComplete;
  final bool suspiciousTimestamp;

  ScanResult({
    required this.success,
    required this.checkpointName,
    this.nextCheckpoint,
    required this.completionPercentage,
    required this.isRouteComplete,
    required this.suspiciousTimestamp,
  });

  factory ScanResult.fromJson(Map<String, dynamic> json) {
    return ScanResult(
      success: json['success'],
      checkpointName: json['checkpoint_name'],
      nextCheckpoint: json['next_checkpoint'],
      completionPercentage: (json['completion_percentage'] as num).toDouble(),
      isRouteComplete: json['is_route_complete'],
      suspiciousTimestamp: json['suspicious_timestamp'] ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'success': success,
      'checkpoint_name': checkpointName,
      'next_checkpoint': nextCheckpoint,
      'completion_percentage': completionPercentage,
      'is_route_complete': isRouteComplete,
      'suspicious_timestamp': suspiciousTimestamp,
    };
  }
}
