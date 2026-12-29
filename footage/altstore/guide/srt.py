# srt.py: subtitles from the same line grouping the video uses
import json,re,sys
def ln(g):return len(' '.join(x[0] for x in g))
def groups(words):
    S=[];c=[]
    for x in words:
        c.append(x)
        if x[0][-1] in '.?!':S.append(c);c=[]
    if c:S.append(c)
    M=[]
    for g in S:
        if M and ln(M[-1])+ln(g)<58 and ln(M[-1])<16:M[-1]+=g
        else:M.append(list(g))
    out=[]
    for g in M:
        r=g;k=-(-ln(g)//64)
        while k>1:
            w=ln(r)/k;b=min(range(2,len(r)-1),key=lambda i:abs(ln(r[:i])-w)-(16 if r[i-1][0][-1]==',' else 0)+(99 if ln(r[:i])>68 else 0));out.append(r[:b]);r=r[b:];k-=1
        out.append(r)
    return out
def fmt(t):ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
for l in('en','pt'):
    d=json.load(open(f'./{l}.json'));L=[]
    for s in d:
        G=groups(s['words'])
        for i,g in enumerate(G):
            e=G[i+1][0][1]-.1 if i+1<len(G) else s['len']-.1
            t=' '.join(x[0] for x in g)
            for a,b in ((r' (dot|ponto) dev','.dev'),(r' (dot|ponto) I ?O','.io'),(r' (dot|ponto) io','.io'),('veiga punk','veigapunk'),(r'alt ?store\.io','altstore.io')):t=re.sub(a,b,t,flags=re.I)
            L.append((s['at']+max(0,g[0][1]-.1),s['at']+e,t))
    open(f'./install-guide-{l}.srt','w').write('\n'.join(f'{i+1}\n{fmt(a)} --> {fmt(b)}\n{t}\n' for i,(a,b,t) in enumerate(L)))
