# 钓蟹大冒险 · Rattle 版

> **读我。妈的。**

原版在 <https://cubk.cn/rust-adventure/>。这一版把它搬到 Rattle 引擎上，
并且跟上了它的新版本：**加密资源包**、**多人房间**、**在线聊天**。

---

## 这他妈到底是什么

先说清楚，免得你打开源码以为我骗你。

**画面是原版自己的。一行没改。**

对，你没看错。`original/` 里躺着的就是 cubk 那份 Vue + three.js 前端，
连 `game-BGYJVL81.js` 这个哈希后缀都是它自己的。我只在它上面打了四针：

1. 注册文案对象（为了能切语言）
2. 注入运行时（语言切换 + LICENSE 弹窗）
3. 把「语言」按钮塞进原版设置面板
4. 剧情里两处 `JavaScript` 改成 `Rattle CN`

**渲染层我他妈根本没碰。**

因为任何「用 Rattle 重写渲染」的说法，都是纯纯的封建迷信。you 觉得换个语言
画面就能一模一样？那你换个语言，three.js 的 shader 会不会重编译？WebGL 的
状态机会不会漏一个 `depthWrite`？材质球的自定义 `onBeforeCompile` 你还记得几个？
你重写一遍试试，保证掉像素掉到你妈都不认识。

所以这一版的定位是：**引擎和规则用 Rattle 重写，画面用原版原样。**
想要像素级，唯一的路就是别动画面。就这么简单，就这么朴素，就这么不含蓄。

---

## 新版跟上了什么

原版这波更新不是一般的大，是**换了一套资源分发方式**。

### 1. 资源塞进加密包了

以前素材是一个个 `.webp` / `.glb` 直接躺在 `assets/` 下，`curl` 一下就有了。
现在大部分（stages 的模型、贴图、卡牌、螃蟹、遗物）被打进 **440 个 `.pak`**，
用 **AES-GCM** 加密，密钥放在清单 `packs/index-*.json` 的 `key` 字段里，
运行时用 WebCrypto 解。

`original/packs/` 里现在躺着 **224MB / 440 个 .pak**，全量校验过，一个不差。
上游再更新时跑 `python3 tools/sync_packs.py`：拉新清单、下新增包、删下线包、逐个校验尺寸，一步到位。

清单 `scenes` 里的 1450 个素材（第三章模型、alameda 过场视频、ch3sky、boom 帧、困难模式 op_* 卡牌、x_* 视频、ch3ops、新蟹图/圣物/音效等）也已全部以散文件同步到 `original/assets/`，本地引擎不依赖 pack 懒加载也能直接命中。
更新原版后跑一次 `python3 tools/sync_assets.py` 就能把缺的补齐（`--check` 只检查不下载）。

你可能会问：密钥都给你了，加密有个屁用。
对，有个屁用，一眼丁真鉴定为溜溜梅网络架构。但这就是原版的架构，我们照搬，不然它前端不认。

### 2. 文案被凯撒加密了

新版 bundle 里 5754 处中文文案长这样（12-25 起外面还包了一层上游原生繁中转换器 `t(g(密文,7321))`）：

```js
u(`檙錗欥濚櫃餔`, 7321)
```

`u` 是个移位函数：CJK 区间按 20902 取模移位，ASCII 字母按 26 移位。
解出来是「一百二十个类」。

**为什么要管这个？** 因为我们的 i18n 要按「简体原文」建索引。
原文在源码里是密文，不解开就一条也匹配不上。

所以加了个 `tools/decode_bundle.py`：把 `u(密文,7321)` 现场解成明文模板串，
再喂给抽取器。5754 处，一处不落（双层壳一起剥）。

## 多人游戏 + 在线聊天

这是这次的重点，也是原版新加的。

### 协议长什么样

原版有**两条** WebSocket 链路：

| 链路 | 路径 | 干什么 |
| --- | --- | --- |
| 大厅 | `/api/hall` | 在线列表、大厅聊天 |
| 房间 | `/api/ws/<房间号>` | 座位、准备、开始、踢人、对局消息中继 |

外加几个 REST：

```
GET  /api/me          我是谁（id/name/face/credit）
POST /api/name        起昵称
POST /api/face        换头像
POST /api/join        加入房间 {code}
POST /api/room        创建房间 {mode} → {code}
POST /api/save        存云端（带 rev 乐观锁）
POST /api/logout      登出
```

### 我们怎么实现的

`host/src/ws.rt`，手写的 WebSocket 服务端。

