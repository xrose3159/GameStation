"""Upstream VISTA Codex app-server runner without Docker.

The upstream DockerCodexRunner is used unchanged except for three seams:
the container command is reproduced with a bubblewrap mount namespace that
keeps the same in-container paths (/workspace, /workspace/.codex, /codex-home,
/opt/codex, /run/codex-auth.json), and the player-local config.toml gains a
Responses-API model provider for a self-hosted model, and an optional
per-thread image limit for providers that cap images per request (Codex
resends every image of a thread with each request).
"""
from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

from vista.backends.codex.runner import CONTAINER_CODEX_BIN, DockerCodexRunner, write_codex_config
from vista.core.dispatcher import ToolExecution

# The codex wording of a pending checkpoint (core.dispatcher).
IMAGE_CHECKPOINT = ('This context is at the provider image limit. '
                    'Save the compact checkpoint before using another tool.')

# Host directories never exposed inside the namespace (replaced by tmpfs or binds).
_PRIVATE_ROOTS = {'proc', 'dev', 'sys', 'tmp', 'workspace', 'home', 'opt', 'run', 'root'}


def namespace_command(*, vendor, ca_bundle, codex_home, auth_file, project_dir, env, command):
    bwrap = Path(vendor) / 'codex-resources' / 'bwrap'
    args = [str(bwrap), '--die-with-parent', '--unshare-pid', '--tmpfs', '/']
    for entry in sorted(Path('/').iterdir()):
        if entry.name in _PRIVATE_ROOTS:
            continue
        if entry.is_symlink():
            args += ['--symlink', os.readlink(entry), str(entry)]
        elif entry.is_dir():
            args += ['--ro-bind', str(entry), str(entry)]
    args += ['--dev', '/dev', '--proc', '/proc', '--ro-bind', '/sys', '/sys',
             '--tmpfs', '/tmp', '--tmpfs', '/run', '--tmpfs', '/home', '--dir', '/home/codex',
             '--tmpfs', '/workspace', '--dir', '/workspace/.codex',
             '--ro-bind', str(project_dir), '/workspace/.codex',
             '--bind', str(codex_home), '/codex-home',
             '--tmpfs', '/opt', '--ro-bind', str(vendor), '/opt/codex',
             '--ro-bind', str(auth_file), '/run/codex-auth.json',
             '--ro-bind', str(ca_bundle), '/run/ca-certificates.crt',
             '--chdir', '/workspace']
    for key, value in env.items():
        args += ['--setenv', key, value]
    return args + ['--', *command]


class NativeCodexRunner(DockerCodexRunner):
    """DockerCodexRunner with a bubblewrap namespace and a Responses provider."""

    def __init__(self, *, provider, image_limit=None, predict_images=None, **kwargs):
        # provider: {'model', 'base_url', 'env_key'}; the key value is read from
        # this process environment only when the namespace is launched.
        self.provider = provider
        # As the Claude backend's provider_image_limit: an action that would take
        # the thread past the limit is not executed and a checkpoint is requested,
        # so the handoff starts a new thread with only the current image.
        self.image_limit = image_limit
        self.predict_images = predict_images
        self.thread_images = self.peak_thread_images = 0
        super().__init__(**kwargs)

    def _run_segment(self, *, session_id, initial_images, ordered_input=None, **kwargs):
        initial_images = tuple(initial_images)
        if session_id is None:
            self.thread_images = 0
        self.thread_images += (len(initial_images) if ordered_input is None else
                               sum('image' in str(item.get('type', '')).lower() for item in ordered_input))
        self.peak_thread_images = max(self.peak_thread_images, self.thread_images)
        return super()._run_segment(session_id=session_id, initial_images=initial_images,
                                    ordered_input=ordered_input, **kwargs)

    def _execute_tool(self, tool, arguments, call_id):
        if not self.image_limit:
            return super()._execute_tool(tool, arguments, call_id)
        predicted = self.predict_images(tool, arguments)
        if predicted and self.thread_images + predicted > self.image_limit:
            self._request_image_checkpoint()
            return ToolExecution(f'{IMAGE_CHECKPOINT} No game action was executed.', False)
        execution = super()._execute_tool(tool, arguments, call_id)
        if not execution.images:
            return execution
        self.thread_images += len(execution.images)
        self.peak_thread_images = max(self.peak_thread_images, self.thread_images)
        text = f'{execution.text} Images: {self.thread_images}/{self.image_limit} in this context.'
        if not execution.interrupt_after and self.thread_images + 1 > self.image_limit:
            # Not even a single-frame action fits; hand off now.
            if self._request_image_checkpoint():
                text += '\n\n' + IMAGE_CHECKPOINT
        return replace(execution, text=text)

    def _request_image_checkpoint(self):
        controller = self.controller
        if getattr(controller, 'terminal', False):
            return False
        if not controller.compact_checkpoint_marker.is_file():
            controller.request_compact_checkpoint(reason='provider_image_limit')
        return True

    def _write_config(self, compact_limit):
        config = write_codex_config(
            self.codex_home,
            None if self.native_compaction else compact_limit,
            checkpoint_hooks=not self.native_compaction,
        )
        provider = self.provider
        body = config.read_text(encoding='utf-8')
        # Codex appears to cap the auto-compact limit below model_context_window (baba: a checkpoint turn
        # with a 2**40 limit still hit preCompact), so the declared window must cover the raised limit.
        window = max(self.compact_thresholds.model_context_window, compact_limit or 0)
        header = '\n'.join([
            f'model = "{provider["model"]}"',
            'model_provider = "gamebench"',
            f'model_context_window = {window}',
            '',
        ])
        table = '\n'.join([
            '',
            '[model_providers.gamebench]',
            'name = "gamebench"',
            f'base_url = "{provider["base_url"]}"',
            f'env_key = "{provider["env_key"]}"',
            'wire_api = "responses"',
            f'stream_idle_timeout_ms = {int(provider.get("stream_idle_timeout_ms", 1_200_000))}',
            f'request_max_retries = {int(provider.get("request_max_retries", 4))}',
            f'stream_max_retries = {int(provider.get("stream_max_retries", 10))}',
            '',
        ])
        config.write_text(header + body + table, encoding='utf-8')
        config.chmod(0o600)
        return config

    def _docker_command(self):
        env = {'CODEX_HOME': '/codex-home', 'HOME': '/home/codex', 'TERM': 'dumb', 'NO_COLOR': '1',
               'PATH': '/usr/local/bin:/usr/bin:/bin', 'SSL_CERT_FILE': '/run/ca-certificates.crt'}
        # The provider key is inherited from this process environment, never
        # placed in the recorded command line.
        return namespace_command(
            vendor=self.codex_vendor_dir, ca_bundle=self.ca_bundle, codex_home=self.codex_home,
            auth_file=self.auth_file, project_dir=self.codex_project_dir, env=env,
            command=[CONTAINER_CODEX_BIN, 'app-server', '--stdio', '--strict-config'])
