import json,glob,re,base64,html,urllib.request,datetime,concurrent.futures as cf
ver=json.load(open('ver.json'));vm=json.load(open('vm.json'));A={}
for f in glob.glob('/home/user/radar/runs/*fat*/raw/*Algrow*'):
    V=json.loads(json.load(open(f))['response'][0]['text'])['videos']
    for r in V['rows']: d=dict(zip(V['columns'],r)); A[d['video_id']]=d
G=[("Belly fat, visceral fat and cortisol","belly","Z4jCQ_RVruY DLSLw56IqS4 POhYZpUudq8 WHG2l127XLs TVREh1RS07Y YtQCaMKzhZ8 ixCyyfARikE 9wtVd6HfiPo o1bSTGP-Q1w 3aXQ9efV5NQ YiznkJnlwOc DLeomtRCIec Q_A5vemOgJs wiL-qkAYO1E EYbAsidQKMQ 6IOV7OfKB4A ezFKKBbFjYg nlp0xYUHWZc sOkhrqrHwrw 23-J1gGqEhg _SpiMrXQG7k 3W19QMhqd98 yFeqO42w6rQ JKFgL09jpic JKqejQ8XJdw 0sbuycOn9no Z23a8KliBjs mZsslsbQp6M 4haKCas3nis o6qlK44nAOI NXXNwKY1I50 vZ6zh0j7Zi4 2S_7E1eeIcg Pq_CNSA0TNE rlpR0UoQ5oA hyL0T3sutiU PsMACWVnBnE 1SGUR_em1rA tkNzkqJM6nE oZVGMeGDtNQ JLILHgkTb6Q UWrJ24AKxwo DCYbBjt4X9Q o25-pydTYSs Nym4USq5QZo GjUe4hG2Dwg evYJYBaPDok YUFb-L00qT4 zYh6d7TV4bo ih7fVJMp9fg"),
("Fat loss and weight loss","fatloss","9Cpw2Hes2WA eNg35PuOFOc SHFnSTkJbow H4B68NigJYs dvmSXiX5GcQ uRtz6FuJrnc yHUOQV2FW1I qq2u0iu2uSM a7Iygs762K4 2BDgLwYHWeA _RTdUzGLq5Y FGACqW2VvFA fFRz5m7pdOQ tOfxDVYaACI TijpPp2RAlQ IqHsQMrx46Y CeWrCa923nI q12Uzi-pAYM B5nxuUwtn9Y 3k6Vn5rrySM ZZNUKB-6FDw mfsPXk4Oy6Q ehpkExqiDUU _smuEzuPAbg hXOZmXIIV4c -6ygbaLYXmY He34GalCNfg IDNhBf054QU xiUVLEUbdJQ 8wIiZ5AxA0g yx_5ZboZt68 XISASK77ILE S9QLjjxPtOc UGYPW9KI1XI kghv1Ok2ik8 NQVzAL2HymA xYZluYeSvCQ T5mUVVJ70rw -HLQYkqCZuQ qoLK0eSFey0 D_mgPV-GcC8 d6qwypGQlDo efMOtnaQnpk m68pJ4HE5t4 38cu-NN7K8o ERfOoAtFIH0 -4mreu5RL9s 9QdJQ8NjC30 bAPMxmTPqZY SXbCzKiqf2E 8K9eA4hLrJY ksYoEnR5WSA Bp1T-T3va9Y Sl1tUAeL5Vw RmKlW1N0s0c 165ufxq_O1Q QF-Ajzx2Yd4 17gJBBnKA_A"),
("Weight loss drugs","drugs","hSMsjX3wEc4 q9yQAmUKml4 zTt_oFEbDoM Hek2CrOH7zY h6X1Ufe-fLw XfAvtkiStIw oX7XsfsY4kI GaZ5tvDM148 Aff0SSn334M sKGZT5iN8tU gQNRzy1-zWI aWTXB8BVu0w aGfAItaVBXI 5Q0wJBd6mQw ex7gijWqxEI WHCJXEmKLqU E94gj0rlXAY DnTIARmy0lQ")]
E=lambda s:html.escape(str(s or ''),quote=True)
K=lambda n:f"{n/1e6:.1f}M" if n>=1e6 else f"{n//1000}K"
def th(i):
    try: return i,base64.b64encode(urllib.request.urlopen(f"https://i.ytimg.com/vi/{i}/mqdefault.jpg",timeout=8).read()).decode()
    except Exception as e: return i,None