Rattle 的 std 里**没有 SHA1，也没有 Base64**，握手又绕不开，所以两个都手写了。
SHA1 第一版还溢出了（`u32` 加法），改成 `wrapping_add` 才过。

帧编解码也手写：掩码、126/127 扩展长度、分片、ping/pong、close，全在。

状态机在 `World` 里：房间、座位、房主、准备、开局、踢人、聊天历史。
对局事件（`live`/`roll`/`go`/`set`/`skips`/`zap`/`fried` 那些整包数组）
原样在座位之间中继——权威在客户端各自算，跟原版一致。

### 实测

两个 headless Firefox 标签页，同一个房间：

```
房间 GPMEN7
  crab-10  房主      ← A
  crab-11            ← B
A 看到「开始」，B 看到「准备」     ← 权限对
B 发「来自 B 的问候」→ A 和 B 都收到
```

房间聊天、大厅列表、踢人、开始，全部双向同步，零报错。

---

## 账号和多人房间：走官方服务器

这一版不 mock 后端了。账号、房间、聊天全部走 **cubk.cn 的官方后端**。

![架构与登录流程](docs/architecture.png)

### 为什么中间要有个 Python 代理

官方只认 `Origin: https://cubk.cn`：

```
Origin: http://127.0.0.1:8787  ->  403 {"error":"origin"}
Origin: https://cubk.cn        ->  200 / 101
```

所以本地页面不能直连官方，必须有人替我们把 Origin 换掉。

**Rattle 引擎干不了这活**：它的 `std` 里没有 TLS，`std::process` 也只有
`exit` / `id`，起不了 curl。所以拆成两段：

```
浏览器 ──明文──> Rattle 引擎 ──明文──> upstream.py ──TLS──> cubk.cn
                    (静态 + 转发)        (TLS + Origin 伪装)
```

引擎只做明文转发，TLS 和 Origin 伪装都在 `upstream.py` 里。

### 三条链路

| 链路 | 路径 | 说明 |
| --- | --- | --- |
| REST | `/api/*` | 转发到官方，带 `Origin: https://cubk.cn` |
| 大厅 WS | `/api/hall` | 帧级桥，在线列表 + 大厅聊天 |
| 房间 WS | `/api/ws/<房间号>` | 帧级桥，座位 / 准备 / 对局中继 |

实测（未经任何修改的官方后端）：

```
/api/me        -> {"me":null,"ways":["google","github"]}
/api/hall WS   -> {"t":"list","total":40,...}     40 人在线
```

### 登录：自动捕获，不用手动粘

官方会话是 cookie，OAuth 回调固定跳回 cubk.cn，本地没法从网络层截获。
但**浏览器自己能读**——用调试协议就行：

| 浏览器 | 协议 | 方法 |
| --- | --- | --- |
| Firefox | WebDriver BiDi | `storage.getCookies` |
| Chrome / Edge / Brave | DevTools (CDP) | `Storage.getCookies` |

两者都能读**全部** cookie，包括 `HttpOnly` 的——而 `HttpOnly` 正是
`document.cookie` 读不到、油猴脚本也拿不到的那种。

打开 <http://127.0.0.1:8787/connect>，三种方式任选：

| 方式 | 适用 | 说明 |
| --- | --- | --- |
| **自动捕获** | 最稳 | 开一个浏览器窗口，在里面登录，Python 读 cookie |
| **读本机浏览器** | 最快 | 你已经在 Firefox 登录过 cubk.cn，直接从 `cookies.sqlite` 读 |
| **手动粘贴** | 兜底 | F12 → Cookies → 复制会话 cookie 粘回去 |

都不需要 MITM，不需要装 CA，不需要改系统代理。

登录完会自动跳回 `http://127.0.0.1:8787/`（游戏本体），不是 8788。

cookie 存在 **`~/.config/crab-adventure/upstream.json`**（用户级，不跟安装目录走）。
仓库副本、`dist/` 副本、解压出来的包，读的都是同一份——换目录不用再配一次。
想换位置：设 `CRAB_STATE` 环境变量。

页面上的「当前状态」会拿 cookie 真打一次官方 `/api/me`：

- 显示「已登录：xxx」= cookie 有效
- 显示「官方说没登录」= cookie 失效或不对，重新捕获一次

（cookie 会过期，这不是 bug。）

### 没有 Python 怎么办

启动脚本会检测 `python3`：

- **有** → 起代理，走官方后端
- **没有** → 退回本地模式（离线单人，账号和房间是本地模拟的）

