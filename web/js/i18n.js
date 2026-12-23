// 文案解析。
//
// 原则：界面上出现的每一个字都来自引擎返回的 state JSON。
// 解析优先级：
//   1. state.ui[key]        引擎的界面文案袋（推荐引擎提供，见 README）
//   2. state.labels[key]    兼容别名
//   3. state.strings[key]   兼容别名
//   4. state.i18n[key]      兼容别名
//   5. state.news[index]    引擎按屏幕给出的字符串袋（原游戏就是这么用的）
//   6. FALLBACK_UI[key]     兜底：仅当引擎一个都没给时才显示
//
// FALLBACK_UI 是唯一允许出现的字面文案，用途是「引擎还没写完 / 接口还没接上」时
// 界面不出现裸键名。引擎一旦提供 state.ui，这张表永远不会被读到。
// 另外两处非自然语言字面量：state.lang 对应的语言自名（LANG_LABELS）与
// 图鉴未解锁掩码（state.ui['ui.hidden'] 兜底 '???'，需求里明确要求的）。

export const LANG_TAGS = ['zh-Hans', 'zh-Hant', 'en'];

// 语言自名：三种语言下都写自己语言的名字，不属于界面文案翻译。
export const LANG_LABELS = ['简体中文', '繁體中文', 'English'];

// 兜底界面文案（简中 / 繁中 / 英文）。引擎提供 state.ui 后不再使用。
const FALLBACK_UI = {
  'ui.gameTitle': ['钓蟹大冒险', '釣蟹大冒險', 'Crab Fishing Adventure'],
  'ui.continue': ['继续冒险', '繼續冒險', 'Continue'],
  'ui.newGame': ['新的冒险', '新的冒險', 'New Game'],
  'ui.settings': ['设置', '設定', 'Settings'],
  'ui.back': ['返回', '返回', 'Back'],
  'ui.retry': ['重试', '重試', 'Retry'],
  'ui.offline': ['连不上引擎', '連不上引擎', 'Engine unreachable'],
  'ui.offlineHint': [
    '请确认引擎已在 127.0.0.1:8787 启动',
    '請確認引擎已在 127.0.0.1:8787 啟動',
    'Make sure the engine is listening on 127.0.0.1:8787',
  ],
  'ui.loading': ['加载中', '載入中', 'Loading'],
  'ui.endTurn': ['结束回合', '結束回合', 'End Turn'],
  'ui.save': ['保存', '儲存', 'Save'],
  'ui.load': ['读取', '讀取', 'Load'],
  'ui.login': ['登录', '登入', 'Log in'],
  'ui.logout': ['注销', '註銷', 'Log out'],
  'ui.join': ['加入', '加入', 'Join'],
  'ui.leave': ['离开', '離開', 'Leave'],
  'ui.name': ['名字', '名字', 'Name'],
  'ui.password': ['密码', '密碼', 'Password'],
  'ui.room': ['房间', '房間', 'Room'],
  'ui.lang': ['语言', '語言', 'Language'],
  'ui.streamer': ['主播模式', '主播模式', 'Streamer mode'],
  'ui.difficulty': ['难度', '難度', 'Difficulty'],
  'ui.volume': ['音量', '音量', 'Volume'],
  'ui.fullscreen': ['全屏', '全螢幕', 'Fullscreen'],
  'ui.dev': ['开发环境', '開發環境', 'Dev'],
  'ui.prod': ['生产环境', '生產環境', 'Prod'],
  'ui.modeDevDesc': [
    '敌人伤害降低三成，适合调试',
    '可以降低敌人伤害，适合调试',
    'Enemies deal 30% less damage',
  ],
  'ui.modeProdDesc': ['标准难度', '標準難度', 'Standard difficulty'],
  'ui.hidden': ['???', '???', '???'],
  'ui.codex': ['图鉴', '圖鑑', 'Codex'],
  'ui.achievements': ['成就', '成就', 'Achievements'],
  'ui.reward': ['奖励', '獎勵', 'Reward'],
  'ui.pickCard': ['选一张', '選一張', 'Pick one'],
  'ui.toTitle': ['回到标题', '回到標題', 'Back to title'],
  'ui.online': ['联机', '連線', 'Online'],
  'ui.peer': ['对手', '對手', 'Opponent'],
  'ui.status': ['状态', '狀態', 'Status'],
  'ui.seen': ['见过', '見過', 'Seen'],
  'ui.caught': ['钓到', '釣到', 'Caught'],
  'ui.turn': ['回合', '回合', 'Turn'],
  'ui.intent': ['意图', '意圖', 'Intent'],
  'ui.block': ['格挡', '格擋', 'Block'],
  'ui.energy': ['能量', '能量', 'Energy'],
  'ui.hp': ['生命', '生命', 'HP'],
  'ui.coins': ['金币', '金幣', 'Coins'],
  'ui.chapter': ['章', '章', 'Ch.'],
  'ui.on': ['开', '開', 'On'],
  'ui.off': ['关', '關', 'Off'],
  'ui.cannotPlay': ['费用不足', '費用不足', 'Not enough energy'],
  'ui.saved': ['已保存', '已儲存', 'Saved'],
  'ui.loaded': ['已读取', '已讀取', 'Loaded'],
  'ui.victory': ['通关', '過關', 'Victory'],
  'ui.gameover': ['失败', '失敗', 'Game over'],
  'ui.log': ['日志', '日誌', 'Log'],
  'ui.streamerOn': [
    '已开启：旗帜一律画成纯白旗',
    '已開啟：旗帜一律画成纯白旗',
    'On: every flag renders as a plain white flag',
  ],
  'ui.streamerOff': [
    '已关闭：旗帜按原样显示',
    '已關閉：旗帜按原样显示',
    'Off: flags render as usual',
  ],
};

export function langTag(lang) {
  const i = Number(lang);
  return LANG_TAGS[Number.isInteger(i) && i >= 0 && i < 3 ? i : 0];
}

function bagValue(bag, key) {
  if (!bag || typeof bag !== 'object') return null;
  const v = bag[key];
  return typeof v === 'string' && v.length > 0 ? v : null;
}

/**
 * 取一条界面文案。
 * @param {object|null} state 引擎返回的状态
 * @param {string} key 文案键，如 'ui.retry'
 * @param {number} [index] 允许从 state.news[index] 兜底时的下标
 * @returns {string}
 */
export function pick(state, key, index) {
  const bags = [state && state.ui, state && state.labels, state && state.strings, state && state.i18n];
  for (const bag of bags) {
    const v = bagValue(bag, key);
    if (v !== null) return v;
  }
  if (typeof index === 'number' && state && Array.isArray(state.news)) {
    const v = state.news[index];
    if (typeof v === 'string' && v.length > 0) return v;
  }
  const row = FALLBACK_UI[key];
  if (row) {
    const lang = Number(state && state.lang) || 0;
    return row[lang] || row[0];
  }
  return key;
}

/** pick 的短名，屏幕代码里到处都是。 */
export function t(state, key, index) {
  return pick(state, key, index);
}

/** 语言自名（三种语言下都写自名）。引擎给了 state.langNames 就用引擎的。 */
export function langLabel(state, i) {
  const names = state && state.langNames;
  if (Array.isArray(names) && typeof names[i] === 'string' && names[i]) return names[i];
  return LANG_LABELS[i] || LANG_LABELS[0];
}