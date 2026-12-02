# Model-only GameStation/GameBench runtime.
#
# The image contains no commercial game binaries. Mount the installers or
# archives you obtained legally at /games and run `install` once; the installer
# verifies them against docker/games.lock.json and unpacks them under
# /opt/gamebench/games. The only bundled game client is osu!lazer (MIT), and no
# beatmap or song is included: `gamebench charts` downloads and hash-checks
# them on demand (scripts/fetch_osu_charts.py).
#
# There is deliberately no VNC server, no virtual desktop port and no input
# forwarding: the only consumer of the games is the benchmark's model loop.
ARG UBUNTU_VERSION=22.04
FROM ubuntu:${UBUNTU_VERSION}

ARG OSU_VERSION=2026.1005.0-lazer
ARG OSU_SHA256=284108e65373a8339beeca40e2c14b1528c177bd6ce1eb21407639f8e508da2e

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GAMEBENCH_HOME=/opt/gamebench \
    GAMEBENCH_GAMES_DIR=/opt/gamebench/games \
    GAMEBENCH_RUNTIME_ROOT=/opt/gamebench/runtime \
    GAMEBENCH_PORTAL_RUNTIME=/opt/gamebench/portal-runtime \
    GAMEBENCH_ASSET_ROOT=/opt/gamebench/games \
    GAMEBENCH_MONO_ROOT=/ \
    BENCH_NATIVE_RENDERER=software \
    OSU_GAME_ROOT=/opt/gamebench/osu-lazer \
    OSU_DOWNLOADS_DIR=/opt/gamebench/games/osu-downloads

# Jammy + i386 multiarch gives 64-bit Xvfb/Mesa and the 32-bit userspace Portal
# needs. llvmpipe (BENCH_NATIVE_RENDERER=software) is the default renderer;
# the GPU path is documented in docs/gpu-rendering.md.
RUN dpkg --add-architecture i386 \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl xz-utils zstd unzip file \
      python3 python3-pip python3-venv \
      xvfb x11-utils x11-xserver-utils \
      libgl1 libgl1-mesa-dri mesa-utils libglu1-mesa libegl1 libglx0 libopengl0 \
      libgbm1 libdrm2 libepoxy0 libvulkan1 \
      libsdl2-2.0-0 libopenal1 libasound2 libpulse0 libfontconfig1 libfreetype6 \
      libudev1 libnss3 libusb-1.0-0 libbz2-1.0 libturbojpeg0 \
      libx11-6 libxext6 libxcursor1 libxrandr2 libxi6 libxinerama1 libxrender1 \
      libxfixes3 libxxf86vm1 libxtst6 libxcb-glx0 libxv1 \
      libc6:i386 libstdc++6:i386 libgcc-s1:i386 libx11-6:i386 libxext6:i386 \
      libxcursor1:i386 libxrandr2:i386 libxi6:i386 libxinerama1:i386 libxrender1:i386 \
      libxfixes3:i386 libxxf86vm1:i386 libasound2:i386 libpulse0:i386 \
      libfontconfig1:i386 libfreetype6:i386 libgl1:i386 libgl1-mesa-dri:i386 \
      libegl1:i386 libglu1-mesa:i386 libxtst6:i386 libxv1:i386 libxcb-glx0:i386 \
      libnss3:i386 libusb-1.0-0:i386 libbz2-1.0:i386 libgtk2.0-0:i386 \
      libudev1:i386 libvulkan1:i386 libturbojpeg0:i386 \
      gcc g++ gcc-multilib g++-multilib make pkg-config \
      virgl-server libegl-dev \
      mono-complete mono-devel libmono-cecil-cil default-jdk-headless \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/gamebench
COPY . /opt/gamebench
RUN python3 -m pip install --no-cache-dir . \
 && rm -rf build ./*.egg-info

# Portal's private runtime view is a symlink into the packages installed above;
# the harness Mono check must pass before the image is considered usable.
RUN python3 scripts/setup_portal_runtime.py \
 && python3 scripts/setup_harness_runtime.py

# The osu!lazer client is MIT-licensed and is the one game that ships with the
# image. Verify the pinned AppImage, extract it without FUSE, and use the
# image's own dynamic loader (the AppImage loader is newer than jammy).
RUN mkdir -p "${OSU_GAME_ROOT}" \
 && curl -fsSL --retry 3 -o /tmp/osu.AppImage \
      "https://github.com/ppy/osu/releases/download/${OSU_VERSION}/osu.AppImage" \
 && echo "${OSU_SHA256}  /tmp/osu.AppImage" | sha256sum -c - \
 && chmod +x /tmp/osu.AppImage \
 && cd "${OSU_GAME_ROOT}" \
 && /tmp/osu.AppImage --appimage-extract >/dev/null \
 && mv squashfs-root app \
 && cp /lib/x86_64-linux-gnu/ld-linux-x86-64.so.2 app/usr/bin/osu-ld.so \
 && rm -f /tmp/osu.AppImage \
 && test -f app/usr/bin/osu.Game.dll

COPY docker/entrypoint.sh /usr/local/bin/gamebench
RUN chmod +x /usr/local/bin/gamebench

# Sessions write episodes under /results; /games is the read-only source of
# user-supplied installers. No network service is exposed.
VOLUME ["/results"]
ENTRYPOINT ["/usr/local/bin/gamebench"]
CMD ["help"]
