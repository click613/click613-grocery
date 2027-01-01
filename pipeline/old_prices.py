#!/usr/bin/env python3
"""Runs before every refresh (see .github/workflows/daily-refresh.yml). Safe to run again: a file already changed is left alone.

1. A store not read for 14+ days keeps its prices on the page, dated and greyed, below the current ones. It is never "Lowest"
   or "Sale", never the winning list total, its sales are left out of Best sales, and the bot lists it after the current prices.
2. Brooklyn's Best sales were frozen since Oct 22 2026: its build.py loaded Lakewood's deals.py. Each area now loads its own."""
import glob,re
fs=[f for f in sorted(glob.glob('projects/*/site/app.js')+glob.glob('projects/grocery-brooklyn/areas/*/site/app.js'))]
R=[
("function ok(o){return !o[6]}","""function ok(o){return !o[6]}
// OLD_V1: a store not read for 14+ days keeps its prices, but dated and greyed, below the current ones; never "Lowest", never the winning total.
function oldS(i){var s=STORES[i];if(!s||!s.checked)return 0;if(s._o===undefined){var t=+pdate(s.checked);s._o=isFinite(t)&&Date.now()-t>14*864e5?1:0;}return s._o}
function oldD(i){return oldS(i)?"price from "+fmtNY(pdate(STORES[i].checked),{month:"short",day:"numeric"}):""}"""),
("offs=p[7].slice().sort(function(a,b){return (a[6]-b[6])","offs=p[7].slice().sort(function(a,b){return (oldS(a[0])-oldS(b[0]))||(a[6]-b[6])"),
("good=offs.filter(ok)","good=offs.filter(function(o){return ok(o)&&!oldS(o[0])})"),
("isBest=best!==null&&ok(o)&&o[1]===best","isBest=best!==null&&ok(o)&&!oldS(o[0])&&o[1]===best"),
('esc(st.town||"")','esc([st.town||"",oldD(o[0])].filter(Boolean).join(" · "))'),
('(o[6]?" oddrow":"")','(o[6]?" oddrow":"")+(oldS(o[0])?" oldrow":"")'),
("if(!ok(offs[i])||offs[i][1]>bl.pr)","if(!ok(offs[i])||oldS(offs[i][0])||offs[i][1]>bl.pr)"),
("return (a.miss-b.miss)||(a.total-b.total)","return (oldS(a.s)-oldS(b.s))||(a.miss-b.miss)||(a.total-b.total)"),
("(o[2]>0&&!o[4]?'<span class=\"tag sale\">","(o[2]>0&&!o[4]&&!oldS(o[0])?'<span class=\"tag sale\">"),
("(o[4]>1?'<span class=\"tag deal\">","(o[4]>1&&!oldS(o[0])?'<span class=\"tag deal\">"),
("if(o[2]>0) pr='<s>'","if(o[2]>0&&!oldS(o[0])) pr='<s>'"),
("return ok(o)&&(o[2]>0)&&(si2<0","return ok(o)&&!oldS(o[0])&&(o[2]>0)&&(si2<0"),
("bestFull=rows.filter(function(r){return !r.miss})","bestFull=rows.filter(function(r){return !r.miss&&!oldS(r.s)})"),
("!r.miss&&r.total===bf","!r.miss&&!oldS(r.s)&&r.total===bf"),
("""' items</span>':'')+'</td><td class="r">'+money(r.total)""","""' items</span>':'')+(oldS(r.s)?'<span class="miss">'+esc(oldD(r.s))+'</span>':'')+'</td><td class="r">'+money(r.total)"""),
("if(ok(o)&&idx.indexOf(o[0])>=0)","if(ok(o)&&!oldS(o[0])&&idx.indexOf(o[0])>=0)"),
("""' stores'+(FULL?"":" · loading…")""","""' stores'+(FULL?"":" · loading…");
  var ol=STORES.filter(function(s,i){return oldS(i)});
  if(ol.length)$("updated").insertAdjacentHTML("beforeend",'<br><small>Older prices, each marked with its date: '+esc(ol.map(function(s){return s.short||s.name}).join(", "))+'</small>')"""),
]
for f in fs:
    s=open(f,encoding='utf-8').read(); bad=[]
    if 'OLD_V1' in s: print('has',f); continue
    for a,b in R:
        if s.count(a)!=1: bad.append((s.count(a),a[:60])); continue
        s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s); print(f,bad)
    c=f.replace('app.js','styles.css'); t=open(c,encoding='utf-8').read()
    if 'oldrow' not in t: open(c,'a',encoding='utf-8').write('\n/* OLD_V1: a store not read for 14+ days */\n.offers li.oldrow{opacity:.62}\n')
OLD='''def old_store(st, days=14):
    """A store not read for 14+ days: its prices stay on the page with their date, but it is never a "sale" or "lowest"."""
    c = re.sub(r"([+-]\\d\\d)(\\d\\d)$", r"\\1:\\2", (st.get("checked") or "").replace("Z", "+00:00"))
    try: return (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(c)).days >= days
    except (ValueError, TypeError): return True
'''
for f in sorted(glob.glob('projects/*/deals.py')):
    s=open(f,encoding='utf-8').read()
    if 'old_store' in s: continue
    for a,b in [("def money(v):",OLD+"def money(v):"),("            if not was or odd: continue\n","            if not was or odd: continue\n            if si in old: skipped[\"store not read for 14+ days\"] += 1; continue\n"),
      ("    cands = []; skipped","    old = {i for i, s in enumerate(stores) if old_store(s)}\n    cands = []; skipped"),
      ("        offs = [o for o in p[7] if not o[6]]\n","        offs = [o for o in p[7] if not o[6] and o[0] not in old]\n")]:
        assert s.count(a)==1,(f,a,s.count(a)); s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s); print('deals',f)

import sys
def ed(f, R):
    s=open(f,encoding='utf-8').read()
    for a,b in R:
        if b in s: continue
        if s.count(a)!=1: sys.exit(f"old_prices: {f} changed, text not found once: {a[:60]}")
        s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s)
MS=("return ok(o)&&o[2]>0&&s.idx[o[0]]","return ok(o)&&!oldS(o[0])&&o[2]>0&&s.idx[o[0]]")
for f in ['projects/instacart-cities/multistore.js']+[x for x in fs if '/*MS_V1 ' in open(x,encoding='utf-8').read()]: ed(f,[MS])
for f in sorted(glob.glob('projects/*/deals.py')):
    ed(f,[("si, each, was, oid, dq, dtot, odd = o\n","si, each, was, oid, dq, dtot, odd = o[:7]   # an 8th field (the brand) may follow\n")])
for f in sorted(glob.glob('projects/*/build.py')):
    ed(f,[("        import deals; dl = deals.main()","        sys.path.insert(0, HERE); import deals; dl = deals.main()   # HERE first: this town's own deals.py, not another project's")])
ed('projects/grocery-bot-api/build_api.py',[
 ("from datetime import datetime, timezone\n","from datetime import datetime, timezone, timedelta\n"),
 ("        offs.sort(key=lambda o: o[1])\n","        offs.sort(key=lambda o: (o[0] in old, o[1]))   # a store not read for 14+ days comes after the current prices\n"),
 ("    items = []\n    groups = d.get(","    old = {n for n, s in enumerate(stores) if not s.get(\"approx\") and (s.get(\"checked\") or \"\")[:10] < (datetime.now(timezone.utc) - timedelta(days=14)).strftime(\"%Y-%m-%d\")}\n    items = []\n    groups = d.get(")])
print("old_prices: ready")
