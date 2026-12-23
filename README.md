# 钓蟹大冒险 · Rattle 版

> **读我。妈的。**

原版在 <https://cubk.cn/rust-adventure/>。这一版把它搬到 Rattle 引擎上，
外加两样原版没有的东西：**主播模式**和**三语切换**。

---

## 这他妈到底是什么

先说清楚，免得你打开源码以为我骗你。

**画面是原版自己的。一行没改。**

对，你没看错。`original/` 里躺着的就是 cubk 那份 Vue + three.js 前端，
连 `game-DGQ50V3O.js` 这个哈希后缀都没变。我只在它上面打了三针：

1. 注册文案对象（为了能切语言）
2. 注入运行时（语言 / 主播模式）
3. 把「语言」「主播模式」两个按钮塞进原版设置面板

**渲染层我他妈根本没碰。**

因为任何「用 Rattle 重写渲染」的说法，都是纯纯的封建迷信。 you 觉得换个语言
画面就能一模一样？那你换个语言，three.js 的 shader 会不会重编译？WebGL 的
状态机会不会漏一个 `depthWrite`？材质球的自定义 `onBeforeCompile` 你还记得几个？
你重写一遍试试，保证掉像素掉到你妈都不认识。

所以这一版的定位是：**引擎和规则用 Rattle 重写，画面用原版原样。**
想要像素级，唯一的路就是别动画面。就这么简单，就这么朴素，就这么不含蓄。

---

## 主播模式：白旗

开播的时候，C 语言那一关的四面旗——
一律换成**纯白旗**。

实现方式极其朴素：`yA` 是四面旗的画笔对象，3D 场景里 `bA()` 画旗子调的就是
`yA[k].paint`。我把 `paint` 包了一层：

```js
o[k].paint = function (e, t, n) {
  if (window.__streamer) { white(e, t, n); return; }   // 开播 → 纯白
  p(e, t, n);                                          // 否则原样
};
```

顺便把 `pe.flags.*` 的文案也换成「白旗」。
那属于是行为艺术了。

实测（`tools/shot.py` 驱动浏览器，离屏 canvas 取平均色）：

| 状态 | prc | cpc | roc | dpp |
| --- | --- | --- | --- | --- |
| 关 | (239,41,35) | (240,58,32) | (211,21,46) | (90,189,90) |
| 开 | (254,254,254) | (254,254,254) | (254,254,254) | (254,254,254) |

关的时候是红的红绿的绿，开的时候四面全白。**四面全白。** 你他妈告诉我这还能出什么事？

> 唯一没做的是游戏内祭坛的截图——祭坛要通关三个区域才到得了，我自动化跑不完。
> 但 `bA()` 调的就是被包过的那个 `paint`，机制是构造上成立的，不是我不敢截图。

---

## 三语：3261 条文案

设置里选 简体中文 / 繁體中文 / English，界面当场刷新。

- **繁中**：OpenCC `s2twp` 自动转。别问我为什么不用人工，人工转过来看见「蟹」
  和「 borrowed」混在一起会当场去世。
- **英文**：3261 条，28 块并行翻译。术语表是硬的：蟹=crab、护盾=Block、
  傲慢=Arrogance、重写=rewrite、内存安全祭坛=Memory Safety Altar、
  主播模式=Streamer Mode、白旗=plain white flag。

