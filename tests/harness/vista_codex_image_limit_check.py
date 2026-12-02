"""End-to-end provider image-limit check: real Codex and VISTA worker, scripted model, fake game.

Run with the VISTA Python 3.12: python tests/harness/vista_codex_image_limit_check.py
Needs the pinned Codex binary; uses no model endpoint and no native game.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import http.server

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vista_codex_handoff_check as handoff
from vista_codex_handoff_check import FRAME, ROOT, ResponsesNamespaceProxy, text_of

LIMIT = 4
SAVE = {'guide': None, 'working_memory': 'NOTE-{}'}
handoff.SCRIPT[:] = [
    ('wait', {'duration_ms': 600, 'screenshots_at_ms': [200, 400]}, 5000),  # 1 + 3 = 4 images: hand off now
    ('save_compact_checkpoint', {**SAVE, 'working_memory': 'NOTE-FULL'}, 5000),
    ('wait', {'duration_ms': 800, 'screenshots_at_ms': [200, 400, 600]}, 5000),  # 1 + 4 > 4: refused
    ('save_compact_checkpoint', {**SAVE, 'working_memory': 'NOTE-REFUSED'}, 5000),
    ('wait', {'duration_ms': 400, 'screenshots_at_ms': [200]}, 5000),  # 1 + 2: executed, game ends
]
requests = handoff.requests


def images_in(body):
    return json.dumps(body.get('input')).count('"input_image"')


def main():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handoff.Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = Path(tempfile.mkdtemp(prefix='vcx-images-'))
    proxy = ResponsesNamespaceProxy(f'http://127.0.0.1:{server.server_address[1]}/v1', 'scripted',
                                    log_path=root / 'proxy.jsonl')
    shots = {'type': 'array', 'items': {'type': 'number'}}
    config = {'game': 'osu', 'task_id': 'check', 'objective': 'Check the image limit.', 'max_decisions': 50,
              'game_tools': [{'type': 'function', 'function': {
                  'name': 'wait', 'description': 'wait', 'parameters': {
                      'type': 'object', 'required': [],
                      'properties': {'duration_ms': {'type': 'number'}, 'screenshots_at_ms': shots}}}}],
              'directory': str(root / 'worker'), 'model': 'scripted', 'effort': 'provider-default',
              'reasoning_effort': None,
              'provider': {'model': 'scripted', 'base_url': proxy.base_url, 'env_key': 'GAMEBENCH_CODEX_PROVIDER_KEY',
                           'stream_idle_timeout_ms': 60000},
              'context_window': 262144, 'context_window_source': 'check', 'task_timeout': 300,
              'image_limit': LIMIT}
    (root / 'worker').mkdir()
    env = {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'PYTHONNOUSERSITE': '1', 'HOME': str(Path.home()),
           'PYTHONPATH': os.pathsep.join((str(ROOT / 'third_party/vista/src'), str(ROOT))),
           'GAMEBENCH_CODEX_PROVIDER_KEY': 'local-proxy'}
    worker = subprocess.Popen([sys.executable, '-u', '-m', 'harness.vista_codex_worker'], cwd=ROOT, env=env, text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(root / 'stderr.txt').open('wb'))

    def send(value):
        worker.stdin.write(json.dumps(value) + '\n')
        worker.stdin.flush()

    executed, result = [], None
    for line in worker.stdout:
        message = json.loads(line)
        if message['kind'] == 'ready':
            send({'method': 'start', 'config': config, 'observation': {'frame': FRAME}})
        elif message['kind'] == 'action':
            executed.append(message['arguments'])
            finished = len(executed) == 2
            samples = [{**FRAME, 'offset_ms': ms} for ms in message['arguments'].get('screenshots_at_ms', [])]
            send({'kind': 'action_result', 'result': {
                'finished': finished, 'context_tokens': proxy.context_tokens, 'event': f'clock-{len(executed)}',
                'observation': None if finished else {'frame': FRAME, 'samples': samples}}})
        else:
            result = message
            break
    worker.wait(timeout=30)
    proxy.close()
    server.shutdown()

    texts = [text_of(body) for body in requests]
    counts = [images_in(body) for body in requests]
    checks = {
        'worker finished': result['kind'] == 'result' and result['result']['finished'],
        'image count reported': 'Images: 4/4 in this context' in texts[1],
        'full context asked to hand off': 'provider image limit' in texts[1],
        'handoff reached a new context': 'NOTE-FULL' in texts[2] and counts[2] == 1,
        'over-limit action refused': 'No game action was executed' in texts[3] and len(executed) == 2,
        'refused action handed off': 'NOTE-REFUSED' in texts[4] and counts[4] == 1,
        'no request over the limit': max(counts) <= LIMIT,
        'peak reported': result['result'].get('peak_thread_images') == LIMIT,
    }
    for name, passed in checks.items():
        print('PASS' if passed else 'FAIL', name)
    if not all(checks.values()):
        print('artifacts:', root, '| images per request:', counts, '| result:', json.dumps(result)[:600])
        print((root / 'stderr.txt').read_text()[-1500:])
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
