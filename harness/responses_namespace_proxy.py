"""Loopback Responses-API shim for servers without namespaced function tools.

Codex app-server declares VISTA's dynamic tools as one Responses ``namespace``
tool ("game") and expects ``function_call`` items carrying ``namespace``.
vLLM flattens a namespace into one opaque function. This shim flattens each
namespaced function into a top-level function of the same name for the
upstream server, and restores ``namespace`` on matching ``function_call``
items in the streamed reply and in later history. The model sees the same
tool names, descriptions and schemas. The shim also injects the provider key,
so the sandboxed Codex process never holds it, and records token usage.

Codex resends the whole conversation each turn, and full-resolution PNG
screenshots of detailed games exceed the gateway body limit (HTTP 413) after
a few dozen actions. Like the pure-GUI runner's history, screenshots from
earlier turns are re-encoded as JPEG; images that arrive after the model's
latest output stay lossless PNG.
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import io
import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path


def flatten_request(body):
    owners = {}
    tools = []
    for tool in body.get('tools') or []:
        if tool.get('type') == 'namespace':
            for inner in tool.get('tools') or []:
                if inner.get('type') == 'function':
                    owners[inner['name']] = tool['name']
                    tools.append({k: v for k, v in inner.items() if k != 'defer_loading'})
        else:
            tools.append(tool)
    if 'tools' in body:
        body['tools'] = tools
    for item in body.get('input') or []:
        if isinstance(item, dict) and item.get('type') == 'function_call':
            item.pop('namespace', None)
            # Codex replays a malformed call verbatim (its tool output already
            # reports the parse error); vLLM rejects the whole request on it.
            try:
                json.loads(item.get('arguments') or '{}')
            except ValueError:
                item['arguments'] = json.dumps({'unparsed_arguments': item.get('arguments')}, ensure_ascii=False)
    return owners


HISTORY_JPEG_QUALITY = 85
PNG_PREFIX = 'data:image/png;base64,'
MODEL_ITEMS = ('function_call', 'reasoning', 'custom_tool_call')


def is_model_item(item):
    return isinstance(item, dict) and (item.get('type') in MODEL_ITEMS or item.get('role') == 'assistant')


def to_jpeg(url, cache):
    key = hashlib.sha256(url.encode()).hexdigest()
    if key not in cache:
        from PIL import Image
        image = Image.open(io.BytesIO(base64.b64decode(url[len(PNG_PREFIX):]))).convert('RGB')
        buffer = io.BytesIO()
        image.save(buffer, 'JPEG', quality=HISTORY_JPEG_QUALITY)
        cache[key] = 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode()
    return cache[key]


def shrink_history_images(body, cache):
    """Re-encode PNG screenshots before the model's latest output item; returns how many changed."""
    items = body.get('input')
    if not isinstance(items, list):
        return 0
    last = max((i for i, item in enumerate(items) if is_model_item(item)), default=-1)
    changed = 0

    def walk(value):
        nonlocal changed
        if isinstance(value, dict):
            for key, inner in value.items():
                if key == 'image_url' and isinstance(inner, str) and inner.startswith(PNG_PREFIX):
                    value[key] = to_jpeg(inner, cache)
                    changed += 1
                else:
                    walk(inner)
        elif isinstance(value, list):
            for inner in value:
                walk(inner)

    walk(items[:last])
    return changed


def restore_item(item, owners):
    if isinstance(item, dict) and item.get('type') == 'function_call' and item.get('name') in owners:
        item['namespace'] = owners[item['name']]


