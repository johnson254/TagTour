class GuardNotification {
  final int id;
  final String title;
  final String body;
  final Map<String, dynamic>? data;
  final String sentAt;
  final bool delivered;

  GuardNotification({
    required this.id,
    required this.title,
    required this.body,
    this.data,
    required this.sentAt,
    required this.delivered,
  });

  factory GuardNotification.fromJson(Map<String, dynamic> json) {
    return GuardNotification(
      id: json['id'],
      title: json['title'],
      body: json['body'],
      data: json['data'],
      sentAt: json['sent_at'],
      delivered: json['delivered'] ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'title': title,
      'body': body,
      'data': data,
      'sent_at': sentAt,
      'delivered': delivered,
    };
  }
}
