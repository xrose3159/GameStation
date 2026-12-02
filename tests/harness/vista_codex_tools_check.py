"""End-to-end player-tool check: plugin registry, write_working append mode and screenshot_region.

Run with the VISTA Python 3.12: python tests/harness/vista_codex_tools_check.py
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
from harness import vista_codex_tools as tools

REGION = {'x': 8, 'y': 8, 'width': 32, 'height': 24}
handoff.SCRIPT[:] = [
    ('write_working', {'content': 'PLAN-1'}, 5000),
    ('write_working', {'content': 'PLAN-2', 'mode': 'append'}, 5000),
    ('write_working', {'content': 'x' * 16384, 'mode': 'append'}, 5000),
    ('wait', {'duration_ms': 600, 'screenshots_at_ms': [200, 400], 'screenshot_region': REGION}, 5000),
    ('wait', {'duration_ms': 200}, 5000),  # game ends
]
requests = handoff.requests


def unit_checks():
    return {
        'registry default empty': tools.enabled('osu') == (),
        'registry rejects unknown': _raises(lambda: tools.enabled('osu', ('-edit_memory',))),
    }


def _raises(call):
    try:
        call()
    except ValueError:
        return True
    return False


def main():
    checks = unit_checks()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handoff.Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = Path(tempfile.mkdtemp(prefix='vcx-tools-'))
    proxy = ResponsesNamespaceProxy(f'http://127.0.0.1:{server.server_address[1]}/v1', 'scripted',
                                    log_path=root / 'proxy.jsonl')
    config = {'game': 'osu', 'task_id': 'check', 'objective': 'Check the player tools.', 'max_decisions': 50,
              'game_tools': [{'type': 'function', 'function': {
                  'name': 'wait', 'description': 'wait', 'parameters': {
                      'type': 'object', 'required': [],
                      'properties': {'duration_ms': {'type': 'number'},
                                     'screenshots_at_ms': {'type': 'array', 'items': {'type': 'number'}},
                                     'screenshot_region': {'type': 'object'}}}}}],
              'directory': str(root / 'worker'), 'model': 'scripted', 'effort': 'provider-default',
              'reasoning_effort': None,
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

    executed, result = [], None
    for line in worker.stdout:
        message = json.loads(line)
        if message['kind'] == 'ready':
            send({'method': 'start', 'config': config, 'observation': {'frame': FRAME}})
        elif message['kind'] == 'action':
            arguments = message['arguments']
            executed.append(arguments)
            finished = len(executed) == 2
            observation = {'frame': FRAME,
                           'samples': [{**FRAME, 'offset_ms': ms} for ms in arguments.get('screenshots_at_ms', [])]}
            if 'screenshot_region' in arguments:
                observation['region'] = arguments['screenshot_region']
            send({'kind': 'action_result', 'result': {
                'finished': finished, 'context_tokens': proxy.context_tokens, 'event': f'clock-{len(executed)}',
                'observation': None if finished else observation}})
        else:
            result = message
            break
    worker.wait(timeout=30)
    proxy.close()
    server.shutdown()

    texts = [text_of(body) for body in requests]
    working = [p.read_text() for p in (root / 'worker').rglob('WORKING.md')]
    after_region = texts[4] if len(texts) > 4 else ''
    checks.update({
        'worker finished': result['kind'] == 'result' and result['result']['finished'],
        'write_working offers mode': '"append"' in json.dumps(requests[0]['tools']),
        'edit_memory gone': '"edit_memory"' not in json.dumps(requests[0]['tools']),
        'working appended': any(w == 'PLAN-1\n\nPLAN-2\n' for w in working),
        'append over limit refused': 'would be' in texts[3] and 'Nothing was changed' in texts[3],
        'region crops shown': after_region.count('size=\\"32x24\\"') == 2,
        'current stays full': 'size=\\"64x64\\"' in after_region.split('size=\\"32x24\\"')[-1],
    })
    for name, passed in checks.items():
        print('PASS' if passed else 'FAIL', name)
    if not all(checks.values()):
        print('artifacts:', root, '| requests:', len(requests), '| result:', json.dumps(result)[:600])
        print((root / 'stderr.txt').read_text()[-1500:])
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