def restore_event(event, owners):
    restore_item(event.get('item'), owners)
    response = event.get('response')
    if isinstance(response, dict):
        for item in response.get('output') or []:
            restore_item(item, owners)


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def do_GET(self):
        self._forward(None, {})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('content-length') or 0))
        owners = {}
        try:
            body = json.loads(raw)
            owners = flatten_request(body)
            shrink_history_images(body, self.server.jpeg_cache)
            raw = json.dumps(body, ensure_ascii=False).encode()
        except ValueError:
            pass
        self._forward(raw, owners)

    def _forward(self, raw, owners):
        request_bytes = len(raw or b'')
        server = self.server
        path = self.path[len('/v1'):] if self.path.startswith('/v1') else self.path
        headers = {k: v for k, v in self.headers.items()
                   if k.lower() not in ('host', 'content-length', 'accept-encoding', 'authorization', 'connection')}
        started = time.time()
        # A rate-limited key hands the request to the next key; Codex retries only after all are limited.
        for attempt in range(len(server.api_keys)):
            key = server.current_key()
            headers['Authorization'] = 'Bearer ' + key
            request = urllib.request.Request(server.upstream + path, data=raw, method=self.command, headers=headers)
            try:
                reply = urllib.request.urlopen(request, timeout=server.timeout)
                status = reply.status
            except urllib.error.HTTPError as exc:
                reply, status = exc, exc.code
            except Exception as exc:
                message = json.dumps({'error': {'message': f'{type(exc).__name__}: {exc}'}}).encode()
                self.send_response(502)
                self.send_header('content-type', 'application/json')
                self.send_header('content-length', str(len(message)))
                self.end_headers()
                self.wfile.write(message)
                server.record({'path': path, 'status': 502, 'error': f'{type(exc).__name__}: {exc}', 'started': started})
                return
            if status != 429 or attempt + 1 == len(server.api_keys):
                break
            reply.read()
            server.rotate(key)
            server.record({'path': path, 'status': 429, 'started': started, 'rotated': True})
        self.send_response(status)
        streaming = 'text/event-stream' in (reply.headers.get('content-type') or '')
        for key, value in reply.headers.items():
            if key.lower() not in ('transfer-encoding', 'connection', 'content-length'):
                self.send_header(key, value)
        usage = None
        try:
            if not streaming:
                data = reply.read()
                try:
                    value = json.loads(data)
                    if isinstance(value, dict):
                        for item in value.get('output') or []:
                            restore_item(item, owners)
                        usage = value.get('usage')
                        data = json.dumps(value, ensure_ascii=False).encode()
                except ValueError:
                    pass
                self.send_header('content-length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_header('transfer-encoding', 'chunked')
            self.end_headers()
            for line in reply:
                # The space after "data:" is optional in SSE; OpenAI sends it, Matrix does not.
                if line.startswith(b'data:') and owners:
                    try:
                        event = json.loads(line[5:])
                        restore_event(event, owners)
                        if event.get('type') == 'response.completed':
                            usage = event['response'].get('usage')
                        line = b'data: ' + json.dumps(event, ensure_ascii=False).encode() + b'\n'
                    except ValueError:
                        pass
                elif line.startswith(b'data:') and b'"response.completed"' in line:
                    try:
                        usage = json.loads(line[5:])['response'].get('usage')
                    except (ValueError, KeyError):
                        pass
                self.wfile.write(b'%x\r\n%s\r\n' % (len(line), line))
                self.wfile.flush()
            self.wfile.write(b'0\r\n\r\n')
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            # The client abandoned the stream (turn interrupted or process ended).
            status = 499
        finally:
            if path.endswith('/responses'):
                server.record({'path': path, 'status': status, 'started': started,
                               'seconds': time.time() - started, 'request_bytes': request_bytes, 'usage': usage})


class ResponsesNamespaceProxy(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, upstream, api_key, *, log_path=None, timeout=1200):
        super().__init__(('127.0.0.1', 0), _Handler)
        self.upstream = upstream.rstrip('/')
        self.api_keys = [api_key] if isinstance(api_key, str) else list(api_key)
        self.key_index = 0
        self.timeout = timeout
        self.log_path = Path(log_path) if log_path else None
        self.lock = threading.Lock()
        self.requests = 0
        self.input_tokens = self.output_tokens = 0
        # Size of the conversation at the latest completed response.
        self.context_tokens = 0
        # Re-encoded history screenshots, keyed by the PNG data URL's hash, so every resend is byte-identical.
        self.jpeg_cache = {}
        self.thread = threading.Thread(target=self.serve_forever, daemon=True, name='responses-proxy')
        self.thread.start()

    def current_key(self):
        with self.lock:
            return self.api_keys[self.key_index]

    def rotate(self, failed):
        with self.lock:
            if self.api_keys[self.key_index] == failed:
                self.key_index = (self.key_index + 1) % len(self.api_keys)

    @property
    def base_url(self):
        return f'http://127.0.0.1:{self.server_address[1]}/v1'

    def record(self, row):
        with self.lock:
            usage = row.get('usage') or {}
            if row.get('path', '').endswith('/responses') and not row.get('rotated'):
                self.requests += 1
            self.input_tokens += usage.get('input_tokens') or 0
            self.output_tokens += usage.get('output_tokens') or 0
            if usage.get('input_tokens'):
                self.context_tokens = usage['input_tokens'] + (usage.get('output_tokens') or 0)
            if self.log_path is not None:
                with self.log_path.open('a') as stream:
                    stream.write(json.dumps(row) + '\n')

    def close(self):
        self.shutdown()
        self.server_close()
