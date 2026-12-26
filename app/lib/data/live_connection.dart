import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:web_socket_channel/web_socket_channel.dart';

/// Keeps the live connection open, and opens it again whenever it drops.
/// How it works is described in `backend/ALERTS.md`.
class LiveConnection {
  LiveConnection({
    required this.uri,
    required this.token,
    required this.onRejected,
    required this.onChanged,
    required this.onOnline,
    WebSocketChannel Function(Uri)? open,
    this.delays = const [1, 2, 4, 8, 15],
  }) : _open = open ?? WebSocketChannel.connect;

  final Uri uri;
  final Future<String> Function() token;

  /// The token no longer works: get a new one, or find out we're signed out.
  final Future<void> Function() onRejected;
  final void Function() onChanged;
  final void Function(bool online) onOnline;
  final WebSocketChannel Function(Uri) _open;

  /// Seconds to wait before each new attempt; the last one repeats.
  final List<int> delays;

  static const _rejected = 4401;
  static const _connectTimeout = Duration(seconds: 10);
  // The backend sends something at least every 20 seconds.
  static const _silence = Duration(seconds: 60);

  /// Goes up on every start and stop, which ends the loop before it.
  int _run = 0;
  WebSocketChannel? _socket;
  Completer<void>? _waiting;

  /// Connects, or connects again if already connected: after the phone slept,
  /// a connection can look open while it is dead.
  void start() {
    stop();
    unawaited(_loop(_run));
  }

  void stop() {
    _run++;
    unawaited(_close(_socket));
    _socket = null;
    _wake();
  }

  void _wake() {
    if (_waiting?.isCompleted == false) _waiting!.complete();
  }

  static Future<void> _close(WebSocketChannel? socket) async {
    try {
      await socket?.sink.close();
    } on Object {
      // It was already gone.
    }
  }

  Future<void> _loop(int run) async {
    var failures = 0;
    while (run == _run) {
      WebSocketChannel? socket;
      try {
        final proof = await token();
        if (run != _run) return;
        socket = _socket = _open(uri);
        await socket.ready.timeout(_connectTimeout);
        // In a message, not in the address, because addresses end up in logs.
        socket.sink.add(jsonEncode({'token': proof}));
        await for (final text in socket.stream.timeout(_silence)) {
          if (run != _run) return;
          switch ((jsonDecode(text as String) as Map<String, dynamic>)['type']) {
            case 'ready':
              failures = 0;
              onOnline(true);
              onChanged();
            case 'changed':
              onChanged();
          }
        }
      } on Object {
        // Whatever went wrong, the answer is the same: try again.
      } finally {
        unawaited(_close(socket));
      }
      if (run != _run) return;
      onOnline(false);
      if (socket?.closeCode == _rejected) {
        try {
          await onRejected();
        } on Object {
          // Signed out is reported by the one who found out.
        }
        if (run != _run) return;
      }
      final waiting = _waiting = Completer<void>();
      final timer = Timer(Duration(seconds: delays[min(failures++, delays.length - 1)]), _wake);
      await waiting.future;
      timer.cancel();
    }
  }
}