ids=[i for g in G for i in g[2].split()]; assert len(ids)==len(set(ids))
T=dict(cf.ThreadPoolExecutor(24).map(th,ids)); n=0; body='';nm=0;cnt=[]
for name,a,s in G:
    L=[]
    for i in s.split():
        r=ver.get(i)
        if not r or r['status']!='ok' or r['views']<=1e5 or str(r['upload_date'])<'2026-11-29': print('DROP',i,r and (r['status'],r.get('views'),r.get('upload_date')));continue
        L.append(r)
    L.sort(key=lambda r:-r['views']); cnt.append(len(L)); body+=f'<h2 id="{a}">{name} <span>{len(L)} videos</span></h2><div class=g>'
    for r in L:
        n+=1;i=r['id'];m=vm.get(i,{}).get('mult') or (A.get(i) or {}).get('outlier_score');nm+=bool(m)
        g=(A.get(i) or {}).get('gained_24h');h=vm.get(i,{}).get('vph');v=f"{round(g/24):,}" if g else h
        d=int(r['duration_s']);dt=datetime.date.fromisoformat(str(r['upload_date'])[:10])
        body+=f'''<a href="https://www.youtube.com/watch?v={i}">{f'<img alt="" loading=lazy src="data:image/jpeg;base64,{T[i]}">' if T[i] else '<div class=no>No thumbnail</div>'}<h3>{n}. {E(r['title'])}</h3><p><b>{K(r['views'])} views</b>{f' · {float(str(m).replace(",","")):.1f}x channel normal' if m else ''}{f' · {v} views/hour' if v else ''}</p><p class=s>{E(r['channel'] or 'Collab video')} · {dt:%b} {dt.day} · {d//60}:{d%60:02d}</p></a>'''
        if n in(1,2,3) or r['channel']=='Max German' or a!='belly' and r is L[0]: print(n,i,r['views'],m,v,r['channel'],r['title'])
        r['m']=m
    body+='</div>'
    print(name,[(r['views']//1000,r['m'],r['channel'],r['title'][:60]) for r in sorted(L,key=lambda r:-float(str(r['m'] or 0).replace(',','')))[:7]])
P=f'''<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Fat loss, last 30 days</title><meta name="claude:search" content="A board of YouTube videos about belly fat, visceral fat, cortisol, fat loss and weight loss drugs from the last 30 days with over 100,000 views. Thumbnail cards link to each video, grouped by topic and sorted by views."><style>
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:#111;color:#f4f4f4;color-scheme:dark;font:16px/1.5 Inter,system-ui,sans-serif}}main{{max-width:1240px;margin:auto;padding:32px 16px}}h1{{font-size:clamp(32px,6vw,50px);line-height:1.05;margin:0 0 10px}}nav{{display:flex;flex-wrap:wrap;gap:18px}}nav a{{color:#ffb199;padding:10px 0}}h2{{font-size:26px;margin:44px 0 16px;line-height:1.2}}h2 span{{color:#aaa;font-size:16px;font-weight:400}}.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,270px),1fr));gap:26px 18px}}.g a{{color:inherit;text-decoration:none}}.g a:focus-visible,.g a:hover{{outline:2px solid #ffb199;outline-offset:5px}}img,.no{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;background:#333}}h3{{font-size:16px;line-height:1.3;margin:10px 0 4px}}p{{margin:0}}.s{{color:#aaa;font-size:14px}}</style></head><body><main><h1>Fat loss, last 30 days</h1><p>{n} English videos, posted Nov 29 to Dec 29, 2026, each over 100,000 views. Most views first in each section. Checked on YouTube Dec 29.</p><nav>{''.join(f'<a href="#{a}">{x} ({c})</a>' for (x,a,_),c in zip(G,cnt))}</nav>{body}</main></body></html>'''
o='/home/user/radar/boards/fat-loss-last-30-days-2026-12-29.html';open(o,'w').write(P);print(n,'mult',nm,len(P),'nothumb',[i for i in T if not T[i]])
