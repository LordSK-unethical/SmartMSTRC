/// Typed API failure mapped from the backend error envelope / HTTP layer.
class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.code});

  factory ApiException.fromEnvelope(
    Map<String, dynamic> body, {
    required int statusCode,
  }) {
    final error = body['error'] as Map<String, dynamic>? ?? const {};
    return ApiException(
      (body['message'] as String?) ??
          (error['message'] as String?) ??
          'Request failed (HTTP $statusCode).',
      statusCode: statusCode,
      code: error['code'] as String?,
    );
  }

  final String message;
  final int? statusCode;
  final String? code;

  bool get isUnauthorized => statusCode == 401;
  bool get isForbidden => statusCode == 403;
  bool get isNotFound => statusCode == 404;
  bool get isUnavailable => statusCode == 503;

  /// Passenger-friendly text that never leaks internal details.
  String get userMessage {
    if (isUnauthorized) {
      return 'Your session has expired. Please sign in again.';
    }
    if (isForbidden) return 'You do not have permission to do that.';
    if (isNotFound) return 'Not found.';
    if (isUnavailable) return 'This feature is not available right now.';
    return message;
  }

  @override
  String toString() => 'ApiException($statusCode, $code, $message)';
}
