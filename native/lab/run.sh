#!/usr/bin/env bash
# Estudo local. Inicie com bash native/lab/run.sh no Ubuntu.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin
unset CDPATH LD_LIBRARY_PATH LD_PRELOAD

src=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
if ! command -v g++ >/dev/null; then
    echo 'Erro: g++ indisponível no Ubuntu.' >&2
    exit 1
fi

work=$(mktemp -d -- /tmp/mmstudy.XXXXXXXXXX)
cleanup() {
    local status=$?
    trap - EXIT
    if [[ $work =~ ^/tmp/mmstudy\.[[:alnum:]]{10}$ && -d $work && ! -L $work ]]; then
        rm -rf -- "$work" || status=1
    else
        echo 'Erro: caminho temporário inesperado. Limpeza recusada.' >&2
        status=1
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
export TMPDIR="$work"
cd -- "$work"

common=(-std=c++17 -Wall -Wextra -Wpedantic -Werror -I"$src")
build() {
    local dir=$1
    shift
    local cxx=(g++ "${common[@]}" "$@")
    mkdir -- "$dir"
    "${cxx[@]}" -fPIC -shared "$src/studio.cpp" -Wl,-z,defs -o "$dir/libmmstudy.so"
    local link=(-L"$dir" -lmmstudy '-Wl,-rpath,$ORIGIN')
    "${cxx[@]}" "$src/tests.cpp" "${link[@]}" -o "$dir/tests"
    if [[ $dir == "$work/normal" ]]; then
        "${cxx[@]}" "$src/main.cpp" "${link[@]}" -o "$dir/demo"
    fi
}

echo 'Compilação local C++17 com otimização -O2'
build "$work/normal" -O2
# Conferir somente o vínculo do executável recém-compilado neste diretório.
if ! readelf -d "$work/normal/demo" | grep -F '(NEEDED)' | grep -F '[libmmstudy.so]' >/dev/null; then
    echo 'Erro ao confirmar o vínculo da biblioteca do laboratório.' >&2
    exit 1
fi
echo 'Dependência dinâmica confirmada no programa de teste: libmmstudy.so'
echo 'Demonstração'
"$work/normal/demo"
echo 'Testes otimizados'
"$work/normal/tests"

echo 'Testes com AddressSanitizer, UndefinedBehaviorSanitizer e detecção de vazamentos'
trap 'echo "Erro: etapa instrumentada falhou. Confira o diagnóstico acima e a disponibilidade de ASan, UBSan e LeakSanitizer." >&2' ERR
set -E
build "$work/instrumented" -O1 -g -fno-omit-frame-pointer \
    -fsanitize=address,undefined -fno-sanitize-recover=all
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 \
LSAN_OPTIONS=exitcode=23 \
UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
    "$work/instrumented/tests"
trap - ERR
echo 'Demonstração e duas execuções de testes concluídas com sucesso.'
