import json, base64, os, html, datetime
lib=json.load(open('lib.json')); V=json.load(open('verified.json'))
DROP=set()
import re as _re
ABOUT={9:'Staying lean is about appetite. Tallow and trimmings fill you more than butter. Be deliberate with the fat to protein ratio.',
7:'Low insulin flushes sodium. Tired, leg cramps, poor sleep. Salt to taste, fewer bigger meals, then electrolytes.',
24:'RFK Jr and JD Vance eat fermented veg. Lectins, oxalates and phytates. Why you still avoid them.',
12:'The 100-year insulin story. 1910 and 1984 studies, a 2021 analysis showing +135 kcal a day burned on low carb.',
3:'He ate 300g of protein (1.5kg of meat) and stalled at 20 lb lost. Now 130g. Leptin and ghrelin.',
26:'Opens inside an egg yolk. Vince Gironda\'s 36 eggs, Larry Scott and Frank Zane, a 1996 testosterone study.',
8:'Dairy ranked. Ghee and butter best, milk worst, hard aged cheese better. K2, pasteurization, sweet dairy cravings.',
39:'Cortisol and insulin receptors on visceral fat. Chain coffees as sweet as Coke. +147% blood sugar. Butter in coffee.',
38:'Human gut proportions vs lions. Plant toxins. Iron, calcium and B12 from meat.',
4:'Client Michelle lost 15 lb eating more fat. Never eat fewer grams of fat than protein.',
15:'Fat burned hour by hour (8g, 13g, 16g per hour), about 2.5 lb in 72 hours, the autophagy Nobel.',
37:'Chicken has up to 10x the omega-6, 1mg vs 6mg zinc, fills you less. "Pasture-raised" is not defined.',
62:'Best steps per day from a 717,000-person study, 32 to 41 kcal per 1,000 steps, fasted and post-meal walks, incline and vest.',
14:'30 days of only beef cooked in beef fat. 200 lb to 170 lb. Best for healing.',
11:'A 53-person study: 8.5 lb lost counting calories vs 18.7 lb low carb. GLP-1 and Ozempic hook. Insulin and hunger.',
1:'Don\'t just trust the process. Fasting isn\'t the first fix. 2 meals beat 6 (2014 Diabetologia). No snacking.',
6:'Bliss point and dopamine. 2 weeks without a food kills the craving. The donut story. New dopamine sources.',
2:'20% body fat on 300g of protein. A fat to protein ratio guide.',
10:'Dairy is the stall. The "magic potion" story, casomorphin, a client from 89.3kg to 80.3kg.'}
def _clean(t):
    t=_re.sub(r'^(Variation|Research): ','',t); t=_re.sub(r'\s*\((his|modeled on|best guess)[^)]*\)','',t); t=_re.sub(r'\s*\((modeled on|best guess).*$','',t)
    return t.strip()
secs=json.load(open('b1secs.json')); groups=[]
for s in secs:
    ts=[_clean(t) for t in s['t'] if not _re.match(r'^(Original title|Opening|"|What gets|About|Does anything|Every promise|The cut|Nothing|Refilm|Ends on|Check)',t)]
    groups.append({'n':s['v'],'pos':s['pos'],'date':s['date'],'name':s['q'],'t':ts,'about':ABOUT[s['v']],'ids':[]})
gi={g['n']:g for g in groups}
cards=[];rank={};IM={}
from PIL import Image; import io
for l in open('tl/picks3.txt'):
    if not l.strip(): continue
    n,i,hook,copy,why,rd=l.rstrip('\n').split('\t'); n=int(n)
    if i in DROP: continue
    r=V[i]; rank[n]=rank.get(n,0)+1
    b=open(f'th/{i}.jpg','rb').read()
    if i not in IM:
        im=Image.open(io.BytesIO(b)).convert('RGB')
        if im.width>1024: im=im.resize((1024,round(im.height*1024/im.width)),Image.LANCZOS)
        bb=io.BytesIO(); im.save(bb,'JPEG',quality=80); IM[i]='data:image/jpeg;base64,'+base64.b64encode(bb.getvalue()).decode()
    from PIL import Image; import io
    w=Image.open(io.BytesIO(b)).width
    prompt=(f"Use image 1 as the layout reference. Use image 2 for my identity in every presenter position. {why} "
            f"Use the text \u201c{copy}\u201d. Preserve my facial proportions, hairline, facial hair and natural skin texture. "
            "Match the scene lighting and perspective. Keep the reference framing, subject scale and spacing. "
            "Remove source branding and all unrequested text. Make one clean, original 16:9 thumbnail, 3840 \u00d7 2160. "
            "Keep the bottom-right corner clear of important detail.")
    cards.append({'g':n,'rank':rank[n],'id':i,'title':r['title'],'ch':r['channel'],'v':r['views'],'date':r['upload_date'],'d':r['duration_s'],
                  'carn':'carnivor' in r['title'].lower(),'hook':hook,'r':int(rd),'copy':copy,'why':why,'prompt':prompt,'w':w})
    gi[n]['ids'].append(len(cards)-1)
data=json.dumps({'groups':groups,'cards':cards,'im':IM},ensure_ascii=False).replace('</','<\\/')
tpl=open('tl/tpl3.html').read()
out=tpl.replace('__DATA__',data).replace('__N__',str(len(cards))).replace('__NV__',str(len(groups)))
os.makedirs('/home/user/radar/boards',exist_ok=True)
p='/home/user/radar/boards/Batch-01-Direct-Thumbnails-combined-2026-12-17.html'
open(p,'w').write(out); print(p,len(out)//1024,'KB',len(cards),'cards')
