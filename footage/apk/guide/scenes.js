// source second of a filmed step, plus d
const E=(n,d=0)=>CL[L].e[n][0]+CL[L].off+d;
// a ring where the finger lands, at scene second a
const PX=300,PY=40,PW=500,tapAt=(n,t,a)=>{const[,x,y]=CL[L].e[n];const w=PW-28;return ring(PX+14+x/1080*w,PY+14+y/1080*w,t,a-.45)};
const ph=(s,x=PX,y=PY,w=PW)=>phone(src(s),x,y,w,(w-28)*2400/1080+28);
const SC=[
(t,d)=>left(0,T('Install Android apps without the Play Store','Instale apps no Android sem a Play Store'),[],t,'veigapunk.dev')+right(ph(E('open site',CL[L].site+t*.5),70,mix(140,90,tw(t,0,1)),480)+ph(E('app',mix(0,3.5,cl(t/d))),580,mix(230,180,tw(t,0,1)),480)),
// 1 site: scroll in fast motion, then the tap
(t,d)=>{const g=at('veigapunk'),s=at(T('Scroll','Desça')),i=at('Install'),n='tap install on the site';return left(1,T('Download the app','Baixe o app'),[[at(T('browser','navegador')),T('Open the browser on your phone','Abra o navegador no celular')],[g,'veigapunk<b>.dev</b>'],[s,T('Scroll to the app','Desça até o app')],[i,T('Tap <b>Install</b>','Toque em <b>Install</b>')]],t,'veigapunk.dev')+right(ph(mapT(t,[[0,E('open site',CL[L].site)],[s,E('scroll',-.3)],[i-.7,E(n,-.6)],[i+.1,E(n,-.05)],[d,E(n,.35)]]))+tapAt(n,t,i+.1))},
// 2 download
(t,d)=>{const a=at(T('Download','Fazer')),o=at(T('Open','Abrir')),n='download anyway',m='open file';return left(2,T('Confirm the download','Confirme o download'),[[at('Chrome'),T('Chrome warns about any APK','O Chrome avisa em qualquer APK')],[a,T('Tap <b>Download anyway</b>','Toque em <b>Fazer o download mesmo assim</b>')],[o,T('Tap <b>Open</b>','Toque em <b>Abrir</b>')]],t)+right(ph(mapT(t,[[0,E(n,-.7)],[a+.3,E(n,-.05)],[a+.8,E(n,.5)],[o-1,E(m,-.8)],[o+.1,E(m,-.05)],[d,E(m,.4)]]))+tapAt(n,t,a+.3)+tapAt(m,t,o+.1))},
// 3 permission: the emulator takes its time to open the setting, so that wait is cut
(t,d)=>{const s=at(T('Settings','Configurações')),a=at(T('Allow','Permitir')),b=at(T('If','Se'));return left(3,T('Allow it once','Dê a permissão, só uma vez'),[[at(T('first','primeira')),T('Only the first time','Só na primeira vez')],[s,T('Tap <b>Settings</b>','Toque em <b>Configurações</b>')],[a,T('Turn on <b>Allow from this source</b>','Ative <b>Permitir desta fonte</b>')],[b,T('No install screen? Go back once','A instalação não abriu? Volte uma vez')]],t)+right(ph(mapT(t,[[0,E('settings',-.8)],[s+.1,E('settings',-.05)],[s+.55,E('settings',.4)],[s+.55,E('allow',-.9)],[a+.4,E('allow',-.05)],[a+1.2,E('allow',.8)],[b,E('allow',.85)],[b+1.2,E('allow',2)]]))+(t<s+.55?tapAt('settings',t,s+.1):'')+tapAt('allow',t,a+.4))},
// 4 install
(t,d)=>{const i=at(T('Install','Instalar')),p=at('Play'),o=at(T('Open','Abrir'));return left(4,T('Install and open','Instale e abra'),[[i,T('Tap <b>Install</b>','Toque em <b>Instalar</b>')],[p,T('Play Protect can scan it first','O Play Protect pode verificar antes')],[o,T('Tap <b>Open</b>','Toque em <b>Abrir</b>')]],t)+right(ph(mapT(t,[[0,E('install',-.8)],[i+.2,E('install',-.05)],[i+1.6,E('install',1.4)],[o-1,E('open app',-.7)],[o+.2,E('open app',-.05)],[d,E('open app',.6)]]))+tapAt('install',t,i+.2)+tapAt('open app',t,o+.2))},
// done, updates
(t,d)=>left(0,T('Done. Updating is the same','Pronto. Atualizar é igual'),[[at(T('download','baixe')),T('Download the new version','Baixe a versão nova')],[at(T('install','instale')),T('Install it over the old one','Instale por cima da antiga')],[at(T('data','dados')),T('Your data stays','Os seus dados continuam')]],t,'veigapunk.dev')+right(ph(E('app',mix(.5,4,cl(t/5))))),
];