Windows 上同理，检测 `python`。

---

## 三语切换

设置面板里那个「简体中文 / 繁體中文 / English」按钮。

| 语言 | 标题 | 菜单 |
| --- | --- | --- |
| 简体中文 | 钓蟹大冒险 | 新的冒险 / 多人游戏 / 账号 |
| 繁體中文 | 釣蟹大冒險 | 新的冒險 / 多人遊戲 / 帳號 |
| English | Crab Adventure | New Adventure / Multiplayer / Account |

词条 **4476 条**，英文 **0 缺口**。

繁中走 OpenCC `s2twp`，英文走蜂群翻译（12+9 块并行，术语表统一口径：
护盾=Block、傲慢=Arrogance、重写=rewrite、灼伤=Scorch、辟谣=Debunk）。

顺便说一句，翻译过程里发现开发者埋了个彩蛋：有段文案是 UTF-8 被按 GBK 解码的
乱码，解出来是骂翻译者的话。我们按还原后的语义翻了，键保持乱码原样。
**够阴间，但respect。**

---

## 怎么跑

### Linux

```bash
tar xzf diaoxiedazuozhan-1.0.0-linux-x86_64.tar.gz
cd 钓蟹大冒险
./启动游戏.sh
```

脚本会自动起官方代理（有 python3 的话），然后开引擎。
第一次玩先去 <http://127.0.0.1:8787/connect> 配一下 cookie。

### Windows

```bat
启动游戏.bat
```

（`.bat` 是 CRLF，别用 LF 打包，`cmd.exe` 会报错。这个坑踩过。）

### macOS

Rattle 后端目前只出 Linux/Windows 的机器码，macOS 包没有原生引擎。
两种玩法：

```bash
# 1) 局域网里另有一台机器跑着引擎
ENGINE=http://192.168.1.5:8787 ./启动游戏.command

# 2) 用 Docker 跑 Linux 引擎
```

### 从源码

```bash
bazel build //host:crab
./bazel-bin/host/crab --port 8787 --web original --save crab.save
```

然后浏览器打开 <http://127.0.0.1:8787/>。

---

## 目录

```
原神/          原版前端 + 全部素材（一行没改，只打补丁）
  脚刹/              game-BGYJVL81.js 等
  包包/           440 个加密 .pak（224MB）
  产业/          直链素材（卡牌 305、螃蟹 190、音乐 220、CrabHei 字体…）
主人/              Rattle 引擎（HTTP + WebSocket + 账号 + 存档）
  国内漏洞响应平台/网页套接字.rt        WebSocket：大厅 + 房间
  国内漏洞响应平台/情况.rt     REST + 游戏状态
旮旯给木/              游戏规则（带合约和证明）
阳具们/             抓取 / 补丁 / 打包 / 截图
测量两点之间的距离和角度/              三个平台的包
```

---

## 一键发布（GitHub Actions）

仓库自带 `.github/workflows/release.yml`：**Actions 页面 → 「构建并发布」→ Run workflow**，
几分钟后三个平台的压缩包自动出现在 GitHub Release。

- 版本号 `YY-MM-DD-N`（上海时区），同一天多次构建 N 递增：`26-12-25-1` → `26-12-25-2` → 隔天 `26-12-26-1`。
- CI 不需要 bazel/rattle 工具链：引擎二进制随仓库走（`bin/crab.linux-x86_64` + `bin/crab.exe`）。
  **本地重编引擎后记得拷回 bin/ 再提交**，否则发布的是旧引擎：
  ```bash
  bazel build //host:crab
  cp -L bazel-bin/host/crab bin/crab.linux-x86_64
  bash tools/build_windows.sh && cp dist/windows/crab.exe bin/crab.exe
  ```
- 可选输入「发布说明」，会附加在 Release 正文。

---

## 已知边界

- **macOS 没有原生引擎**，只能连别人的或用 Docker。
- **账号走官方**，但 cookie 要手动粘一次（OAuth 回调固定跳 cubk.cn，本地截获不了）。
- **没有 Python 时退回本地模式**，账号和房间是本地模拟的。
- **paks 的密钥是公开的**（就在清单里），加密只是原版的架构选择，不是安全措施。

---

## 最后

这版最他妈别扭的地方，是明明可以把渲染重写一遍然后自称「复刻」，
但那样一定会掉像素。

所以老老实实把原版前端原样放着，只在外面包一层引擎。
丑是丑了点，但**像素是对的**。

就这样。
