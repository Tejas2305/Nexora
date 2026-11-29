import sys,json,random,csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from search import search,load_catalogue
cat=load_catalogue()
R=random.Random(int(sys.argv[1]) if len(sys.argv)>1 else 7)
NUMW={500:'five hundred',700:'seven hundred',800:'eight hundred',900:'nine hundred',1000:'one thousand',1100:'eleven hundred',1200:'twelve hundred',1500:'fifteen hundred',2000:'two thousand',2500:'twenty five hundred',3000:'three thousand',3500:'thirty five hundred',4000:'four thousand',5000:'five thousand'}
CATW={'running shoes':['running shoes','jogging shoes','runners'],'sneakers':['sneakers','casual sneakers','casual shoes'],'sandals':['sandals','slides','floaters'],'t-shirts':['t-shirt','tshirt','t shirt','tee'],'shirts':['shirt','casual shirt'],'hoodies':['hoodie','hooded sweatshirt'],'jeans':['jeans','denims','pair of jeans'],'track pants':['track pants','joggers','trackpants'],'kurtas':['kurta'],'dresses':['dress'],'jackets':['jacket'],'backpacks':['backpack','bag pack','rucksack'],'caps':['cap'],'headphones':['headphones','headset'],'watches':['watch','wrist watch'],'wallets':['wallet']}
SZ={'S':['S','small'],'M':['M','medium'],'L':['L','large'],'XL':['XL','extra large'],'XS':['XS','extra small'],'XXL':['XXL','2XL','double XL']}
COLW={'grey':['grey','gray'],'gold':['gold','golden'],'navy':['navy','navy blue'],'olive':['olive','olive green']}
OPEN=['I want','show me','looking for','do you have','get me',"I'd like",'need','can you find me','hey, I need','find me']
TAIL=['','','for my brother','please','thanks','as a gift','need it this week','for the gym','nothing too flashy','if you have it','for my sister','asap','for a friend']
CUES=['wait, I meant','no, change that to','sorry, I meant','actually,','oops,','I mean','no no,','make that','hold on, I meant','my bad,','rather,','correction:','scratch that,']
PRICECUE=['under','below','within','max','up to','budget','not more than','less than','for under']
def p(x):
    if x['category'] in ('backpacks','caps','headphones','watches','wallets'): return None
    return x
def szphrase(s,cat):
    if s.isdigit():
        if cat=='jeans': return R.choice([f'waist {s}',f'{s} waist'])
        return R.choice([f'size {s}',f'UK {s}',f'size {s} UK'])
    return R.choice([x for x in SZ.get(s,[s])]) if R.random()<.6 else 'size '+s
def colphrase(c): return R.choice(COLW.get(c,[c]))
def price(mx):
    if mx in NUMW and R.random()<.4: return NUMW[mx]
    if mx%1000==0 and R.random()<.4: return f'{mx//1000}k'
    return f'{mx:,}' if R.random()<.3 else str(mx)
def make():
    t=R.choice(cat)
    f={'category':t['category'],'colour':t['colour'],'brand':t['brand']}
    if t['size']: f['size']=t['size']
    mx=None
    if R.random()<.6:
        mx=int((t['price']//500+1)*500); f['max_price']=mx
    slots=list(f)
    def phr(k,v):
        if k=='category': return R.choice(CATW[v])
        if k=='colour': return colphrase(v)
        if k=='brand': return R.choice([v,f'by {v}',f'from {v}',f'{v} brand',f'only {v}'])
        if k=='size': return szphrase(v,f['category'])
        if k=='max_price': return R.choice(PRICECUE)+' '+price(v)
    tags=[]
    mode=R.choices(['plain','corr_end','corr_inline','late'],[.5,.2,.15,.15])[0]
    order=slots[:]; R.shuffle(order)
    late=None
    if mode=='late' and len(order)>2:
        late=order.pop(R.randrange(len(order)))
    parts=[phr(k,f[k]) for k in order]
    if mode=='corr_inline' or mode=='corr_end':
        cands=[k for k in order if k in ('colour','brand','size')]
        if cands:
            k=R.choice(cands); i=order.index(k)
            if k=='colour': alt=R.choice([c for c in ['red','blue','white','black','green','grey'] if c!=f[k]])
            elif k=='brand': alt=R.choice([b for b in ['Pacevo','Strydo','Loomsy','Tanaro'] if b!=f[k]])
            else:
                pool=[s for s in (['7','8','9','10'] if f[k].isdigit() and f['category']!='jeans' else ['S','M','L','XL']) if s!=f[k]]
                alt=R.choice(pool)
            oldp=phr(k,alt); newp=phr(k,f[k]); cue=R.choice(CUES)
            if mode=='corr_inline': parts[i]=oldp+', '+cue+' '+newp
            else:
                parts.append('. '+cue+' '+newp); tags.append('end')
            tags.append('correction')
    text=R.choice(OPEN)+' '+', '.join(parts) if R.random()<.3 else R.choice(OPEN)+' '+' '.join(parts)
    text=text.replace(' , ',', ').replace(' . ','. ')
    if late is not None:
        text+=R.choice([', also, ',', oh, and ',' and make sure it is ',', one more thing, '])+phr(late,f[late]); tags.append('late_constraint')
    tl=R.choice(TAIL)
    if tl: text+=' '+tl
    words=text.split()
    hits=search('',f,k=3)
    if len(hits)!=1: return None
    return {'id':'syn','text':text,'words':words,'filters':f,'target':hits[0]['product_id'],'earliest':len(words),'tags':tags}
out=[]
while len(out)<300:
    x=make()
    if x: out.append(x)
for i,x in enumerate(out): x['id']=f'syn-{i}'
open(sys.argv[2] if len(sys.argv)>2 else 'synthetic.jsonl','w').write('\n'.join(json.dumps(x) for x in out))
