#!/bin/bash
# Build OpenSSL 3.5.5 and the scalar PQClean libraries used in the timing sessions. usage: setup_pqc.sh DIR ; then export RXIDS_PQ=DIR
set -e; D=$(realpath -m "${1:?give a target directory}"); mkdir -p "$D"; cd "$D"
[ -d openssl ] || git clone --depth 1 -b openssl-3.5.5 https://github.com/openssl/openssl.git
(cd openssl && ./Configure linux-x86_64 --prefix="$D/ossl" no-tests no-docs -O2 && make -j"$(nproc)")
[ -d PQClean ] || git clone https://github.com/PQClean/PQClean.git
(cd PQClean && git checkout 0586a824fc0d49df0b6b6e9179d8d15d06d0974f)
P=PQClean; C="$P/common/fips202.c $P/common/randombytes.c $P/common/sha2.c"
gcc -O2 -shared -fPIC -I$P/common $P/crypto_sign/ml-dsa-44/clean/*.c $C -o libml-dsa-44.so
gcc -O2 -shared -fPIC -I$P/common $P/crypto_kem/ml-kem-768/clean/*.c $C -o libml-kem-768.so
sha256sum *.so
