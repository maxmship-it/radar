import json, base64, os, html, datetime
lib=json.load(open('lib.json')); V=json.load(open('verified.json'))
DROP={'pr7HAyCaGpM','Te2tWuvvA3A','hKROcj5Hpv8'}
groups=[{'n':g['n'],'name':g['name'],'t':g['t'],'ids':[]} for g in lib['groups']]
gi={g['n']:g for g in groups}
cards=[];rank={}
for l in open('tl/picks.txt'):
    if not l.strip(): continue
    n,i,hook,copy,why=l.rstrip('\n').split('\t'); n=int(n)
    if i in DROP: continue
    r=V[i]; rank[n]=rank.get(n,0)+1
    b=open(f'th/{i}.jpg','rb').read()
    from PIL import Image; import io
    w=Image.open(io.BytesIO(b)).width
    prompt=(f"Use image 1 as the layout reference. Use image 2 for my identity in every presenter position. {why} "
            f"Use the text \u201c{copy}\u201d. Preserve my facial proportions, hairline, facial hair and natural skin texture. "
            "Match the scene lighting and perspective. Keep the reference framing, subject scale and spacing. "
            "Remove source branding and all unrequested text. Make one clean, original 16:9 thumbnail, 3840 \u00d7 2160. "
            "Keep the bottom-right corner clear of important detail.")
    cards.append({'g':n,'rank':rank[n],'id':i,'title':r['title'],'ch':r['channel'],'v':r['views'],'date':r['upload_date'],'d':r['duration_s'],
                  'carn':'carnivor' in r['title'].lower(),'hook':hook,'copy':copy,'why':why,'prompt':prompt,'w':w,
                  'img':'data:image/jpeg;base64,'+base64.b64encode(b).decode()})
    gi[n]['ids'].append(len(cards)-1)
data=json.dumps({'groups':groups,'cards':cards},ensure_ascii=False).replace('</','<\\/')
tpl=open('tl/tpl.html').read()
out=tpl.replace('__DATA__',data).replace('__N__',str(len(cards))).replace('__NV__',str(len(groups)))
os.makedirs('/home/user/radar/boards',exist_ok=True)
p='/home/user/radar/boards/Batch-01-Direct-Thumbnails-2026-12-16.html'
open(p,'w').write(out); print(p,len(out)//1024,'KB',len(cards),'cards')
