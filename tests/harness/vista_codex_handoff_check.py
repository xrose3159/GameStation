"""End-to-end handoff check: real Codex and VISTA worker, scripted model, fake game.

Run with the VISTA Python 3.12: python tests/harness/vista_codex_handoff_check.py
Needs the pinned Codex binary; uses no model endpoint and no native game.
"""
import base64
import http.server
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'third_party/vista/src')]
from harness.responses_namespace_proxy import ResponsesNamespaceProxy

buffer = io.BytesIO()
Image.new('RGB', (64, 64)).save(buffer, 'PNG')
FRAME = {'id': 'f', 'width': 64, 'height': 64, 'data': base64.b64encode(buffer.getvalue()).decode()}
SAVE = {'guide': None, 'working_memory': 'NOTE-{}'}
# (tool, arguments, reported input tokens); each entry answers one model request.
SCRIPT = [
    ('wait', {'duration_ms': 200}, 5000),
    ('save_compact_checkpoint', {**SAVE, 'working_memory': 'NOTE-PLAYER'}, 5000),   # player handoff
    ('save_compact_checkpoint', {**SAVE, 'working_memory': 'NOTE-TOO-SOON'}, 5000),  # refused: no action since
    ('wait', {'duration_ms': 200}, 200000),                                         # crosses the limit
    ('save_compact_checkpoint', {**SAVE, 'working_memory': 'NOTE-FORCED'}, 5000),    # forced handoff
    ('wait', {'duration_ms': 200}, 5000),                                           # game ends
]
requests = []


class Model(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(404)
        self.send_header('content-length', '0')
        self.end_headers()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['content-length'])))
        index = len(requests)
        requests.append(body)
        # Requests after the script (e.g. a final turn) just end the turn with text.
        item = ({'type': 'message', 'id': f'm{index}', 'role': 'assistant', 'status': 'completed',
                 'content': [{'type': 'output_text', 'text': 'done', 'annotations': []}]}
                if index >= len(SCRIPT) else
                {'type': 'function_call', 'id': f'i{index}', 'call_id': f'call{index}', 'name': SCRIPT[index][0],
                 'arguments': json.dumps(SCRIPT[index][1])})
        tokens = SCRIPT[index][2] if index < len(SCRIPT) else 5000
        usage = {'input_tokens': tokens, 'input_tokens_details': {'cached_tokens': 0}, 'output_tokens': 10,
                 'output_tokens_details': {'reasoning_tokens': 0}, 'total_tokens': tokens + 10}
        events = [{'type': 'response.created', 'response': {'id': f'r{index}'}},
                  {'type': 'response.output_item.done', 'item': item},
                  {'type': 'response.completed', 'response': {'id': f'r{index}', 'usage': usage}}]
        data = ''.join(f'event: {e["type"]}\ndata: {json.dumps(e)}\n\n' for e in events).encode()
        self.send_response(200)
        self.send_header('content-type', 'text/event-stream')
        self.send_header('content-length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def text_of(body):
    return json.dumps(body.get('input'), ensure_ascii=False)


def main():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = Path(tempfile.mkdtemp(prefix='vcx-handoff-'))
    proxy = ResponsesNamespaceProxy(f'http://127.0.0.1:{server.server_address[1]}/v1', 'scripted',
                                    log_path=root / 'proxy.jsonl')
    tool = lambda name, properties=None: {'type': 'function', 'function': {
        'name': name, 'description': name,
        'parameters': {'type': 'object', 'properties': properties or {}, 'required': []}}}
    config = {'game': 'osu', 'task_id': 'check', 'objective': 'Check the handoff.', 'max_decisions': 50,
              'game_tools': [tool('wait', {'duration_ms': {'type': 'number'}})], 'directory': str(root / 'worker'),
              'model': 'scripted', 'effort': 'provider-default', 'reasoning_effort': None,
              'provider': {'model': 'scripted', 'base_url': proxy.base_url, 'env_key': 'GAMEBENCH_CODEX_PROVIDER_KEY',
                           'stream_idle_timeout_ms': 60000},
              'context_window': 262144, 'context_window_source': 'check', 'task_timeout': 300}
    (root / 'worker').mkdir()
    env = {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'PYTHONNOUSERSITE': '1', 'HOME': str(Path.home()),
           'PYTHONPATH': os.pathsep.join((str(ROOT / 'third_party/vista/src'), str(ROOT))),
           'GAMEBENCH_CODEX_PROVIDER_KEY': 'local-proxy'}
    worker = subprocess.Popen([sys.executable, '-u', '-m', 'harness.vista_codex_worker'], cwd=ROOT, env=env, text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(root / 'stderr.txt').open('wb'))

    def send(value):
        worker.stdin.write(json.dumps(value) + '\n')
        worker.stdin.flush()

    actions, result = 0, None
    for line in worker.stdout:
        message = json.loads(line)
        if message['kind'] == 'ready':
            send({'method': 'start', 'config': config, 'observation': {'frame': FRAME}})
        elif message['kind'] == 'action':
            actions += 1
            finished = actions == 3
            send({'kind': 'action_result', 'result': {
                'finished': finished, 'context_tokens': proxy.context_tokens, 'event': f'clock-{actions}',
                'observation': None if finished else {'frame': FRAME}}})
        else:
            result = message
            break
    worker.wait(timeout=30)
    proxy.close()
    server.shutdown()

    texts = [text_of(body) for body in requests]
    log = root / 'worker/artifacts/context/compact_recovery.jsonl'
    deliveries = [json.loads(l) for l in log.read_text().splitlines()]
    checks = {
        'worker finished': result['kind'] == 'result' and result['result']['finished'],
        'read_pixels offered': 'read_pixels' in {t.get('name') for t in requests[0]['tools']},
        'context tokens reported': 'Context: ' in texts[1] and '/190144 tokens' in texts[1],
        'player handoff reached a new context': 'NOTE-PLAYER' in texts[2] and 'clock-1' in texts[2]
                                                and 'Agent-authored notes' in texts[2],
        'repeat handoff refused': 'No game action since the last handoff' in texts[3],
        'forced handoff prompt sent': 'Call save_compact_checkpoint now' in texts[4],
        'forced handoff reached a new context': 'NOTE-FORCED' in texts[5] and 'NOTE-TOO-SOON' not in texts[5],
        'no request after a saved checkpoint': len(requests) == len(SCRIPT),
        'two handoffs delivered': [d['delivery'] for d in deliveries].count('fresh_thread') == 2,
    }
    for name, passed in checks.items():
        print('PASS' if passed else 'FAIL', name)
    if not all(checks.values()):
        print('artifacts:', root, '| requests:', len(requests), '| result:', json.dumps(result)[:600])
        print((root / 'stderr.txt').read_text()[-1500:])
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
