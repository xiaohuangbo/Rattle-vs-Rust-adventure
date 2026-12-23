#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给原版打包后的 js 打补丁（幂等：源永远是 .orig.js）。

  patches:
   1. 每个顶层文案对象后面插 __reg("名字", 名字)，运行时才能改它们；
   2. 开头插入运行时：语言切换（简中/繁中/English）+ 主播模式（白旗）+ 设置项持久化；
   3. Settings 组件的 extra 按钮支持 [标签, 动作, 不关闭] 三项式，标签可以是函数（随语言实时刷新）；
   4. FA.settings 用 __extra() 把「语言」按钮塞进原版设置面板；
   5. 剧情文本改动走加密锚点：新版源码里中文文案是凯撒加密的 u(密文,7321)，
      所以 STORY_EDITS 的锚点和替换都必须先加密再替换。

用法：python3 tools/patch_bundle.py
输出：original/js/game-DULgU3LV.patched.js 和 original/js/game-DULgU3LV.js（服务用的那份）
"""
import json
import sys
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 源永远是未打补丁的原版，保证幂等：重复跑不会叠补丁。
SRC = os.path.join(HERE, 'original', 'js', 'game-DULgU3LV.orig.js')
DST = os.path.join(HERE, 'original', 'js', 'game-DULgU3LV.patched.js')
SERVED = os.path.join(HERE, 'original', 'js', 'game-DULgU3LV.js')

CJK = re.compile(r'[\u4e00-\u9fff]')

# 2024-12 更新：原版把剧情文案在源码里做了凯撒加密——u(密文, 7321) 在运行时解码。
# 加密函数（从 bundle 里抄的口径）：CJK 统一表意文字区间 [19968,40869] 按 20902 取模移位，
# ASCII 大小写字母各按 26 移位，其余字符原样。明文 -> 密文 用 +7321。
def caesar(s, t=7321):
    out = []
    for ch in s:
        i = ord(ch)
        if 19968 <= i <= 40869:
            out.append(chr((i - 19968 + t) % 20902 + 19968))
        elif 97 <= i <= 122:
            out.append(chr((i - 97 + t) % 26 + 97))
        elif 65 <= i <= 90:
            out.append(chr((i - 65 + t) % 26 + 65))
        else:
            out.append(ch)
    return ''.join(out)

# 剧情文本改动：把 JavaScript 换成 Rattle CN。
# 只动叙事文本（结局对白、工程报告），不动技术标识（卡牌 id、仓库语言标签）。
# 锚点是密文（= caesar(明文)），替换也是密文，保证运行时解出来是我们要的字。
_STORY_PLAIN = [
    ('用 JavaScript 写的。', '用 Rattle CN 写的。'),
    ('JavaScript 和 Vue 代码', 'Rattle CN 和 Vue 代码'),
]
STORY_EDITS = [(caesar(a), caesar(b)) for a, b in _STORY_PLAIN]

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
  function save(){ try{ localStorage.setItem(SK, JSON.stringify({lang:window.__lang})); }catch(e){} }
  var boot=load();
  window.__lang = (boot.lang===1||boot.lang===2) ? boot.lang : 0;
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
    save(); window.__tick();
    if(window.__langTick) window.__langTick.value++;
  };
  // 设置面板的额外按钮：[标签(可为函数), 动作, 不关闭面板]
  // 标签尽量短：底部一排按钮要挤进 520px 的对话框里。
  // 新版原版删掉了剧情里的四面国旗，主播模式（白旗）没有作用对象了，按钮一并撤下。
  window.__extra=function(arr){
    var LANGS=['简体中文','繁體中文','English'];
    var L=function(z){ return tr(z, window.__lang); };
    var out=[
      [function(){ return L(LANGS[window.__lang]||LANGS[0]); },
       function(){ window.__applyLang((window.__lang+1)%3); }, true]
    ];
    return out.concat(arr||[]);
  };
  window.__bootApply=function(){
    if(window.__lang) window.__applyLang(window.__lang);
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

# 2024-12 新包（game-DULgU3LV.js）里的压缩名全变了：
#   Je->aX(renderList) X->J(createBlock) Y->q(openBlock) K->W(toDisplayString)
#   V->z(sound) Z_->G5(patchFlags) cZ->yK(ref) CX->sK(reactive-store)
#   F->P(文案表) q1->R7(settings按钮表构造) AM->RJ JA->kq
# Settings 组件：extra 支持三项式 + 函数标签（随语言实时刷新）
SETTINGS_OLD = "aX(e.extra,([e,t])=>(q(),J(`button`,{key:e,onClick:e=>o(t)},W(e),9,G5)))"
# 注意括号配平：{key:...,onClick:n=>{...}} 需要三个收尾花括号
# （else 块、箭头函数体、对象字面量），少一个就会在 W( 处报语法错。
SETTINGS_NEW = ("aX(e.extra,(x,i)=>(q(),J(`button`,{key:i,onClick:n=>{z(`click`);"
                "if(x[2]){x[1]&&x[1]();window.__tick();}else{o(x[1]);}}},"
                "W(typeof x[0]===`function`?((window.__settingsTick&&window.__settingsTick.value),x[0]()):x[0]),9,G5)))")

SETTINGS_SETUP_OLD = "setup(e,{emit:t}){let n=t,r=sK(vi),i=P.settings,a=R5();"
SETTINGS_SETUP_NEW = "setup(e,{emit:t}){window.__settingsTick=yK(0);let n=t,r=sK(vi),i=P.settings,a=R5();"

# 标题页的「设置」走的是另一个构造（R7() 不带 extra），语言按钮也要挂上去。
TITLE_SETTINGS_OLD = "account:i(()=>ZK()),settings:()=>R7()})}"
TITLE_SETTINGS_NEW = "account:i(()=>ZK()),settings:()=>R7(__extra())})}"

# 整条替换，顺带把 toTitle/giveUp 的标签也改成函数（否则切语言后还是旧文案）
FA_OLD = ("settings:()=>R7([$.run?.net?[P.settings.toTitle,()=>RJ.quit()]:$.bv?[P.settings.giveUp,()=>$.bv?.giveUp()]:[P.settings.toTitle,kq]])")
FA_NEW = ("settings:()=>R7(__extra([$.run?.net?[()=>P.settings.toTitle,()=>RJ.quit()]:$.bv?[()=>P.settings.giveUp,()=>$.bv?.giveUp()]:[()=>P.settings.toTitle,kq]]))")

# 标题菜单在 setup 里把 c.items[e] 拷成了字符串，切语言不会更新。
# 改成 getter 惰性读取，再给渲染加一个响应式 tick，切语言就能当场刷新。
TITLE_LABEL_OLD = "name:d.items[e]"
TITLE_LABEL_NEW = "get name(){return d.items[e]}"
TITLE_RENDER_OLD = "J(`div`,{id:`ide`,ref_key:`ide`"
TITLE_RENDER_NEW = "J(`div`,{id:(window.__langTick.value,`ide`),ref_key:`ide`"
# 注意：TitleScreen 在 var 声明链里，不能往中间插语句，
# 所以 tick 在 setup 里惰性创建（ref 工厂在新包叫 yK）。
TITLE_SETUP_OLD = "setup(t){let i=t,o=d.tips,[s,c]=P9()"
TITLE_SETUP_NEW = "setup(t){window.__langTick=window.__langTick||yK(0);let i=t,o=d.tips,[s,c]=P9()"

# 主页底部「非商业用途」改成可点，点开 PROJECT LICENSE
LICENSE_OLD = "Y(`em`,null,W(G(d).license),1)"
LICENSE_NEW = ("Y(`em`,{class:`license`,onClick:()=>window.__showLicense&&window.__showLicense()},"
               "W(G(d).license),1)")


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
    # （新版原版已删除四面国旗，白旗/主播模式补丁整体作废，这里不再包画笔。）

    # 4) Settings 组件：extra 三项式 + 函数标签
    s = replace_once(s, SETTINGS_OLD, SETTINGS_NEW, 'Settings extra 渲染')
    s = replace_once(s, SETTINGS_SETUP_OLD, SETTINGS_SETUP_NEW, 'Settings setup tick')
    print('Settings 组件已改')

    # 5) FA.settings 塞进语言按钮（游戏内菜单）
    s = replace_once(s, FA_OLD, FA_NEW, 'FA.settings')
    print('FA.settings 已挂 extra')

    # 5a) 标题页「设置」也挂上语言按钮
    s = replace_once(s, TITLE_SETTINGS_OLD, TITLE_SETTINGS_NEW, '标题页 settings')
    print('标题页 settings 已挂 extra')

    # 5b) 标题菜单文案改成惰性读取 + 响应式 tick
    s = replace_once(s, TITLE_LABEL_OLD, TITLE_LABEL_NEW, 'TitleScreen 菜单文案')
    s = replace_once(s, TITLE_RENDER_OLD, TITLE_RENDER_NEW, 'TitleScreen 渲染 tick')
    s = replace_once(s, TITLE_SETUP_OLD, TITLE_SETUP_NEW, 'TitleScreen tick 声明')
    print('标题菜单已改惰性读取')

    # 5c) 主页「非商业用途」点开 LICENSE
    s = replace_once(s, LICENSE_OLD, LICENSE_NEW, '主页 license 按钮')
    print('主页 LICENSE 入口已挂')

    # 6) 运行时放最前面，并在 bundle 末尾触发一次启动应用
    s = RUNTIME + s + '\n;(function(){ try{ window.__bootApply&&window.__bootApply(); }catch(e){} })();\n'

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
