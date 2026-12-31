F=$(find /tmp/bb9 -name flags.make -path "*gamex86*" | head -1); INC=$(find /tmp/bb9 -name includes_CXX.rsp -path "*gamex86*"|head -1)
DEF=$(grep CXX_DEFINES $F | cut -d= -f2-); FL=$(grep CXX_FLAGS $F | cut -d= -f2-)
cd /tmp/bb9/code/game && x86_64-w64-mingw32-g++ $DEF @$INC $FL -I/tmp/src28/code/game -O1 -c /tmp/simt/sim4.cpp -o /tmp/simt/sim4.o 2>&1 | grep -A3 error | head -40
OB=$(find /tmp/bb9 -name "md_filmduel.cpp.obj"|head -1); Q=$(find /tmp/bb9 -path "*gamex86*" \( -name "q_math.c*.obj" -o -name "q_string.c*.obj" -o -name "q_color.c*.obj" -o -name "q_shared.c*.obj" -o -name "q_math.obj" \) | tr '\n' ' ')
echo "$Q"; x86_64-w64-mingw32-g++ -static /tmp/simt/sim4.o $OB $Q -o /tmp/simt/sim4.exe 2>&1 | grep "undefined\|multiple" | sort | uniq | head -30
