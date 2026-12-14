/// Typed failure for every backend interaction.
///
/// Built from the backend error envelope
/// `{"success": false, "message": ..., "error": {"code": ..., "details": ...}}`,
/// from HTTP status codes, or from transport failures (network, timeout,
/// malformed payload). [userMessage] is the only text shown to passengers.
class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.code}) : isNetwork = false;

  ApiException._network(this.message)
      : statusCode = null,
        code = null,
        isNetwork = true;

  factory ApiException.fromEnvelope(
    Map<String, dynamic> body, {
    required int statusCode,
  }) {
    final rawError = body['error'];
    final error = rawError is Map<String, dynamic>
        ? rawError
        : const <String, dynamic>{};
    final rawMessage = body['message'];
    return ApiException(
      rawMessage is String && rawMessage.trim().isNotEmpty
          ? rawMessage.trim()
          : 'Request failed (HTTP $statusCode).',
      statusCode: statusCode,
      code: error['code'] is String ? error['code'] as String : null,
    );
  }

  factory ApiException.network(String message) =>
      ApiException._network(message);

  factory ApiException.timeout() => ApiException._network(
        'The server took too long to respond. Check your connection and try again.',
      );

  final String message;
  final int? statusCode;
  final String? code;
  final bool isNetwork;

  bool get isUnauthorized => statusCode == 401;
  bool get isForbidden => statusCode == 403;
  bool get isNotFound => statusCode == 404;
  bool get isUnavailable => statusCode == 503;
  bool get isServerError => statusCode != null && statusCode! >= 500;

  /// Passenger-facing text. Server-side details never reach the UI.
  String get userMessage {
    if (isNetwork) return message;
    if (isUnauthorized) return 'Your session has expired. Please sign in again.';
    if (isForbidden) return 'You do not have permission to do that.';
    if (isUnavailable) {
      return 'This information is not available from the current data service.';
    }
    if (isServerError) return 'The server could not complete this request. Please try again.';
    // Client errors (400/404/409/422) carry safe, human-readable backend messages.
    if (message.trim().isNotEmpty) return message;
    return 'Something went wrong. Please try again.';
  }

  @override
  String toString() => 'ApiException(status: $statusCode, code: $code)';
}