校验结果：**0 处占位符错配、0 处 HTML 标签错配**，残留中文只有 2 条——
按规则保留的文件路径（`C:\Users\cpp\Desktop\新建文件夹 (3)\` 这种，你翻它干嘛）。

切语言的时候还踩了个坑，特别典型：标题菜单在 `setup()` 里把 `c.items[e]`
**拷成了字符串**。你改 `c.items` 它不认，因为它早拷完了。改成 getter 惰性读取
加一个响应式 tick 才刷得动。

> lesson：Vue 里「把响应式对象的值拷出来」等于亲手杀死了响应式。
> 这事儿我他妈劝过自己一百遍。

---

## 素材：861 个文件，136MB

`original/assets/` 里 861 个文件、136MB，全部来自原版站点。抓取是三步：

```bash
python3 tools/extract_assets.py     # 从 bundle 静态提取种子清单
python3 tools/fetch_assets.py       # 抓种子 + 递归抓 glTF 的 .bin / textures
```

第一版抓完，进游戏卡在 boot，报错一堆。为什么？因为我他妈漏了一整轮。

漏了什么？`sky.hdr`（每个场景一张）、PBR 材质三件套（`color/normal/arm.webp`）、
`music/<组>/<段>.mp3`（128 首）、`max`/`restore` 图标、13 个真实音效。

怎么发现的？**在页面里挂了个 404 收集器，然后真他妈去玩了一遍。**

```js
addEventListener('error', e => { if (e.target?.src) window.__errs.push('res ' + e.target.src) }, true);
const _f = fetch; fetch = (...a) => _f(...a).then(r => { if (!r.ok) window.__errs.push('http ' + r.status + ' ' + a[0]); return r });
```

静态提取之所以漏，是因为这些东西的名字是**拼出来的**：

- `iO + 场景名 + '/sky.hdr'` —— 场景名在数组里
- `iO + 材质名 + '/color.webp'` —— 材质名是 `pbr()` 的参数
- `assets/music/${组}/${段}.mp3` —— 组和段都在 `pn` 表里

第二轮又揪出来一批，同样是拼出来的名字：

- `assets/relics/<id>.webp` —— **37 个依赖包图标**，`dn('relics', id)` 拼的，
  id 在 `Mf` 表里。第一次只抓到了 deepseek/copilot 两个，商店和 HUD 里全是空白
- `assets/weapons/mark.webp` —— `Jd` 表 `mark:` 字段
- `assets/win/ce-{process,load,save,add,clear}.png` —— Cheat Engine 小窗图标，
  `W0+e+`.png` 拼的
- `assets/stages/ultraman.glb` + 10 个 `ch2_bg_*/ch2_tile_*.glb` —— `loadSet()` 拼的
- `assets/crabs/crab_{ferris_back,dschan,priest,tank,zhu,zhu_l,indie,indie_mad,lwf,lwu,atm,gpt}.webp`
  —— `fn(e)` 拼的，名字散在 `oB`/`Qc`/`O2`/cast 表里
- `assets/snd/sewcrab.mp3` —— 剧情 `jingle:` 走 `rr()` 的真文件

第三轮把**卡牌卡面**补齐了：`Ul` 表里的卡牌不全是 `jl/Ml` 工厂造的，
还有 `zl/Rl/Wl/Pl` 和 `Object.assign(Ul,{...})` 追加的，按工厂名匹配一次漏了
103 张（`println`、`d_*`、`x_*`、`s_*`、`inj_*`、`fork_*`、`tab_*`、`hand_*`、
`ds_*`、`dk_*` 那批）。现在改成按「对象顶层键」直接切，189 个卡牌定义对应的
160 张卡面全部在盘（`dk_*` 用 `pic:` 复用别的图）。

> 顺便：`ch3/box_*.glb` 那组是死代码（`yL=[]`，live 上也 404），不用抓。
> `crab_ultraman.webp` live 上也没有——奥特曼是 `ultraman.glb` 3D 模型。
> 4 个道具（cardboard_box_01 等）没有独立 PBR 三件套，贴图内嵌在各自
> gltf 的 `textures/*.webp` 侧车里，递归抓取已经覆盖了。

正则看不到运行时拼出来的字符串。所以最后靠**真跑一遍**兜底：
图鉴（52 只蟹全渲染）+ 剧情 + 地图 + 商店，全程 0 个 404。

> 顺便一提：`V()` 那些音效是 WebAudio 现场合成的，没有文件。
> 只有 `s.play()` / `rr()` / `nr()` 走的是真文件。我第一次把 `V()` 的名字
> 全当成文件去抓，404 了 44 个，那叫一个喜感。

---

## 登录：设备码

原版点「用 GitHub 登录」会跳 `/api/auth/<provider>/start`。本地包没有真 OAuth，
所以做成设备码：

1. `GET /api/auth/<provider>/start` 生成 8 位一次性密钥，返回「等待领取」页，
   并 `window.open` 另开一页去领
2. `GET /auth/device/<key>` 凭密钥登录，**密钥用一次就废**
3. 等待页每秒轮询 `/api/me`，看到登录了就自动跳回游戏

引擎侧实现了原版前端的全部契约：`/api/me`、`/api/name`、`/api/save`、
`/api/join`、`/api/logout`、`/api/auth/*`、`/api/hall`。云端存档用 `rev` 做乐观锁。

