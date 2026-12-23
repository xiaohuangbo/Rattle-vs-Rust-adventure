#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给原版打包后的 js 打补丁（幂等：源永远是 .orig.js）。

 patches:
  1. 每个顶层文案对象后面插 __reg("名字", 名字)，运行时才能改它们；
  2. 开头插入运行时：语言切换（简中/繁中/English）+ 主播模式（白旗）+ 设置项持久化；
  3. Settings 组件的 extra 按钮支持 [标签, 动作, 不关闭] 三项式，标签可以是函数（随语言实时刷新）；
  4. FA.settings 用 __extra() 把「语言」「主播模式」两个按钮塞进原版设置面板；
  5. 四面旗子的画笔包一层，主播模式打开时画纯白旗。

用法：python3 tools/patch_bundle.py
输出：original/js/game-DGQ50V3O.patched.js 和 original/js/game-DGQ50V3O.js（服务用的那份）
"""
import json
import sys
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 源永远是未打补丁的原版，保证幂等：重复跑不会叠补丁。
SRC = os.path.join(HERE, 'original', 'js', 'game-DGQ50V3O.orig.js')
DST = os.path.join(HERE, 'original', 'js', 'game-DGQ50V3O.patched.js')
SERVED = os.path.join(HERE, 'original', 'js', 'game-DGQ50V3O.js')

CJK = re.compile(r'[\u4e00-\u9fff]')

# 剧情文本改动：把 JavaScript 换成 Rattle CN。
# 只动叙事文本（结局对白、工程报告），不动技术标识（卡牌 id、仓库语言标签）。
STORY_EDITS = [
    ('用 JavaScript 写的。', '用 Rattle CN 写的。'),
    ('JavaScript 和 Vue 代码', 'Rattle CN 和 Vue 代码'),
]

RUNTIME = r'''
(function(){
  var objs=[], orig=[], names={};
  window.__reg=function(n,o){
    if(o && typeof o==='object' && objs.indexOf(o)<0){
      objs.push(o); orig.push(JSON.parse(JSON.stringify(o))); names[n]=o;
    }
    return o;
  };
  var SK='crab-i18n-v1';
  function load(){ try{ return JSON.parse(localStorage.getItem(SK)||'{}'); }catch(e){ return {}; } }
  function save(){ try{ localStorage.setItem(SK, JSON.stringify({lang:window.__lang, streamer:window.__streamer})); }catch(e){} }
  var boot=load();
  window.__lang = (boot.lang===1||boot.lang===2) ? boot.lang : 0;
  window.__streamer = !!boot.streamer;
  window.__names=names;
  function tr(v,lang){
    var m=window.__I18N; if(!m) return v;
    var e=m[v]; if(!e) return v;
    return lang===1?e[0]:(lang===2?e[1]:v);
  }
  window.__tr=tr;
  window.__tick=function(){ var t=window.__settingsTick; if(t) t.value++; };
  window.__applyLang=function(lang){
    window.__lang=lang;
    for(var i=0;i<objs.length;i++){
      (function walk(dst,src){
        for(var k in src){
          var v=src[k];
          if(typeof v==='string'){ dst[k]=tr(v,lang); }
          else if(v && typeof v==='object'){
            if(!dst[k] || typeof dst[k]!=='object') dst[k]=Array.isArray(v)?[]:{};
            walk(dst[k],v);
          }
        }
      })(objs[i],orig[i]);
    }
    var b=document.getElementById('boot');
    if(b && b.lastChild && b.lastChild.nodeType===3){ b.lastChild.nodeValue=tr('正在编译螃蟹……',lang); }
    document.title=tr('钓蟹大冒险',lang);
    if(window.__streamer) window.__whiteFlags();
    save(); window.__tick();
    if(window.__langTick) window.__langTick.value++;
  };
  window.__whiteFlags=function(){
    var pe=names['pe'];
    if(pe && pe.flags){ pe.flags.prc='白旗'; pe.flags.cpc='白旗'; pe.flags.roc='白旗'; pe.flags.dpp='白旗'; }
  };
  window.__restoreFlags=function(){
    var pe=names['pe'];
    if(pe && pe.flags){ pe.flags.prc='五星红旗'; pe.flags.cpc='党旗'; pe.flags.roc='中华民国国旗'; pe.flags.dpp='民进党党旗'; }
  };
  window.__setStreamer=function(on){
    window.__streamer=!!on;
    if(on) window.__whiteFlags(); else window.__restoreFlags();
    save(); window.__tick();
  };
  // 设置面板的额外按钮：[标签(可为函数), 动作, 不关闭面板]
  // 标签尽量短：底部一排按钮要挤进 520px 的对话框里。
  window.__extra=function(arr){
    var LANGS=['简体中文','繁體中文','English'];
    var L=function(z){ return tr(z, window.__lang); };
    var out=[
      [function(){ return L(LANGS[window.__lang]||LANGS[0]); },
       function(){ window.__applyLang((window.__lang+1)%3); }, true],
      [function(){ return L('主播模式')+':'+(window.__streamer?L('开'):L('关')); },
       function(){ window.__setStreamer(!window.__streamer); }, true]
    ];
    return out.concat(arr||[]);
  };
  // 启动即应用存档里的语言/主播模式
  window.__bootApply=function(){
    if(window.__lang) window.__applyLang(window.__lang);
    if(window.__streamer) window.__setStreamer(true);
  };
  // 点主页底部「非商业用途」弹出本项目 LICENSE。
  window.__showLicense=function(){
    if(window.__licenseOverlay){ window.__licenseOverlay.remove(); window.__licenseOverlay=null; return; }
    var ov=document.createElement('div');
    ov.style.cssText='position:fixed;inset:0;z-index:9000;background:#0008;place-content:center;justify-items:center;display:grid';
    var box=document.createElement('div');
    box.style.cssText='background:#f7f8fa;border:1px solid #b9bdc9;border-radius:8px;width:min(780px,92vw);max-height:82vh;display:flex;flex-direction:column;box-shadow:0 14px 44px #00000052;overflow:hidden';
    var head=document.createElement('div');
    head.style.cssText='display:flex;align-items:center;height:40px;padding:0 12px;border-bottom:1px solid #ebecf0;flex:0 0 auto';
    var h=document.createElement('h2');
    h.textContent='LICENSE';
    h.style.cssText='flex:1;margin:0 0 0 8px;font:600 13px/1 Inter,Microsoft YaHei UI,sans-serif;color:#000';
    var x=document.createElement('button');
    x.textContent='\u00d7';
    x.setAttribute('aria-label','关闭');
    x.style.cssText='width:32px;height:32px;border:0;background:none;font-size:20px;line-height:1;cursor:pointer;color:#666';
    x.onclick=function(){ ov.remove(); window.__licenseOverlay=null; };
    head.append(h,x);
    var pre=document.createElement('pre');
    pre.style.cssText='margin:0;padding:16px 20px;overflow:auto;font:12px/1.65 Consolas,Monaco,monospace;white-space:pre-wrap;color:#1b1f3b;flex:1 1 auto';
    pre.textContent='\u52a0\u8f7d\u4e2d\u2026\u2026';
    box.append(head,pre);
    ov.append(box);
    ov.onclick=function(e){ if(e.target===ov){ ov.remove(); window.__licenseOverlay=null; } };
    document.body.append(ov);
    window.__licenseOverlay=ov;
    fetch('/LICENSE').then(function(r){ return r.text(); }).then(function(t){ pre.textContent=t; })
      .catch(function(){ pre.textContent='LICENSE \u52a0\u8f7d\u5931\u8d25'; });
  };
})();
'''

# Settings 组件：extra 支持三项式 + 函数标签（随语言实时刷新）
SETTINGS_OLD = "Je(e.extra,([e,t])=>(Y(),X(`button`,{key:e,onClick:e=>o(t)},K(e),9,Z_)))"
# 注意括号配平：{key:...,onClick:n=>{...}} 需要三个收尾花括号
# （else 块、箭头函数体、对象字面量），少一个就会在 K( 处报语法错。
SETTINGS_NEW = ("Je(e.extra,(x)=>(Y(),X(`button`,{key:x[0],onClick:n=>{V(`click`);"
                "if(x[2]){x[1]&&x[1]();window.__tick();}else{o(x[1]);}}},"
                "K(typeof x[0]===`function`?((window.__settingsTick&&window.__settingsTick.value),x[0]()):x[0]),9,Z_)))")

SETTINGS_SETUP_OLD = "setup(e,{emit:t}){let n=t,r=CX(St),i=F.settings,a=G_();"
SETTINGS_SETUP_NEW = "setup(e,{emit:t}){window.__settingsTick=cZ(0);let n=t,r=CX(St),i=F.settings,a=G_();"

# 整条替换，顺带把 toTitle/giveUp 的标签也改成函数（否则切语言后还是旧文案）
FA_OLD = ("settings:()=>q1([$.run?.net?[F.settings.toTitle,()=>AM.quit()]:"
          "$.bv?[F.settings.giveUp,()=>$.bv?.giveUp()]:[F.settings.toTitle,JA]])")
FA_NEW = ("settings:()=>q1(__extra([$.run?.net?[()=>F.settings.toTitle,()=>AM.quit()]:"
          "$.bv?[()=>F.settings.giveUp,()=>$.bv?.giveUp()]:[()=>F.settings.toTitle,JA]]))")

# 标题菜单在 setup 里把 c.items[e] 拷成了字符串，切语言不会更新。
# 改成 getter 惰性读取，再给渲染加一个响应式 tick，切语言就能当场刷新。
TITLE_LABEL_OLD = "name:c.items[e]"
TITLE_LABEL_NEW = "get name(){return c.items[e]}"
TITLE_RENDER_OLD = "X(`div`,{id:`ide`,ref_key:`ide`"
TITLE_RENDER_NEW = "X(`div`,{id:(window.__langTick.value,`ide`),ref_key:`ide`"
# 注意：I8 在 `var ...,F8={...},I8={...}` 声明链里，不能往中间插 var 语句，
# 所以 tick 在 setup 里惰性创建。
TITLE_SETUP_OLD = "setup(t){let i=t,o=c.tips,[s,l]=U0()"
TITLE_SETUP_NEW = "setup(t){window.__langTick=window.__langTick||cZ(0);let i=t,o=c.tips,[s,l]=U0()"

# 主页底部「非商业用途」改成可点，点开 PROJECT LICENSE
LICENSE_OLD = "Z(`em`,null,K(q(c).license),1)"
LICENSE_NEW = ("Z(`em`,{class:`license`,onClick:()=>window.__showLicense&&window.__showLicense()},"
               "K(q(c).license),1)")

WHITE = r'''
;(function(o){
  if(!o) return;
  window.__yA=o;
  var white=function(e,t,n){
    e.fillStyle='#f7f7f7'; e.fillRect(0,0,t,n);
    e.fillStyle='#e6e6e6'; e.fillRect(0,0,t*.05,n);
    e.fillStyle='#ffffff'; e.fillRect(t*.05,0,t*.95,n);
  };
  ['prc','cpc','roc','dpp'].forEach(function(k){
    if(!o[k] || !o[k].paint) return;
    var p=o[k].paint;
    o[k].paint=function(e,t,n){ if(window.__streamer){ white(e,t,n); return; } p(e,t,n); };
  });
})(yA);
'''

# 验证用的探针：把某面旗画到离屏 canvas 上，返回平均颜色。
# 3D 场景里 bA() 调的就是同一个 yA[k].paint，所以这个探针能代表游戏内旗子的样子。
FLAG_PROBE = r'''
;(function(){
  window.__flagProbe=function(k,w,h){
    w=w||200; h=h||120;
    var c=document.createElement('canvas'); c.width=w; c.height=h;
    var x=c.getContext('2d');
    if(!window.__yA || !window.__yA[k] || !window.__yA[k].paint) return null;
    window.__yA[k].paint(x,w,h);
    var d=x.getImageData(0,0,w,h).data, r=0,g=0,b=0,n=w*h;
    for(var i=0;i<d.length;i+=4){ r+=d[i]; g+=d[i+1]; b+=d[i+2]; }
    return {r:Math.round(r/n), g:Math.round(g/n), b:Math.round(b/n), url:c.toDataURL()};
  };
})();
'''


def block_end(s, start):
    """start 指向 '{'，返回配对的 '}' 的下标。"""
    depth = 0
    i = start
    while i < len(s):
        c = s[i]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return i
        elif c in '`"\'':
            q = c
            i += 1
            while i < len(s) and s[i] != q:
                if s[i] == '\\':
                    i += 1
                i += 1
        i += 1
    return -1


def replace_once(s, old, new, what):
    if old not in s:
        raise SystemExit('!! 补丁锚点找不到：%s' % what)
    return s.replace(old, new, 1)


def main():
    s = open(SRC, encoding='utf-8', errors='replace').read()

    # 1) 找顶层文案对象。注意这些对象多半在 `var a=...,c={...},l={...}` 这种
    #    声明链里，所以只能在等号后包一层 __reg("名", {...})，不能往后面追加语句。
    targets = []
    for m in re.finditer(r'(?<![\w$.])([A-Za-z_$][\w$]{0,3})=\{(?=[^}]{0,4000}?[\u4e00-\u9fff])', s):
        start = m.end() - 1          # '{' 的位置
        end = block_end(s, start)
        if end < 0:
            continue
        body = s[start:end + 1]
        if not CJK.search(body) or len(body) > 20000:
            continue
        targets.append((m.group(1), start, end))

    seen = set()
    uniq = []
    for name, start, end in targets:
        if name in seen:
            continue
        seen.add(name)
        uniq.append((name, start, end))
    print('注册对象', len(uniq))

    # 2) 从后往前包，避免偏移变化：c={...}  ->  c=__reg("c",{...})
    for name, start, end in sorted(uniq, key=lambda x: -x[2]):
        s = s[:start] + '__reg(%s,' % json.dumps(name) + s[start:end + 1] + ')' + s[end + 1:]

    # 3) 包旗子画笔
    i = s.find('yA={prc:')
    if i < 0:
        raise SystemExit('!! 没找到 yA')
    start = s.index('{', i)
    end = block_end(s, start)
    s = s[:end + 1] + WHITE + s[end + 1:]
    print('旗子画笔已包')

    # 4) Settings 组件：extra 三项式 + 函数标签
    s = replace_once(s, SETTINGS_OLD, SETTINGS_NEW, 'Settings extra 渲染')
    s = replace_once(s, SETTINGS_SETUP_OLD, SETTINGS_SETUP_NEW, 'Settings setup tick')
    print('Settings 组件已改')

    # 5) FA.settings 塞进语言/主播模式按钮
    s = replace_once(s, FA_OLD, FA_NEW, 'FA.settings')
    print('FA.settings 已挂 extra')

    # 5b) 标题菜单文案改成惰性读取 + 响应式 tick
    s = replace_once(s, TITLE_LABEL_OLD, TITLE_LABEL_NEW, 'TitleScreen 菜单文案')
    s = replace_once(s, TITLE_RENDER_OLD, TITLE_RENDER_NEW, 'TitleScreen 渲染 tick')
    s = replace_once(s, TITLE_SETUP_OLD, TITLE_SETUP_NEW, 'TitleScreen tick 声明')
    print('标题菜单已改惰性读取')

    # 5c) 主页「非商业用途」点开 LICENSE
    s = replace_once(s, LICENSE_OLD, LICENSE_NEW, '主页 license 按钮')
    print('主页 LICENSE 入口已挂')

    # 6) 运行时放最前面，并在 bundle 末尾触发一次启动应用
    s = RUNTIME + FLAG_PROBE + s + '\n;(function(){ try{ window.__bootApply&&window.__bootApply(); }catch(e){} })();\n'

    # 7) 剧情文本改动
    for old, new in STORY_EDITS:
        if old not in s:
            raise SystemExit('!! 剧情文本锚点找不到：%s' % old)
        s = s.replace(old, new)
    print('剧情文本改动 %d 处' % len(STORY_EDITS))

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, 'w', encoding='utf-8') as f:
        f.write(s)
    # 服务用的就是打好补丁的那份，名字保持和 index.html 引用一致。
    with open(SERVED, 'w', encoding='utf-8') as f:
        f.write(s)
    print('写出 %s %.1f KB' % (DST, os.path.getsize(DST) / 1024))

    # 打完必须过一遍语法检查：补丁是字符串替换，少个括号就是整个前端白屏。
    import subprocess
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.mjs', delete=False, encoding='utf-8') as tf:
        tf.write(s)
        tmp = tf.name
    r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
    os.unlink(tmp)
    if r.returncode != 0:
        raise SystemExit('!! 补丁产物语法检查失败：\n' + r.stderr[:2000])
    print('语法检查通过')

    # 7) 去掉 /rust-adventure/ 前缀（原版部署在子路径下，我们挂在根上）
    r = subprocess.run([sys.executable, os.path.join(HERE, 'tools', 'rewrite_paths.py')],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        raise SystemExit('!! rewrite_paths 失败：\n' + r.stderr[:1000])


if __name__ == '__main__':
    main()