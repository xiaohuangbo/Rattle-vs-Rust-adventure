# 钓蟹大冒险 · Rattle 版 网页客户端

纯前端、零依赖、零构建。引擎（Rattle 写的 HTTP 服务器）同源提供静态文件与 JSON API，
浏览器只负责渲染与输入。

## 跑起来

```
# 方式一：直接让引擎伺服（推荐）
#   引擎监听 127.0.0.1:8787，把 web/ 作为静态根，浏览器打开 http://127.0.0.1:8787/

# 方式二：本地随便起个静态服务器
python3 -m http.server 8080 --directory web
# 然后打开 http://127.0.0.1:8080/
# 此时 API 也是同源的，需要引擎也在 8080 上，或者用下面的 ?engine= 指过去
```

指向局域网里另一台机器上的引擎：

```
http://<本机>/index.html?engine=http://192.168.1.5:8787
```

`?engine=` 的值会去掉结尾的 `/` 后作为所有请求的前缀；不带这个参数就是同源。
跨域由引擎的 CORS 头解决，客户端直接 `fetch`，没有 JSONP。

## 文件

```
web/index.html          入口页面（一个 <canvas> + 一个 module script）
web/css/style.css       全屏画布 + 隐藏输入框样式
web/js/main.js          入口：装配 store / 渲染 / 输入 / 屏幕，主循环
web/js/api.js           HTTP 层：?engine= 前缀、form 编码、超时
web/js/store.js         状态仓库：请求、缓存、断线标记、本地切屏兜底
web/js/render.js        画布层：letterbox + 高 DPI、霓虹面板、螃蟹、旗帜、按钮、滑块
web/js/screens.js       每个 state.screen 画什么、哪些地方能点
web/js/input.js         鼠标 / 触摸 / 键盘
web/js/textfield.js     隐藏 <input>，负责中文输入法与移动端软键盘
web/js/i18n.js          文案解析优先级 + 兜底表
web/js/theme.js         逻辑分辨率、字体栈、配色
```

## 键盘

| 键 | 作用 |
| --- | --- |
| `Space` / `Enter` | 推进对话（打字机没打完时先补全）；其它屏幕 = 确认当前聚焦的按钮 |
| `1`–`9` | 战斗里打出手牌；奖励页选卡；模式页选环境 |
| `E` | 战斗里结束回合 |
| `Esc` | 返回（设置 / 图鉴 / 成就 / 联机 / 模式 / 结算 → 标题） |
| `S` | 打开设置 |
| `Tab` / 方向键 | 在可点区域之间移动焦点 |

鼠标与触摸：点按钮、点手牌、点对话框推进；音量条可拖；图鉴 / 成就可滚轮或拖动滚动。

## 画面

逻辑分辨率 1280×720，按窗口等比缩放并居中（letterbox），按 `devicePixelRatio` 设置
canvas 后备缓冲（上限 3×）。深色底 + 霓虹描边 + 扫描线 + 暗角。
字体全部是系统字体栈，不加载任何外部字体。

## 客户端期望的引擎字段（都是可选的，缺了也能跑）

引擎保证的字段之外，客户端还会**尽量**读下面这些。给了就用引擎的，不给就用兜底。

### 1. `state.ui`：界面文案袋（推荐）

键 → 字符串。客户端按这个优先级取文案：

```
state.ui[key] → state.labels[key] → state.strings[key] → state.i18n[key]
→ state.news[index] → 内置兜底表
```

键名（`ui.` 前缀）：

```
ui.gameTitle ui.continue ui.newGame ui.settings ui.back ui.retry
ui.offline ui.offlineHint ui.loading
ui.endTurn ui.save ui.load ui.login ui.logout ui.join ui.leave
ui.name ui.password ui.room
ui.lang ui.streamer ui.difficulty ui.volume ui.fullscreen
ui.dev ui.prod ui.modeDevDesc ui.modeProdDesc
ui.hidden ui.codex ui.achievements ui.reward ui.pickCard ui.toTitle
ui.online ui.peer ui.status ui.seen ui.caught
ui.turn ui.intent ui.block ui.energy ui.hp ui.coins ui.chapter
ui.on ui.off ui.cannotPlay ui.saved ui.loaded ui.victory ui.gameover
ui.log ui.streamerOn ui.streamerOff
```

`i18n.js` 里的 `FALLBACK_UI` 是**唯一**的字面文案兜底，只在引擎一个都没给时显示。
引擎提供 `state.ui` 之后这张表永远不会被读到，可以随时删掉。

### 2. `state.modes`：模式页的两张卡片

```json
"modes": [
  { "id": "dev",  "name": "开发环境", "desc": "敌人伤害降低三成，适合调试" },
  { "id": "prod", "name": "生产环境", "desc": "标准难度" }
]
```

缺省时用 `state.news[0..3]`（名字/说明/名字/说明）+ 兜底表。

### 3. `state.langNames`：语言自名

`["简体中文", "繁體中文", "English"]`。缺省时用内置自名（自名不属于界面翻译）。

### 4. `state.flags`：墙上的旗子

```json
"flags": [
  { "id": "prc", "name": "五星红旗", "painter": "prc", "white": false },
  { "id": "cpc", "name": "党旗",     "painter": "cpc", "white": false },
  { "id": "roc", "name": "中华民国国旗", "painter": "roc", "white": false },
  { "id": "dpp", "name": "民进党党旗", "painter": "dpp", "white": false }
]
```

`name` 是引擎按当前语言翻译好、**并且已经应用了主播模式**的结果
（主播模式打开时四项的 `name` 都是「白旗」/「White Flag」，`white` 为 `true`）。
客户端只认 `white` 和 `painter`，不自己判断、也不硬编码旗名。
`white: true` → 纯白旗（白底、灰杆、无图案）；否则按 `painter` 画不同颜色的抽象旗面。
画在剧情页舞台右上角和设置页底部。

### 5. `POST /api/goto`（可选）

```json
// body: screen=settings
// → 完整 state
```

引擎若实现它，切屏由引擎说了算；返回 404 时客户端自己在本地切屏
（设置 / 图鉴 / 成就 / 联机的数据本来就在 state 里，本地切屏不影响任何服务端动作）。

### 6. `POST /api/save` 的 `note`

```json
{ "ok": true, "path": "/home/.../save.json", "note": "存好了" }
```

`note` 是已翻译的提示，客户端直接弹出来；没有 `note` 时退回显示 `path`。

## 断线

任何请求 `fetch` 失败（连接被拒 / 超时 / 断网）→ 画布上盖一层浮层：
警告图标 + `state.log` 最后三条（取自上一份可用 state，缓存在 localStorage）
+ 一个「重试」按钮。HTTP 4xx/5xx 不算断线，只当作这次操作失败。

## 零依赖

- 没有 `package.json`、没有 `node_modules`、没有构建步骤、没有 CDN、没有外部字体。
- 只有 `<script type="module">` 的原生 ES2020 模块，浏览器直接加载。
- 螃蟹、旗帜、图标、按钮全部是 canvas 路径画的，没有一张图片。