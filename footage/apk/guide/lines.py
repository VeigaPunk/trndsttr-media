# text and the second each word starts, from the voice generator; writes en.json and pt.json
import json,math,subprocess,os
D={
'en01':("You can put these apps on your Android phone without the Play Store, and without a computer. Here's how, step by step.",[0,.24,.4,.56,.72,1,1.12,1.28,1.76,2.08,2.52,2.64,2.88,3.52,3.84,4.2,4.52,5.2,5.56,6,6.32,6.48]),
'en02':("Step one. On your phone, open the browser and go to veigapunk .dev. Scroll to the app you want, and tap Install.",[0,.32,1.2,1.36,1.52,2.2,2.36,2.48,3.04,3.2,3.36,3.6,4.4,5.6,5.92,6.04,6.16,6.4,6.56,7.04,7.24,7.52]),
'en04':("Step three. The first time, Android asks for permission. Tap Settings, turn on Allow from this source, and go back.",[0,.4,1.28,1.36,1.76,2.36,2.64,3,3.2,4.16,4.48,5.28,5.52,5.84,6.32,6.48,6.72,7.36,7.52,7.68]),
'en05':("Step four. Tap Install. If Play Protect offers to scan the app first, let it. Then tap Open.",[0,.4,1.12,1.52,2.56,2.8,2.96,3.52,3.72,3.84,4.16,4.36,4.56,5.28,5.52,6.08,6.4,6.8]),
'en06':("That's it. To update, download the new version and install it over the old one. Your data stays. The link, and every step ready to copy, are in the description.",[0,.32,.88,1.04,1.88,2.12,2.24,2.4,2.88,3.16,3.44,3.72,3.92,4.12,4.32,4.8,5.04,5.28,6.2,6.32,6.84,7.04,7.36,7.6,7.88,8,8.64,8.76,8.88,8.96]),
'pt01':("Dá pra colocar esses apps no seu Android sem passar pela Play Store, e sem computador. Vou te mostrar como, passo a passo.",[0,.2,.32,.72,1.04,1.36,1.48,1.88,2.24,2.6,2.92,3.12,3.36,4.04,4.24,4.56,5.52,5.72,5.84,6.32,6.92,7.12,7.28]),
'pt02':("Passo um. No celular, abra o navegador e entre em veigapunk .dev. Desça até o app que você quer, e toque em Install.",[0,.48,1.2,1.36,2.16,2.44,2.52,3.28,3.44,3.88,4.08,4.88,6.08,6.52,6.72,6.8,7.08,7.2,7.52,7.92,8.08,8.48,8.72]),
'pt06':("É isso. Pra atualizar, baixe a versão nova e instale por cima da antiga. Os seus dados continuam lá. O link, e todos os passos pra copiar, estão na descrição.",[0,.28,.827,.96,1.84,2.107,2.16,2.56,3.04,3.28,3.68,3.92,4.2,4.36,5.16,5.24,5.6,5.92,6.4,6.96,7.24,7.64,7.92,8.16,8.32,8.68,8.8,9.48,9.68,9.84]),
}
exec(open('more_lines.py').read()) if os.path.exists('more_lines.py') else None
for l in('en','pt'):
    o=[];t=0
    for i in range(1,7):
        k=f'{l}{i:02d}'
        if k not in D:print('missing',k);continue
        s,w=D[k];s=s.split();assert len(s)==len(w),(k,len(s),len(w))
        d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'a/{k}.mp3']))
        n=math.ceil((max(d,w[-1]+.6)+.4)*30)/30
        o.append({'at':t,'len':n,'words':[[x,w[j]+.15,(w[j+1] if j+1<len(w) else d)+.1] for j,x in enumerate(s)]});t+=n
    json.dump(o,open(l+'.json','w'),ensure_ascii=False);print(l,t)
