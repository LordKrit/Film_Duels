cd /tmp/simt; env -i HOME=/root PATH=/usr/bin:/bin WINEDEBUG=-all timeout 200 /usr/lib/wine/wine64 sim2.exe "$@" 2>&1 | tail -${TAIL:-4}
