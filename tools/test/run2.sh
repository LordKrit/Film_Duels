#!/bin/bash
# run.sh script [dll]
cd /tmp/hx9; timeout ${T:-560} env -i GZ=${GZ:-180} HOME=/root PATH=/usr/bin:/bin DISPLAY=:7 WINEDEBUG=-all LP_NUM_THREADS=${LP:-2} MESA_GL_VERSION_OVERRIDE=4.6COMPAT MESA_SHADER_CACHE_DIR=/tmp/hx9/cache GALLIUM_DRIVER=llvmpipe /usr/lib/wine/wine64 h2.exe ${2:-new.dll} $1
