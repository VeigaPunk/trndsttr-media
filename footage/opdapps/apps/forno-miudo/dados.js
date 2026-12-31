/* Forno Miúdo — todo o conteúdo do site e do app mora aqui.
   Cada prato: nome, história curta, preço, alergênicos e variações.
   Tudo tem { pt, en }. Nada de imagem: cada prato é desenhado em js/pratos.js */
window.FM = window.FM || {};

FM.idiomas = ['pt', 'en'];

FM.categorias = [
  { id: 'pao', rot: { pt: 'Pão', en: 'Bread' } },
  { id: 'entrada', rot: { pt: 'Entradas', en: 'Starters' } },
  { id: 'prato', rot: { pt: 'Pratos', en: 'Mains' } },
  { id: 'doce', rot: { pt: 'Doces', en: 'Desserts' } }
];

FM.alergenicos = {
  gluten: { pt: 'glúten', en: 'gluten' },
  leite: { pt: 'leite', en: 'milk' },
  ovo: { pt: 'ovo', en: 'egg' },
  peixe: { pt: 'peixe', en: 'fish' },
  soja: { pt: 'soja', en: 'soy' }
};

/* ───────────────────────── 14 pratos ───────────────────────── */
FM.pratos = [
  {
    id: 'pao-tres-dias',
    cat: 'pao',
    arte: 'pao',
    preco: 12,
    alerge: ['gluten'],
    veg: true,
    nome: { pt: 'Pão de três dias', en: 'Three-day bread' },
    historia: {
      pt: 'Massa de fermentação lenta, três dias na geladeira e uma hora na boca do forno, onde o calor é mais bravo. A casca estala quando sai.',
      en: 'Slow dough, three days in the cold and one hour in the mouth of the oven where the heat is fiercest. The crust cracks when it leaves.'
    },
    vars: [
      { id: 'puro', rot: { pt: 'Puro, com azeite da casa', en: 'Plain, with house olive oil' }, mais: 0 },
      { id: 'garrafa', rot: { pt: 'Com manteiga de garrafa', en: 'With bottled butter', }, mais: 4 },
      { id: 'alecrim', rot: { pt: 'Com azeite e alecrim', en: 'With olive oil and rosemary' }, mais: 5 }
    ]
  },
  {
    id: 'pastel-palmito',
    cat: 'entrada',
    arte: 'pastel',
    preco: 26,
    alerge: ['gluten', 'leite', 'ovo'],
    nome: { pt: 'Pastel de forno de palmito', en: 'Baked palm-heart pastry' },
    historia: {
      pt: 'Massa folhada de manteiga, pupunha em tiras e uma colher de requeijão só para segurar o recheio. Sai da telha fumegando.',
      en: 'Butter puff pastry, strips of pupunha palm and a spoon of requeijão just to hold the filling. It comes off the tile steaming.'
    },
    vars: [
      { id: 'palmito', rot: { pt: 'De palmito', en: 'Palm heart' }, mais: 0 },
      { id: 'coalho', rot: { pt: 'De palmito com queijo coalho', en: 'Palm heart and coalho cheese' }, mais: 4 }
    ]
  },
  {
    id: 'canastra-brasa',
    cat: 'entrada',
    arte: 'queijo',
    preco: 32,
    alerge: ['leite'],
    veg: true,
    nome: { pt: 'Canastra na brasa', en: 'Canastra cheese in the embers' },
    historia: {
      pt: 'Roda pequena de canastra, dourada por fora e derretida por dentro, com goiabada cascão cortada em fatias finas.',
      en: 'A small wheel of canastra cheese, golden outside and molten inside, with goiabada cascão cut into thin slices.'
    },
    vars: [
      { id: 'goiabada', rot: { pt: 'Com goiabada cascão', en: 'With goiabada cascão' }, mais: 6 },
      { id: 'mel', rot: { pt: 'Com mel e pimenta-do-reino', en: 'With honey and black pepper' }, mais: 5 }
    ]
  },
  {
    id: 'abobora-mel',
    cat: 'entrada',
    arte: 'abobora',
    preco: 28,
    alerge: [],
    veg: true,
    nome: { pt: 'Abóbora com mel e pimenta', en: 'Squash with honey and pepper' },
    historia: {
      pt: 'Cabotiá em fatias grossas, assada até a borda tostar, com mel de laranjeira e pimenta moída na hora, no moedor da mesa.',
      en: 'Thick slices of cabotiá squash, roasted until the edges catch, with orange-blossom honey and pepper ground at the table.'
    },
    vars: [
      { id: 'simples', rot: { pt: 'Só com mel e pimenta', en: 'Just honey and pepper' }, mais: 0 },
      { id: 'coalhada', rot: { pt: 'Com coalhada', en: 'With curd' }, mais: 5 }
    ]
  },
  {
    id: 'polenta',
    cat: 'prato',
    arte: 'polenta',
    preco: 34,
    alerge: ['leite'],
    veg: true,
    nome: { pt: 'Polenta de fubá mimoso', en: 'Fine cornmeal polenta' },
    historia: {
      pt: 'Fubá mimoso cozido em leite e terminado na brasa, numa frigideira de ferro. Chega com crosta na borda e mole no meio.',
      en: 'Fine cornmeal cooked in milk and finished over the embers in a cast-iron pan. Crisp at the rim, soft in the middle.'
    },
    vars: [
      { id: 'simples', rot: { pt: 'Simples, com crosta na borda', en: 'Plain, crisp at the rim' }, mais: 0 },
      { id: 'meia-cura', rot: { pt: 'Com queijo meia-cura', en: 'With half-cured cheese' }, mais: 8 },
      { id: 'ragu', rot: { pt: 'Com ragu de costela', en: 'With rib ragù' }, mais: 12 }
    ]
  },
  {
    id: 'frango-telha',
    cat: 'prato',
    arte: 'frango',
    preco: 52,
    alerge: [],
    nome: { pt: 'Frango caipira na telha', en: 'Farm chicken on the tile' },
    historia: {
      pt: 'Meio frango marinado em alho, limão e páprica, assado sobre uma telha de barro até a pele ficar de papel.',
      en: 'Half a farm chicken marinated in garlic, lime and paprika, roasted on a clay tile until the skin turns to paper.'
    },
    vars: [
      { id: 'meio', rot: { pt: 'Meia ave', en: 'Half bird' }, mais: 0 },
      { id: 'inteiro', rot: { pt: 'Ave inteira', en: 'Whole bird' }, mais: 34 }
    ]
  },
  {
    id: 'costelinha',
    cat: 'prato',
    arte: 'costela',
    preco: 58,
    alerge: ['soja'],
    nome: { pt: 'Costelinha em melado e cachaça', en: 'Ribs in molasses and cachaça' },
    historia: {
      pt: 'Costela de porco em forno baixo por seis horas, pincelada com melado e cachaça envelhecida nos últimos vinte minutos.',
      en: 'Pork ribs six hours in a low oven, brushed with molasses and aged cachaça in the last twenty minutes.'
    },
    vars: [
      { id: 'meia', rot: { pt: 'Meia costela', en: 'Half rack' }, mais: 0 },
      { id: 'inteira', rot: { pt: 'Costela inteira', en: 'Whole rack' }, mais: 30 }
    ]
  },
  {
    id: 'peixe-folha',
    cat: 'prato',
    arte: 'peixe',
    preco: 68,
    alerge: ['peixe'],
    nome: { pt: 'Peixe da barra na folha', en: 'Catch of the day on the leaf' },
    historia: {
      pt: 'Peixe inteiro aberto em borboleta, com manteiga de ervas, fechado numa folha de bananeira e enterrado na brasa.',
      en: 'A whole butterflied fish with herb butter, wrapped in a banana leaf and buried in the embers.'
    },
    vars: [
      { id: 'folha', rot: { pt: 'Na folha, com manteiga de ervas', en: 'On the leaf, with herb butter' }, mais: 0 },
      { id: 'farofa', rot: { pt: 'Na folha, com farofa de dendê', en: 'On the leaf, with dendê farofa' }, mais: 8 }
    ]
  },
  {
    id: 'batata-doce',
    cat: 'prato',
    arte: 'batata',
    preco: 24,
    alerge: ['leite'],
    veg: true,
    nome: { pt: 'Batata-doce na brasa com coalhada', en: 'Ember sweet potato with curd' },
    historia: {
      pt: 'Batata-doce assada inteira na brasa até soltar caldo, aberta ao meio e coberta de coalhada e cebolinha.',
      en: 'Sweet potato roasted whole in the embers until it runs with juice, split open and covered with curd and chives.'
    },
    vars: [
      { id: 'coalhada', rot: { pt: 'Com coalhada e cebolinha', en: 'With curd and chives' }, mais: 0 },
      { id: 'garrafa', rot: { pt: 'Com manteiga de garrafa', en: 'With bottled butter' }, mais: 4 }
    ]
  },
  {
    id: 'linguica-serra',
    cat: 'prato',
    arte: 'linguica',
    preco: 38,
    alerge: [],
    nome: { pt: 'Linguiça da serra com feijão', en: 'Serra sausage with beans' },
    historia: {
      pt: 'Linguiça curada em casa, assada em gomos sobre a grelha do forno, com vinagrete morno de feijão-fradinho.',
      en: 'Sausage cured in house, roasted in chunks on the oven grate, with a warm black-eyed-pea vinaigrette.'
    },
    vars: [
      { id: 'meia', rot: { pt: 'Meia porção', en: 'Half portion' }, mais: 0 },
      { id: 'inteira', rot: { pt: 'Porção inteira', en: 'Whole portion' }, mais: 18 }
    ]
  },
  {
    id: 'bolo-fuba',
    cat: 'doce',
    arte: 'bolo',
    preco: 18,
    alerge: ['gluten', 'leite', 'ovo'],
    veg: true,
    nome: { pt: 'Bolo de fubá de tacho', en: 'Skillet cornmeal cake' },
    historia: {
      pt: 'Bolo de fubá assado em tacho de ferro, com crosta queimadinha de baixo e erva-doce na massa.',
      en: 'Cornmeal cake baked in an iron pan, with a scorched bottom crust and fennel seed through the batter.'
    },
    vars: [
      { id: 'fatia', rot: { pt: 'Uma fatia', en: 'One slice' }, mais: 0 },
      { id: 'tacho', rot: { pt: 'O tacho inteiro', en: 'The whole pan' }, mais: 28 }
    ]
  },
  {
    id: 'quindim',
    cat: 'doce',
    arte: 'quindim',
    preco: 16,
    alerge: ['leite', 'ovo'],
    veg: true,
    nome: { pt: 'Quindim de forno', en: 'Baked quindim' },
    historia: {
      pt: 'Gema, coco fresco e açúcar, assado em banho-maria dentro do forno. Brilha como se tivesse verniz.',
      en: 'Yolk, fresh coconut and sugar, baked in a water bath inside the oven. It shines as if varnished.'
    },
    vars: [
      { id: 'um', rot: { pt: 'Um', en: 'One' }, mais: 0 },
      { id: 'dois', rot: { pt: 'Dois', en: 'Two' }, mais: 14 }
    ]
  },
  {
    id: 'pessego-azul',
    cat: 'doce',
    arte: 'pessego',
    preco: 26,
    alerge: ['leite'],
    veg: true,
    nome: { pt: 'Pêssego assado com queijo azul', en: 'Roast peach with blue cheese' },
    historia: {
      pt: 'Metade de pêssego em calda com queijo azul esfarelado, dez minutos de brasa alta e pimenta-rosa no fim.',
      en: 'Half a peach in syrup with crumbled blue cheese, ten minutes of fierce embers and pink pepper at the end.'
    },
    vars: [
      { id: 'uma', rot: { pt: 'Uma metade', en: 'One half' }, mais: 0 },
      { id: 'duas', rot: { pt: 'Duas metades', en: 'Two halves' }, mais: 12 }
    ]
  },
  {
    id: 'curau',
    cat: 'doce',
    arte: 'curau',
    preco: 16,
    alerge: ['leite'],
    veg: true,
    nome: { pt: 'Curau de milho verde', en: 'Green-corn curau' },
    historia: {
      pt: 'Milho verde ralado na hora, cozido com leite e açúcar até engrossar, com canela por cima e uma pitada de sal.',
      en: 'Green corn grated to order, cooked with milk and sugar until thick, cinnamon on top and a pinch of salt.'
    },
    vars: [
      { id: 'quente', rot: { pt: 'Quente, com canela', en: 'Warm, with cinnamon' }, mais: 0 },
      { id: 'canastra', rot: { pt: 'Com lascas de canastra', en: 'With shaved canastra' }, mais: 6 }
    ]
  }
];

