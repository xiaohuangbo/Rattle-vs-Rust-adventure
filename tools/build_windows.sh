#!/usr/bin/env bash
# 交叉链接出 Windows x86_64 的 crab.exe。
#
# Rattle 的后端只出 x86_64 机器码；ELF 还是 PE 由链接那一步决定。
# 所以这里先把标准库按 Windows 编一遍（只有 std 需要 --target x86_64-windows，
# 它声明程序要导入的 Windows 函数），再编游戏与引擎，最后用 link_windows 链接。
#
# 用法：tools/build_windows.sh [输出目录]
set -euo pipefail

here=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-$here/dist/windows}
rattle=${RATTLE:-$here/../rattle_for_deepseek_harness/rattle/build/rattle}
link_windows=${LINK_WINDOWS:-$here/../rattle_for_deepseek_harness/rattle/bazel-bin/compiler/cli/link_windows/link_windows}
library=$here/../rattle_for_deepseek_harness/rattle/library
work=$here/build/windows
mkdir -p "$work" "$out"

crates=(core global os access heap alloc std)
list=$(IFS=,; echo "${crates[*]}")
below_core=""
below_global="core"
below_os="core"
below_access="core os"
below_heap="core access os"
below_alloc="core global"
below_std="core access alloc global heap os"

for crate in "${crates[@]}"; do
    eval "deps=\$below_$crate"
    options=()
    for dependency in $deps; do
        options+=(--interface "$work/$dependency.interface" --codegen-interface "$work/$dependency.codegen-interface")
    done
    target=()
    [[ $crate == std ]] && target=(--target x86_64-windows)
    for step in interface codegen-interface; do
        "$rattle" "$step" --library-crates "$list" --crate-name "$crate" \
            --output "$work/$crate.$step" "${target[@]}" "${options[@]}" \
            "$library/$crate/src/lib.rt"
    done
    "$rattle" object --library-crates "$list" --crate-name "$crate" \
        --output "$work/$crate.object" --baseline "${target[@]}" "${options[@]}" \
        "$library/$crate/src/lib.rt"
    echo "built $crate for windows"
done

# 游戏核心：也要按 Windows 标准库编一遍，版本号才对的上一致。
options=()
for crate in "${crates[@]}"; do
    options+=(--interface "$work/$crate.interface" --codegen-interface "$work/$crate.codegen-interface")
done
for step in interface codegen-interface; do
    "$rattle" "$step" --library-crates "$list" --crate-name game \
        --output "$work/game.$step" "${options[@]}" "$here/game/src/lib.rt"
done
"$rattle" object --library-crates "$list" --crate-name game \
    --output "$work/game.object" --baseline "${options[@]}" "$here/game/src/lib.rt"
echo "built game for windows"

# 引擎。
"$rattle" object --library-crates "$list" --crate-name crab \
    --output "$work/crab.object" --baseline "${options[@]}" \
    --interface "$work/game.interface" --codegen-interface "$work/game.codegen-interface" \
    "$here/host/src/main.rt"
echo "built crab object"

"$link_windows" link --unproved --target x86_64-windows --library-crates "$list" \
    --crate-name crab --output "$out/crab.exe" "$work/crab.object" \
    "$work"/core.object "$work"/global.object "$work"/os.object "$work"/access.object \
    "$work"/heap.object "$work"/alloc.object "$work"/std.object "$work/game.object"
echo "linked $out/crab.exe"
ls -la "$out"