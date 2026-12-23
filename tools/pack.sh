#!/usr/bin/env bash
# 打包：把 Rattle 引擎 + 原版前端（original/）组装成三个平台的压缩包。
#
# 像素级复刻的关键：original/ 里就是原版自己的 three.js + Vue 代码和全部素材，
# 一点没改（只打了 i18n / 主播模式的补丁）。所以包体比较大（~115MB 素材）。
#
# 用法：tools/pack.sh
set -euo pipefail

here=$(cd "$(dirname "$0")/.." && pwd)
dist=$here/dist
stage=$here/build/stage
rm -rf "$stage"
mkdir -p "$dist" "$stage"

NAME=钓蟹大冒险
VER=1.0.0

linux_bin=$here/bazel-bin/host/crab
[ -x "$linux_bin" ] || { echo "先跑 bazel build //host:crab"; exit 1; }
[ -d "$here/original" ] || { echo "缺 original/，先跑 tools/fetch_original.py + tools/fetch_assets.py"; exit 1; }

assemble() {
    local dir=$1
    mkdir -p "$dir/$NAME"
    cp -r "$here/original" "$dir/$NAME/original"
    cp "$here/README.md" "$dir/$NAME/README.md" 2>/dev/null || true
}

# ---------------------------------------------------------------- Linux
lin=$stage/linux
assemble "$lin"
cp "$linux_bin" "$lin/$NAME/crab"
chmod +x "$lin/$NAME/crab"
cat > "$lin/$NAME/启动游戏.sh" <<'SH'
#!/usr/bin/env bash
# 钓蟹大冒险 · Rattle 版
set -e
cd "$(dirname "$0")"
PORT=${PORT:-8787}
echo "正在启动引擎……"
./crab --port "$PORT" --web original --save "${SAVE:-crab.save}" &
PID=$!
trap 'kill $PID 2>/dev/null || true' EXIT
sleep 0.6
URL="http://127.0.0.1:$PORT/"
echo "在浏览器里打开 $URL"
if command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL" >/dev/null 2>&1 || true
elif command -v sensible-browser >/dev/null 2>&1; then sensible-browser "$URL" >/dev/null 2>&1 || true
fi
wait $PID
SH
chmod +x "$lin/$NAME/启动游戏.sh"
(cd "$lin" && tar czf "$dist/diaoxiedazuozhan-${VER}-linux-x86_64.tar.gz" "$NAME")
echo "linux  -> $dist/diaoxiedazuozhan-${VER}-linux-x86_64.tar.gz"

# ---------------------------------------------------------------- Windows
win=$stage/windows
assemble "$win"
mkdir -p "$win/$NAME"
if [ -f "$dist/windows/crab.exe" ]; then
    cp "$dist/windows/crab.exe" "$win/$NAME/crab.exe"
else
    echo "!! 没有 dist/windows/crab.exe，先跑 tools/build_windows.sh"
fi
cat > "$win/$NAME/启动游戏.bat" <<'BAT'
@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PORT=8787
echo 正在启动引擎……
start "" /b crab.exe --port %PORT% --web original --save crab.save
timeout /t 1 >nul
start "" "http://127.0.0.1:%PORT%/"
echo 引擎在 http://127.0.0.1:%PORT/ 上跑着，关掉这个窗口就会停。
pause
BAT
# 关键：Windows 的 cmd.exe 解析 .bat 要求 CRLF 换行；LF 会导致 "不是内部或外部命令" 一类的报错。
sed -i 's/\r$//; s/$/\r/' "$win/$NAME/启动游戏.bat"
grep -q $'\r' "$win/$NAME/启动游戏.bat" || { echo "!! 启动游戏.bat 还是 LF"; exit 1; }
# zip 是“更新”语义：不先删会把上一轮的旧条目（已删除的文件）留在包里。
rm -f "$dist/diaoxiedazuozhan-${VER}-windows-x86_64.zip"
(cd "$win" && zip -qr "$dist/diaoxiedazuozhan-${VER}-windows-x86_64.zip" "$NAME")
echo "windows-> $dist/diaoxiedazuozhan-${VER}-windows-x86_64.zip"

# ---------------------------------------------------------------- macOS
mac=$stage/macos
assemble "$mac"
cat > "$mac/$NAME/启动游戏.command" <<'SH'
#!/usr/bin/env bash
# macOS 版：Rattle 后端目前只出 Linux/Windows 的机器码，所以这里没有本地引擎。
# 两种玩法：
#   1) 局域网里另有一台机器跑着引擎：ENGINE=http://192.168.1.5:8787 ./启动游戏.command
#   2) 用 Docker 跑 Linux 引擎
set -e
cd "$(dirname "$0")"
ENGINE=${ENGINE:-}
if [ -z "$ENGINE" ]; then
    echo "没有指定引擎。"
    echo "  ENGINE=http://<某台跑着引擎的机器>:8787 ./启动游戏.command"
    echo "或者按 README.md 里「在 macOS 上玩」那一节用 Docker 跑 Linux 引擎。"
    read -n 1 -s -r -p "按任意键退出……"
    exit 1
fi
URL="$ENGINE/"
echo "在浏览器里打开 $URL"
open "$URL" || true
SH
chmod +x "$mac/$NAME/启动游戏.command"
(cd "$mac" && tar czf "$dist/diaoxiedazuozhan-${VER}-macos.tar.gz" "$NAME")
echo "macos  -> $dist/diaoxiedazuozhan-${VER}-macos.tar.gz"

echo
ls -la "$dist"
