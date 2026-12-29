#!/bin/bash
# Build the counters and harnesses in $RXIDS_ARM (default ~/arm). Needs: gcc, gcc-aarch64-linux-gnu, ninja, valgrind, glib and python development files, the setup_pqc.sh folder in RXIDS_PQ, pip.
set -e; H=$(cd "$(dirname "$0")"; pwd); A=${RXIDS_ARM:-$HOME/arm}; PQ=${RXIDS_PQ:-$HOME/pq}; mkdir -p "$A"; cd "$A"; mkdir -p larm l86 x; [ -e d ] || mkdir d; G=aarch64-linux-gnu-gcc
if [ ! -e q/build/qemu-aarch64 ]; then   # QEMU 8.2.2 user mode with plugins
  [ -d q ] || { curl -sSLO https://download.qemu.org/qemu-8.2.2.tar.xz; tar xf qemu-8.2.2.tar.xz; mv qemu-8.2.2 q; }
  mkdir -p q/build; (cd q/build; ../configure --target-list=aarch64-linux-user --enable-plugins --disable-docs --disable-tools --disable-werror --disable-install-blobs --disable-system; ninja qemu-aarch64)
fi
[ -e libinsn.so ] || gcc -shared -fPIC -O2 -Iq/include/qemu $(pkg-config --cflags glib-2.0) q/tests/plugin/insn.c -o libinsn.so
[ -e ossl/libcrypto.a ] || { git clone -q --depth 1 -b openssl-3.5.5 https://github.com/openssl/openssl.git ossl; (cd ossl; ./Configure linux-aarch64 --cross-compile-prefix=aarch64-linux-gnu- no-tests no-docs no-shared no-apps no-module -O2; make -j2 build_libs); }
[ -e larm/libxgboost.so.3 ] || { pip download -q --no-deps --only-binary=:all: --platform manylinux_2_28_aarch64 --platform manylinux2014_aarch64 -d wheels lightgbm==4.7.0 xgboost==3.5.0; for w in wheels/*aarch64.whl; do unzip -qo $w -d x; done; find x -name '*.so*' -exec cp {} larm/ \; ; mv -n larm/libxgboost.so larm/libxgboost.so.3 2>/dev/null || true; }
S=$(python3 -c "import lightgbm,os;print(os.path.dirname(os.path.dirname(lightgbm.__file__)))"); L=$S/lightgbm/lib/lib_lightgbm.so; X=$S/xgboost/lib/libxgboost.so
cp $L l86/; cp $X l86/libxgboost.so.3; cp $S/xgboost.libs/libgomp* l86/ 2>/dev/null || true
W='-Wl,--allow-shlib-undefined'
gcc -O2 -DLGB $H/harness.c $W -Ll86 -l:lib_lightgbm.so -o h_lgb.x86; gcc -O2 $H/harness.c $W -Ll86 -l:libxgboost.so.3 -o h_xgb.x86
$G -O2 -DLGB $H/harness.c $W -Llarm -l:lib_lightgbm.so -o h_lgb.arm; $G -O2 $H/harness.c $W -Llarm -l:libxgboost.so.3 -o h_xgb.arm
P=$PQ/PQClean; C=$P/common; for v in clean aarch64; do D=$P/crypto_sign/ml-dsa-44/$v; U=PQCLEAN_MLDSA44_$([ $v = clean ] && echo CLEAN || echo AARCH64)
  F="-O2 -DPRE=$U -I$D -I$C $H/pqc.c"; if [ $v = clean ]; then K="$C/fips202.c $C/randombytes.c"; gcc $F $D/*.c $K -static -o pqc_c.x86; $G $F $D/*.c $K -static -o pqc_c.arm; else N=$C/keccak2x; $G $F -I$N $D/*.c $D/*.S $C/fips202.c $C/randombytes.c $N/*.c $N/*.S -static -o pqc_neon.arm; fi; done
$G -O2 $H/crypt.c -Iossl/include ossl/libcrypto.a -ldl -lpthread -static -o crypt.arm; O=$PQ/openssl; gcc -O2 $H/crypt.c -I$O/include -L$O -lcrypto -Wl,-rpath,$O -o crypt.x86
