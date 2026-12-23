// 主题：逻辑分辨率、字体栈、配色。
// 零依赖：字体全部是系统字体栈，不加载任何外部字体文件。

export const W = 1280;
export const H = 720;

// 中文字体栈（系统字体）
export const FONT_ZH =
  '"Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", sans-serif';
// 等宽字体栈（系统字体）
export const FONT_MONO = '"JetBrains Mono", Consolas, monospace';

// 配色：深色底 + 霓虹描边 + 终端感
export const C = {
  bg: '#04060b',
  bg2: '#070d18',
  panel: 'rgba(8, 16, 28, 0.82)',
  panelSolid: '#0a1424',
  panelSoft: 'rgba(12, 24, 40, 0.55)',
  line: 'rgba(56, 245, 255, 0.22)',
  cyan: '#38f5ff',
  cyanDim: '#1b7f8c',
  magenta: '#ff3ea5',
  amber: '#ffd166',
  green: '#5dff9f',
  red: '#ff5c5c',
  violet: '#a97bff',
  text: '#dff6ff',
  textDim: '#7d93a8',
  textFaint: '#4a5d70',
  white: '#ffffff',
  flagPole: '#9aa4b2',
  flagPoleDark: '#5d6673',
};

// 螃蟹的色相表：图鉴 24 只、cast、敌人各自取一个稳定色相
export const CRAB_HUES = [
  190, 8, 42, 150, 268, 320, 205, 96, 12, 220, 340, 55, 175, 285, 25, 130,
  250, 355, 70, 200, 300, 45, 160, 235,
];

export function crabHue(i) {
  const n = CRAB_HUES.length;
  return CRAB_HUES[((i % n) + n) % n];
}

// 键盘提示条上的键名（键名不是游戏文案，是按键本身的名字）
export const KEYCAPS = ['SPACE', 'ENTER', '1-9', 'E', 'ESC', 'S'];