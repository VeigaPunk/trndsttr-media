// The hand-written part of the page. Everything else comes from veigapunk.dev and YouTube by itself.
export type Lang = 'en' | 'pt';
export const LANGS: Lang[] = ['en', 'pt'];

export const SOCIALS = [
  { id: 'youtube', name: 'YouTube', url: 'https://www.youtube.com/channel/UC2S26NyGB0b-ZAlAyscB5yg' },
  { id: 'tiktok', name: 'TikTok', url: 'https://www.tiktok.com/@xxveigapunkxx' },
  { id: 'instagram', name: 'Instagram', url: 'https://www.instagram.com/xxveigapunkxx/' },
  { id: 'x', name: 'X', url: 'https://x.com/veigapunk' },
  { id: 'github', name: 'GitHub', url: 'https://github.com/VeigaPunk' },
] as const;

/** Things with a video that are not in the app catalog. `match` is the name used in video titles. */
export const PROJECTS = [
  { slug: 'xsnap', name: 'xsnap', match: 'xsnap', url: 'https://xsnap.app',
    en: 'Back up, search and publish your X posts.', pt: 'Guarde, pesquise e publique seus posts do X.' },
  { slug: 'xsnapshot', name: 'xsnapshot', match: 'xsnapshot', url: 'https://xsnapshot.app',
    en: 'A record of your PC over time, and what changed between two dates.',
    pt: 'Um registro do seu PC ao longo do tempo, com o que mudou entre duas datas.' },
  { slug: 'omegag', name: 'omegaG', match: 'omegaG', url: 'https://github.com/VeigaPunk/omegaG',
    en: 'Run your terminal from a PlayStation controller.', pt: 'Use o terminal com um controle de PlayStation.' },
];

export const SITES = [
  { name: 'veigapunk.dev', url: 'https://veigapunk.dev', en: 'Every download in one list', pt: 'Todos os downloads em uma lista' },
  { name: 'xsnap.app', url: 'https://xsnap.app', en: 'Your X posts, backed up', pt: 'Seus posts do X, guardados' },
  { name: 'xsnapshot.app', url: 'https://xsnapshot.app', en: 'Your PC, on record', pt: 'Seu PC, registrado' },
  { name: 'ds4cc.com', url: 'https://ds4cc.com', en: 'Agent software and notes', pt: 'Software para agentes e notas' },
];

export const REFERRAL = {
  name: 'Open Design',
  url: 'https://go.open-design.ai/?utm_source=affiliate&utm_medium=creator&utm_campaign=affiliate_evergreen&utm_content=aff_043',
};

export const GUIDES = {
  android: { en: 'https://www.youtube.com/watch?v=WiAJAJVTRI8', pt: 'https://www.youtube.com/watch?v=6oc2a8l3H6Y' },
  ios: { en: 'https://www.youtube.com/watch?v=hV7OX_9DqNA', pt: 'https://www.youtube.com/watch?v=rLZ-VRIHekE' },
};

/** The catalog is in English. An app missing here shows its English line until one is added. */
export const PT_BLURBS: Record<string, string> = {
  search: 'Pergunte e receba uma resposta com fontes do Exa, Parallel ou Brave Search.',
  exa: 'Respostas com fontes do Exa, com a sua própria conta. Não oficial.',
  minerva: 'Encontre livros e artigos e salve no celular.',
  stremapk: 'O app web do Stremio com um player nativo. Não oficial.',
  'blood-browser': 'Um navegador que aceita extensões e userscripts de um link ou arquivo.',
  betterchrome: 'Um navegador de 0,7 MB com bloqueio de rastreadores, abas descartáveis e modo leitura. Não é do Google.',
  'usage-bar': 'Quanto falta para o limite em cada provedor de IA, e quando cada um renova.',
  opencode: 'O agente de código OpenCode rodando inteiro no celular. Não oficial.',
  dsh: 'O DeepSeek Harness rodando inteiro no celular. Não oficial.',
  'opd-studio': 'Crie imagens, vídeo e áudio com o Open Design e deixe o vídeo pronto para postar. Não oficial.',
  'opd-code': 'Crie sites e scripts no celular com as suas próprias chaves de modelo.',
  rosebutton: 'Descubra o nome de qualquer fonte ou cor, com ponte para o controle DualSense.',
  afv: 'Seus cofres do 1Password por um token de conta de serviço, protegidos pela sua digital.',
  drex: 'Seu histórico de Pix de todos os bancos em uma linha do tempo. Sem vínculo com o Banco Central.',
  'ash-and-laurel': 'Um RPG de gladiadores por turnos: vinte torneios, oitenta duelos.',
  'bastion-afterdark': 'Um jogo de tiro em arena sem fim, com toque em dois direcionais, controles e co-op local.',
  'bluff-harbour': 'Dados mentirosos em uma taverna do porto, sozinho ou com amigos por link.',
  'boteco-presidente': 'O jogo de cartas Presidente, sozinho ou online com até seis pessoas.',
  'boteco-domino': 'Dominó de dupla como no boteco: sozinho, em um celular só ou online.',
  'boteco-porrinha': 'O jogo dos palitinhos escondidos: sozinho, em um celular só ou online com até seis pessoas.',
  'boteco-sueca': 'A sueca de duplas: sozinho com três fregueses ou online com até quatro pessoas.',
  'boteco-truco': 'Truco paulista: sozinho ou online, em dupla ou mano a mano.',
  'bozo-de-boteco': 'O bozó de boteco: cinco dados, um copo de couro e uma cartela.',
  'brine-and-brass': 'Pinball no convés de um navio de resgate em alto-mar.',
  'cluck-horizon': 'Uma encomenda, uma nave movida a sopa e oito setores de galinhas malcriadas.',
  'feira-furiosa': 'Um jogo de arena 3D: seis feirantes lutam três contra três, offline ou online com amigos.',
  'five-blooms': 'Aposte moedas de mentira, plante cinco sementes e leve o pote com o melhor canteiro.',
  inkslide: 'Desenhe uma pista no papel de caderno e veja uma lontra escorregar por ela.',
  'margin-and-mustard': 'Comande um império de hambúrguer do pasto à diretoria. A sátira é grátis.',
  'marrow-road': 'Defesa de torres na feira da colheita, contra quinze ondas de pragas.',
  'poeira-82': 'Corrida no estilo de 1982: leve o correio, ultrapasse para ganhar combustível e fuja da tempestade.',
  'pulse-vault': 'Um jogo de ritmo e plataforma com um botão, a 120 batidas por minuto.',
  'redline-labyrinth': 'Guie uma brasa por um labirinto de máquinas. Um toque encerra a corrida.',
  'rota-expressa': 'Corrida 3D sem fim: leve uma encomenda do pôr do sol no Rio à noite de Nova York.',
  'rota-nove': 'Corrida 3D sem fim: leve o correio expresso de Ipanema a Manhattan à noite.',
  'sand-circle': 'Aposte moedas de mentira em lutas de boxe, decididas por dados justos que você pode conferir.',
};