> 为什么密钥要时间做种子？因为 `game.rng` 是**固定种子**（为了存档可复现），
> 拿它生成密钥会导致每次启动密钥都一样。我第一次就踩了，两次请求拿到同一个
> `WER6X9V9`，那感觉就像把家门钥匙刻在门把手上。

---

## 怎么跑

```bash
bazel build //host:crab            # 编引擎（同时检查全部证明）
./bazel-bin/host/crab --selftest   # 内容自检
./bazel-bin/host/crab --web original --port 8787 --save crab.save
```

浏览器打开 <http://127.0.0.1:8787/>。

### 打包好的版本

`dist/` 下三个包，每个约 102MB（素材占大头，你问我为什么这么大？因为像素级）。

| 文件 | 平台 |
| --- | --- |
| `diaoxiedazuozhan-1.0.0-linux-x86_64.tar.gz` | Linux x86_64，自带引擎 |
| `diaoxiedazuozhan-1.0.0-windows-x86_64.zip` | Windows x86_64，自带 `crab.exe` |
| `diaoxiedazuozhan-1.0.0-macos.tar.gz` | macOS，前端 + 启动脚本（**无本地引擎**） |

Linux / Windows 解压后双击 `启动游戏.sh` / `启动游戏.bat`。

### 在 macOS 上玩

Rattle 的后端只生成 x86_64 机器码，链接那一步只认 ELF 和 PE——
`link_windows` 对 `--target x86_64-macos` 的回答是 `unknown target`。
所以 macOS 上没有本地引擎可执行文件。两条路：

- 局域网里另有一台机器跑着引擎：`ENGINE=http://192.168.1.5:8787 ./启动游戏.command`
- 用 Docker 跑 Linux 引擎

前端本身与平台无关，任何浏览器都能跑。别问我为什么不在 macOS 上编，
我问了，它说 `unknown target`，然后就不理我了。

---

## 验证

`tools/shot.py` 用 Firefox 的 **WebDriver BiDi** 驱动页面：等加载、跑 JS、截图。

为什么不用 `firefox --headless --screenshot`？因为那个在 **load 事件**就按快门，
游戏这时候还他妈卡在 boot 画面「正在编译螃蟹……」。你截了个寂寞。

```bash
python3 tools/shot.py --url http://127.0.0.1:8787/ --out /tmp/a.png \
    --wait-js "!!!document.getElementById('boot')" --wait-ms 2000
```

已验证：boot 消失 → 标题画面 → 进游戏 → 账号对话框 → 登录全流程，
全程 **0 页面错误**；三语切换即时生效；主播模式四面旗变纯白。

> 踩过的坑：Firefox 162 的 `--remote-debugging-port` 开的是 **BiDi，不是 CDP**。
> 我按 CDP 写了一版，握手直接被拒。另外 `script.evaluate` 的 `awaitPromise`
> 是**必填**参数，你不传它给你 `invalid argument`，错误信息还TM不告诉你缺哪个。

---

## 已知限制

- **macOS 没有本地引擎**（Rattle 后端只出 x86_64 ELF/PE）。
- **多人联机只通了 HTTP 侧**。`/api/hall` 和 `/api/ws/<code>` 的 WebSocket
  房间同步没做。单机、账号、云存档是通的。
- **包体 102MB**。素材是原版原样的，你嫌大我还嫌大呢，鱼和熊掌，取决于你。
- **主播模式只做了机制级验证**，没有游戏内祭坛截图（要通关三个区域）。

---

## 目录

```
旮旯给木/      可验证核心（Rattle + AnTT 证明）
主人/      原生引擎（Rattle）
原神/  原版前端 + 全部素材（像素级的来源，别动）
阳具们/     抓取、注入、翻译、打包、验证脚本
参考资料/ 从 bundle 抽出来的结构化资料（文案表、场景、卡牌、旗帜……）
迪斯特/      三个平台的打包产物
荧幕照片/ 验证截图
```

---

## LICENSE

点主页底部「**非商业用途**」就行，弹出来就是。

`MIT + NO CLAUDE License (MITNC-1.0)`。全文在 `LICENSE`，也放在 `original/LICENSE`
由引擎直接伺服。

---

*由沈阳铜硼钾科技有限公司出品。QQ交流群：858714745。非商业用途。*


[![powered by dsh](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
