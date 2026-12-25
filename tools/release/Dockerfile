# The window program for the download: SDL2 inside and an old glibc, so that it starts on most Linux desktops. SDL opens the
# system's X11, Wayland and sound libraries when it runs.
FROM ubuntu:22.04
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends gcc make cmake pkg-config curl ca-certificates \
  libx11-dev libxext-dev libxcursor-dev libxi-dev libxrandr-dev libxss-dev libxfixes-dev libwayland-dev wayland-protocols libxkbcommon-dev \
  libasound2-dev libpulse-dev libpipewire-0.3-dev libdbus-1-dev libudev-dev libgl-dev libegl-dev libdecor-0-dev >/dev/null
RUN curl -fsSL https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz -o /sdl.tgz \
  && echo "5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165  /sdl.tgz" | sha256sum -c && mkdir /sdl && tar xzf /sdl.tgz -C /sdl --strip-components=1 \
  && cmake -S /sdl -B /b -DCMAKE_BUILD_TYPE=Release -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TEST=OFF >/dev/null && cmake --build /b -j6 >/dev/null && cmake --install /b >/dev/null
