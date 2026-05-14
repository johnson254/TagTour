class Checkpoint {
  final int id;
  final String name;
  final int orderIndex;
  final String status; // 'pending'|'done'|'missed'
  final String? timeWindow;

  Checkpoint({
    required this.id,
    required this.name,
    required this.orderIndex,
    required this.status,
    this.timeWindow,
  });

  factory Checkpoint.fromJson(Map<String, dynamic> json) {
    return Checkpoint(
      id: json['id'],
      name: json['name'],
      orderIndex: json['order_index'],
      status: json['status'] ?? 'pending',
      timeWindow: json['time_window'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'order_index': orderIndex,
      'status': status,
      'time_window': timeWindow,
    };
  }
}
