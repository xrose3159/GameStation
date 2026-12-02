import pytest

from integrations.native_graphics import native_launch


def test_native_gpu_uses_private_display_and_egl(tmp_path):
    wrapper = tmp_path / 'vglrun'
    wrapper.write_text('#!/bin/sh\nexit 0\n')
    wrapper.chmod(0o755)
    env = {'BENCH_VGLRUN': str(wrapper), 'BENCH_GPU_RUNTIME': str(tmp_path / 'absent'),
           'DISPLAY': ':188', 'LIBGL_ALWAYS_SOFTWARE': '1', 'GALLIUM_DRIVER': 'llvmpipe'}
    command, child, metadata = native_launch(['/game', 'argument with spaces'], env)
    assert command == [str(wrapper), '-d', 'egl', '/game', 'argument with spaces']
    assert child['DISPLAY'] == ':188' and 'LIBGL_ALWAYS_SOFTWARE' not in child
    assert 'GALLIUM_DRIVER' not in child and env['LIBGL_ALWAYS_SOFTWARE'] == '1'
    assert metadata['profile'] == 'gpu' and metadata['verified'] is False


def test_missing_native_gpu_runtime_does_not_silently_use_cpu(monkeypatch, tmp_path):
    monkeypatch.setattr('integrations.native_graphics.shutil.which', lambda _: None)
    with pytest.raises(RuntimeError, match='VirtualGL 3'):
        native_launch(['/game'], {'BENCH_GPU_RUNTIME': str(tmp_path)})
    command, env, metadata = native_launch(['/game'], {'BENCH_NATIVE_RENDERER': 'software'})
    assert command == ['/game'] and env['LIBGL_ALWAYS_SOFTWARE'] == '1'
    assert metadata['profile'] == 'software'


def test_private_virtualgl_discovery_and_loader_paths(tmp_path):
    prefix = tmp_path / 'virtualgl'
    (prefix / 'bin').mkdir(parents=True)
    (prefix / 'lib64').mkdir()
    wrapper = prefix / 'bin/vglrun'
    wrapper.write_text('#!/bin/sh\nexit 0\n')
    wrapper.chmod(0o755)
    (prefix / 'lib64/libvglfaker.so').touch()
    command, env, _ = native_launch(['/game'], {'BENCH_GPU_RUNTIME': str(tmp_path)})
    assert command[0] == str(wrapper)
    assert env['LD_LIBRARY_PATH'].split(':')[0] == str(prefix / 'lib64')
    assert env['PATH'].split(':')[0] == str(prefix / 'bin')


def test_native_gpu_verification_uses_actual_game_renderer():
    from integrations.native_graphics import verify_native_renderer
    from integrations.native_osu.session import graphics_from_log
    metadata = {'profile': 'gpu', 'verified': False}
    actual = graphics_from_log(metadata,
        '[verbose]: GL Renderer:    Tesla P100-PCIE-16GB/PCIe/SSE2\n'
        '[verbose]: GL Vendor:      NVIDIA Corporation\n')
    assert actual['verified'] and actual['hardware_accelerated']
    assert metadata['verified'] is False
    with pytest.raises(RuntimeError, match='software fallback rejected'):
        verify_native_renderer(metadata, 'llvmpipe (LLVM)', 'NVIDIA Corporation')
    with pytest.raises(RuntimeError, match='software fallback rejected'):
        graphics_from_log(metadata, 'No renderer information')