/* ───────────────────────── Textos da interface ───────────────────────── */
FM.ui = {
  'marca': { pt: 'Forno Miúdo', en: 'Forno Miúdo' },
  'pular': { pt: 'Pular para o conteúdo', en: 'Skip to content' },
  'site.titulo': { pt: 'Forno Miúdo — seis pratos por fornada', en: 'Forno Miúdo — six dishes per bake' },
  'cardapio.tituloDoc': { pt: 'Cardápio — Forno Miúdo', en: 'Menu — Forno Miúdo' },
  'app.tituloDoc': { pt: 'Pedidos — Forno Miúdo', en: 'Orders — Forno Miúdo' },
  'nav.forno': { pt: 'O forno', en: 'The oven' },
  'nav.cardapio': { pt: 'Cardápio', en: 'Menu' },
  'nav.app': { pt: 'Pedidos', en: 'Orders' },
  'nav.rotulo': { pt: 'Navegação principal', en: 'Main navigation' },
  'idioma': { pt: 'English', en: 'Português' },
  'idioma.curto': { pt: 'EN', en: 'PT' },

  /* site */
  'hero.kicker': { pt: 'Forno a lenha · seis lugares · vinte minutos', en: 'Wood oven · six places · twenty minutes' },
  'hero.titulo': { pt: 'Cabem seis pratos por fornada.', en: 'Six dishes fit per bake.' },
  'hero.lead': {
    pt: 'O forno do Miúdo é pequeno de propósito. Tudo sai de vinte em vinte minutos, e cada fornada tem seis lugares — nem um a mais. O que não cabe hoje espera a próxima.',
    en: 'Miúdo’s oven is small on purpose. Everything comes out twenty minutes apart, and every bake has six places — not one more. What doesn’t fit waits for the next.'
  },
  'hero.ctaMenu': { pt: 'Ver o cardápio', en: 'See the menu' },
  'hero.ctaApp': { pt: 'Montar meu pedido', en: 'Build my order' },
  'forno.rotulo': { pt: 'O forno visto de cima, com seis lugares', en: 'The oven seen from above, with six places' },
  'forno.proxima': { pt: 'Próxima fornada', en: 'Next bake' },
  'forno.abreEm': { pt: 'abre em', en: 'opens in' },
  'forno.agora': { pt: 'abrindo agora', en: 'opening now' },
  'forno.lugares': { pt: '{n} de 6 lugares livres', en: '{n} of 6 places free' },
  'forno.cheia': { pt: 'Fornada cheia · a próxima abre em 20 min', en: 'Bake full · the next opens in 20 min' },
  'forno.legendaLivre': { pt: 'livre', en: 'free' },
  'forno.legendaOcupado': { pt: 'ocupado', en: 'taken' },
  'forno.legendaBrasa': { pt: 'brasa', en: 'embers' },
  'como.kicker': { pt: 'Como funciona', en: 'How it works' },
  'como.titulo': { pt: 'Três passos, seis lugares', en: 'Three steps, six places' },
  'como.p1t': { pt: 'Escolha os pratos', en: 'Pick the dishes' },
  'como.p1d': {
    pt: 'Cada prato do pedido ocupa um lugar no forno. Dois pratos, dois lugares.',
    en: 'Every dish in the order takes one place in the oven. Two dishes, two places.'
  },
  'como.p2t': { pt: 'Pegue uma fornada', en: 'Take a bake' },
  'como.p2d': {
    pt: 'As fornadas abrem de vinte em vinte minutos. O app mostra quais ainda têm lugar livre e quantos.',
    en: 'Bakes open every twenty minutes. The app shows which ones still have room, and how much.'
  },
  'como.p3t': { pt: 'Acompanhe até a mesa', en: 'Follow it to the table' },
  'como.p3d': {
    pt: 'Você vê o prato na fila, entrar no forno, sair e chegar. Sem senha de espera, sem adivinhar o tempo.',
    en: 'You watch your dish queue, go into the oven, come out and arrive. No pager, no guessing the time.'
  },
  'casa.kicker': { pt: 'A casa', en: 'The house' },
  'casa.titulo': { pt: 'Pequeno de propósito', en: 'Small on purpose' },
  'casa.p1': {
    pt: 'A boca do forno tem um metro e quarenta e a soleira tem seis lugares. Foi construído assim porque a cozinha é do tamanho de uma mesa de jantar e a lenha vem de um sítio a nove quilômetros.',
    en: 'The mouth of the oven is a metre forty wide and the hearth has six places. It was built that way because the kitchen is the size of a dinner table and the firewood comes from a smallholding nine kilometres away.'
  },
  'casa.p2': {
    pt: 'Não há fritadeira, não há pressa. Entre uma fornada e outra a equipe tira a cinza, abre a massa e põe a mesa.',
    en: 'There is no fryer and there is no hurry. Between one bake and the next the crew rakes the ash, opens the dough and sets the table.'
  },
  'destaques.kicker': { pt: 'Para começar', en: 'To start' },
  'destaques.titulo': { pt: 'Sempre na primeira fornada', en: 'Always in the first bake' },
  'destaques.ver': { pt: 'Ver os catorze pratos', en: 'See all fourteen dishes' },
  'casa.f1': { pt: 'lugares na soleira do forno', en: 'places on the oven hearth' },
  'casa.f2': { pt: 'minutos entre uma fornada e outra', en: 'minutes between one bake and the next' },
  'casa.f3': { pt: 'forno a lenha, sem fritadeira e sem pressa', en: 'wood oven, no fryer and no hurry' },

  /* cardápio */
  'cardapio.kicker': { pt: 'Cardápio', en: 'Menu' },
  'cardapio.titulo': { pt: 'Catorze pratos, um forno', en: 'Fourteen dishes, one oven' },
  'cardapio.lead': {
    pt: 'Todos vão ao mesmo forno e todos saem em fornadas. Preços em reais, porções para dividir.',
    en: 'All of them go into the same oven and all come out in bakes. Prices in reais, portions to share.'
  },
  'busca.rotulo': { pt: 'Buscar no cardápio', en: 'Search the menu' },
  'busca.ph': { pt: 'Buscar prato ou ingrediente', en: 'Search dish or ingredient' },
  'busca.limpar': { pt: 'Limpar busca', en: 'Clear search' },
  'filtro.categoria': { pt: 'Categoria', en: 'Category' },
  'filtro.extras': { pt: 'Restrições', en: 'Restrictions' },
  'filtro.tudo': { pt: 'Tudo', en: 'All' },
  'filtro.semGluten': { pt: 'Sem glúten', en: 'No gluten' },
  'filtro.semLeite': { pt: 'Sem leite', en: 'No milk' },
  'filtro.vegetariano': { pt: 'Vegetariano', en: 'Vegetarian' },
  'res.um': { pt: '1 prato', en: '1 dish' },
  'res.varios': { pt: '{n} pratos', en: '{n} dishes' },
  'vazio.titulo': { pt: 'Nada no forno com esses filtros', en: 'Nothing in the oven with those filters' },
  'vazio.texto': { pt: 'Tire um filtro ou busque por outro ingrediente.', en: 'Drop a filter or try another ingredient.' },
  'vazio.limpar': { pt: 'Limpar filtros', en: 'Clear filters' },
  'prato.contem': { pt: 'Contém', en: 'Contains' },
  'prato.semAlerge': { pt: 'Sem alergênicos declarados', en: 'No declared allergens' },
  'prato.variacoes': { pt: 'Variações', en: 'Variations' },
  'prato.pedir': { pt: 'Pedir no app', en: 'Order in the app' },
  'prato.pedirAria': { pt: 'Pedir {prato} no app do celular', en: 'Order {prato} in the phone app' },

  /* app */
  'app.kicker': { pt: 'App de pedidos', en: 'Order app' },
  'app.titulo': { pt: 'Meu pedido', en: 'My order' },
  'app.lead': { pt: 'Monte, escolha a fornada com lugar livre, acompanhe até a mesa.', en: 'Build it, take a bake with a free place, follow it to the table.' },
  'aba.rotulo': { pt: 'Telas do app', en: 'App screens' },
  'aba.montar': { pt: 'Montar', en: 'Build' },
  'aba.acompanhar': { pt: 'Acompanhar', en: 'Track' },
  'buscaApp.rotulo': { pt: 'Buscar prato para o pedido', en: 'Search a dish for the order' },
  'buscaApp.ph': { pt: 'Buscar prato', en: 'Search a dish' },
  'lista.vazio': { pt: 'Nenhum prato com esse nome. Tente “polenta”.', en: 'No dish by that name. Try “polenta”.' },
  'lista.abrir': { pt: 'Escolher {prato}', en: 'Choose {prato}' },
  'folha.titulo': { pt: 'Como você quer?', en: 'How would you like it?' },
  'folha.fechar': { pt: 'Fechar', en: 'Close' },
  'folha.add': { pt: 'Adicionar ao pedido', en: 'Add to the order' },
  'folha.contem': { pt: 'Contém', en: 'Contains' },
  'carrinho.titulo': { pt: 'Seu pedido', en: 'Your order' },
  'carrinho.vazio': { pt: 'O pedido está vazio. Toque num prato para escolher a variação.', en: 'The order is empty. Tap a dish to choose a variation.' },
  'carrinho.lugarUm': { pt: '1 de 6 lugares', en: '1 of 6 places' },
  'carrinho.lugares': { pt: '{n} de 6 lugares', en: '{n} of 6 places' },
  'carrinho.total': { pt: 'Total', en: 'Total' },
  'carrinho.esvaziar': { pt: 'Esvaziar', en: 'Empty' },
  'carrinho.remover': { pt: 'Remover {prato} do pedido', en: 'Remove {prato} from the order' },
  'fornada.titulo': { pt: 'Escolher fornada', en: 'Choose a bake' },
  'fornada.espera': { pt: 'Escolha um prato para liberar as fornadas.', en: 'Pick a dish to unlock the bakes.' },
  'fornada.cheiaComVoce': { pt: 'Cheia com o seu pedido', en: 'Full with your order' },
  'fornada.ajuda': { pt: 'Cada prato ocupa um dos seis lugares do forno.', en: 'Every dish takes one of the oven’s six places.' },
  'fornada.tituloOpcao': { pt: 'Fornada das {h}', en: 'The {h} bake' },
  'fornada.curta': { pt: 'fornada das {h}', en: '{h} bake' },
  'fornada.em': { pt: 'em {t}', en: 'in {t}' },
  'fornada.agora': { pt: 'abre agora', en: 'opening now' },
  'fornada.livreUm': { pt: '1 lugar livre', en: '1 place free' },
  'fornada.livres': { pt: '{n} lugares livres', en: '{n} places free' },
  'fornada.cheia': { pt: 'Fornada cheia', en: 'Bake full' },
  'fornada.naoCabe': { pt: 'Não cabe: {n} lugares livres', en: 'Won’t fit: {n} places free' },
  'confirmar': { pt: 'Confirmar pedido', en: 'Confirm order' },
  'confirmar.ocupado': { pt: 'Confirmando…', en: 'Confirming…' },
  'erro.semItens': { pt: 'Escolha ao menos um prato antes de confirmar.', en: 'Pick at least one dish before confirming.' },
  'erro.semFornada': { pt: 'Escolha uma fornada com lugar livre.', en: 'Choose a bake with a free place.' },
  'erro.cheia': { pt: 'Essa fornada encheu enquanto você escolhia. Escolhemos a próxima com lugar.', en: 'That bake filled up while you were choosing. We picked the next one with room.' },
  'erro.seis': { pt: 'Uma fornada tem seis lugares. Seu pedido já está completo.', en: 'A bake has six places. Your order is already full.' },
  'ok.texto': { pt: 'Sua fornada é a das {h}. Acompanhe aqui.', en: 'Your bake is the {h} one. Follow it here.' },
  'acomp.fornada': { pt: 'Fornada das {h}', en: 'The {h} bake' },
  'acomp.seusLugaresUm': { pt: '1 lugar seu nesta fornada', en: '1 of your places in this bake' },
  'acomp.seusLugares': { pt: '{n} lugares seus nesta fornada', en: '{n} of your places in this bake' },
  'acomp.lugar': { pt: 'lugar {n}', en: 'place {n}' },
  'acomp.demo': { pt: 'Demonstração: nenhum pedido é preparado de verdade.', en: 'Demo: no order is really cooked.' },
  'acomp.vazioT': { pt: 'Nenhum pedido no forno', en: 'No order in the oven' },
  'acomp.vazioD': { pt: 'Monte um pedido e escolha uma fornada com lugar livre.', en: 'Build an order and pick a bake with a free place.' },
  'acomp.irMontar': { pt: 'Montar pedido', en: 'Build an order' },
  'acomp.apagar': { pt: 'Apagar pedidos já servidos', en: 'Delete served orders' },
  'acomp.apagado': { pt: 'Pedidos servidos apagados.', en: 'Served orders deleted.' },
  'etapa.fila': { pt: 'Na fila do forno', en: 'Queued for the oven' },
  'etapa.forno': { pt: 'No forno', en: 'In the oven' },
  'etapa.saindo': { pt: 'Saindo do forno', en: 'Coming out of the oven' },
  'etapa.mesa': { pt: 'Na mesa', en: 'At the table' },
  'tempo.restante': { pt: 'faltam {t}', en: '{t} to go' },
  'tempo.servido': { pt: 'servido', en: 'served' },
  'remarcado': { pt: 'A fornada das {de} passou. Movemos seu pedido para as {para}.', en: 'The {de} bake passed. We moved your order to {para}.' },
  'toast.add': { pt: '{prato} no pedido', en: '{prato} added' },

  /* rodapé */
  'rodape.demo': {
    pt: 'Demonstração: o Forno Miúdo é um restaurante fictício. Nada aqui é preparado, cobrado ou entregue de verdade.',
    en: 'Demo: Forno Miúdo is a fictional restaurant. Nothing here is cooked, charged or delivered for real.'
  },
  'rodape.horario': { pt: 'De quarta a domingo, das 18h até a última fornada.', en: 'Wednesday to Sunday, from 6 pm until the last bake.' },
  'rodape.feito': {
    pt: 'Feito em HTML, CSS e JS puros, sem servidor: o pedido fica guardado no seu aparelho e funciona sem internet. Sem fotos, cada prato é um desenho em SVG.',
    en: 'Built with plain HTML, CSS and JS, no server: your order stays on your device and works offline. No photographs, every dish is an SVG drawing.'
  },
  'rodape.rotulo': { pt: 'Rodapé', en: 'Footer' }
};
