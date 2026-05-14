import 'checkpoint.dart';

class Assignment {
  final int assignmentId;
  final String routeName;
  final String routeType;
  final String shiftStart;
  final String shiftEnd;
  final int expectedMinutesTotal;
  final List<Checkpoint> checkpoints;
  final double completionPercentage;
  final bool isComplete;

  Assignment({
    required this.assignmentId,
    required this.routeName,
    required this.routeType,
    required this.shiftStart,
    required this.shiftEnd,
    required this.expectedMinutesTotal,
    required this.checkpoints,
    required this.completionPercentage,
    required this.isComplete,
  });

  factory Assignment.fromJson(Map<String, dynamic> json) {
    return Assignment(
      assignmentId: json['assignment_id'],
      routeName: json['route_name'],
      routeType: json['route_type'],
      shiftStart: json['shift_start'],
      shiftEnd: json['shift_end'],
      expectedMinutesTotal: json['expected_minutes_total'],
      checkpoints: (json['checkpoints'] as List)
          .map((c) => Checkpoint.fromJson(c))
          .toList(),
      completionPercentage: (json['completion_percentage'] as num).toDouble(),
      isComplete: json['is_complete'] ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'assignment_id': assignmentId,
      'route_name': routeName,
      'route_type': routeType,
      'shift_start': shiftStart,
      'shift_end': shiftEnd,
      'expected_minutes_total': expectedMinutesTotal,
      'checkpoints': checkpoints.map((c) => c.toJson()).toList(),
      'completion_percentage': completionPercentage,
      'is_complete': isComplete,
    };
  }
}
