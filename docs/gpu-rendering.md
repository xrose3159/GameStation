# 渲染：软件路径与 GPU 路径

benchmark 每个 episode 启动私有 `Xvfb`（`-nolisten tcp`，随 episode 结束退出），
游戏窗口只用于截图和注入输入，不对外暴露。渲染由 `BENCH_NATIVE_RENDERER` 选择：

- `software`（Docker 镜像默认）：`LIBGL_ALWAYS_SOFTWARE=1` + `GALLIUM_DRIVER=llvmpipe`。
  2D 和轻量 3D 任务可运行；art of rally、Portal 等较重的游戏会明显变慢，部分 GL 特性可能不可用。
- `gpu`：通过 VirtualGL（3.0+，EGL 后端）把 OpenGL 渲染转发到 NVIDIA GPU，Xvfb 仍负责窗口、
  截图和输入。若游戏报告的 renderer 不是硬件实现，harness 会直接报错而不是悄悄回退到软件渲染。

## GPU 路径的前置条件

1. 宿主安装匹配的 NVIDIA 驱动；容器通过 NVIDIA Container Toolkit
   （`docker run --gpus all`）获得设备与驱动库。
2. 镜像或挂载目录里有 VirtualGL 3+，提供 `vglrun` 和 `libvglfaker.so`；
   `BENCH_VGLRUN` 可显式指向可执行文件，`BENCH_VGL_DEVICE` 默认 `egl`。
3. 需要 EGL vendor 配置（`10_nvidia.json`）。如果 Runtime 目录中有
   `manifest.json` 与 `sysroot`，`bench/graphics.py` 会据此设置
   `__EGL_VENDOR_LIBRARY_FILENAMES`；否则使用系统配置。

示例：

```bash
docker run --rm --gpus all \
  -e BENCH_NATIVE_RENDERER=gpu \
  -e BENCH_VGLRUN=/opt/VirtualGL/bin/vglrun \
  -v gamebench-cache:/opt/gamebench/games \
  -v "$PWD/results:/results" \
  -v "$PWD/profile.json:/profile.json:ro" \
  gamebench:0.2 run --profile /profile.json --output /results/run-gpu
```

VirtualGL 需要与镜像内的 Xvfb/GLX 客户端库兼容；在自建镜像中建议把它装进同一个
Ubuntu 22.04 环境，而不是从宿主挂载任意发行版的二进制。

## Portal 的 32 位渲染桥

Portal 是 32 位游戏，通过 `integrations/native_portal/` 的 32 位 Mesa 客户端连接到
64 位 EGL/virgl 服务。`scripts/setup_portal_runtime.py` 把系统里已安装的 i386/amd64
包以符号链接暴露成私有 runtime root，并写出 `manifest.json`。在 NVIDIA 环境下还需要
与驱动版本匹配的 64 位 EGL 栈；仅软件渲染时 Portal 通常无法达到评分所需的帧率，
应视为实验性支持。构建镜像时会检查所需文件：

```bash
python scripts/setup_portal_runtime.py
```

缺失项会以非零退出并列出对应的 Debian 包名。

## 验证

- `BENCH_NATIVE_RENDERER=software`：任何无 GPU 的 CI 都可用，也是默认值。
- `BENCH_NATIVE_RENDERER=gpu`：`python -m integrations.run_bank doctor` 与首个 smoke
  会验证游戏实际报告的 renderer；未检测到硬件实现即失败，避免把软件渲染结果当成 GPU 结果。

不要把不同渲染路径的成绩混在一起聚合；episode 元数据记录了 profile 与 renderer。
