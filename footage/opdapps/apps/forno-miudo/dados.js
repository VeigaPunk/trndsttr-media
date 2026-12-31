/* Forno Miúdo — todo o conteúdo em um só lugar.
   O desenho de cada prato (SVG) mora em js/desenhos.js, ligado pelo campo "desenho". */

const FORNO = {
  passoMin: 20,        // uma fornada a cada 20 minutos
  lugares: 6,          // seis lugares por fornada
  assaduraMin: 18,     // tempo de forno na história da casa
  mesaMin: 3,          // do forno até a mesa na história da casa
  antecedenciaMin: 2,  // precisa de 2 min de folga para entrar na próxima fornada
  demoFilaSeg: 5,      // demonstração: 5 segundos na fila antes de entrar no forno
  demoFornoSeg: 28,    // demonstração: 28 segundos assando
  demoMesaSeg: 40      // demonstração: 40 segundos do forno (entrada) até a mesa
};

const ALERGENOS = {
  gluten:  { pt: 'glúten',   en: 'gluten' },
  leite:   { pt: 'leite',    en: 'milk' },
  ovo:     { pt: 'ovo',      en: 'egg' },
  peixe:   { pt: 'peixe',    en: 'fish' },
  gergelim:{ pt: 'gergelim', en: 'sesame' },
  soja:    { pt: 'soja',     en: 'soy' }
};

const CATEGORIAS = [
  { id: 'paes',    nome: { pt: 'Pães e massas',   en: 'Breads & doughs' } },
  { id: 'brasa',   nome: { pt: 'Da brasa',        en: 'From the embers' } },
  { id: 'panelas', nome: { pt: 'Das panelas',     en: 'From the pans' } },
  { id: 'doces',   nome: { pt: 'Doces de forno',  en: 'Sweet bakes' } }
];

const PRATOS = [
  {
    id: 'pao-de-fornada', desenho: 'pao', cat: 'paes', preco: 1800, veg: true, destaque: true,
    alg: ['gluten', 'leite'],
    nome: { pt: 'Pão de Fornada', en: 'Batch Bread' },
    historia: {
      pt: 'Fermenta desde a véspera e termina na boca do forno, enquanto a lenha ainda estala. Vem em três fatias grossas, para dividir — ou não.',
      en: 'It proves overnight and finishes at the mouth of the oven while the wood still crackles. Three thick slices, for sharing — or not.'
    },
    variacoes: [
      { id: 'manteiga', mais: 0,   pt: 'com manteiga de garrafa',       en: 'with clarified butter' },
      { id: 'azeite',   mais: 0,   pt: 'com azeite e flor de sal',     en: 'with olive oil and flaky salt' },
      { id: 'mel',      mais: 400, pt: 'com mel e pimenta-do-reino',    en: 'with honey and black pepper' }
    ]
  },
  {
    id: 'focaccia-cebola', desenho: 'focaccia', cat: 'paes', preco: 3200, veg: true,
    alg: ['gluten'],
    nome: { pt: 'Focaccia de Cebola Assada', en: 'Roast Onion Focaccia' },
    historia: {
      pt: 'Massa alta, azeite até a borda e cebola que passou a tarde na brasa até ficar doce. Sai cortada em quatro.',
      en: 'Tall dough, oil to the edge and onions that spent the afternoon on the embers until sweet. Comes cut in four.'
    },
    variacoes: [
      { id: 'sal',     mais: 0,   pt: 'só com flor de sal',        en: 'flaky salt only' },
      { id: 'canastra',mais: 600, pt: 'com canastra ralado',       en: 'with grated canastra cheese' },
      { id: 'alecrim', mais: 0,   pt: 'com alecrim e limão',       en: 'with rosemary and lemon' }
    ]
  },
  {
    id: 'pastel-de-vento', desenho: 'pastel', cat: 'paes', preco: 2600, veg: true,
    alg: ['gluten', 'leite'],
    nome: { pt: 'Pastel de Vento com Queijo Coalho', en: 'Wind Pastry with Coalho Cheese' },
    historia: {
      pt: 'A massa estica até ficar transparente e assa na boca do forno com o queijo ainda esticando. Dois pastéis, e só.',
      en: 'The dough is stretched until see-through and baked at the mouth of the oven, cheese still pulling. Two pastries, and no more.'
    },
    variacoes: [
      { id: 'coalho', mais: 0,   pt: 'queijo coalho puro',    en: 'plain coalho cheese' },
      { id: 'melado', mais: 300, pt: 'com melado de cana',    en: 'with cane syrup' }
    ]
  },
  {
    id: 'margherita-miuda', desenho: 'margherita', cat: 'paes', preco: 5200, veg: true, destaque: true,
    alg: ['gluten', 'leite'],
    nome: { pt: 'Margherita Miúda', en: 'Small Oven Margherita' },
    historia: {
      pt: 'Trinta centímetros que caberiam num forno grande — mas aqui não existe forno grande. Tomate italiano, mussarela e manjericão colhido na hora.',
      en: 'Thirty centimetres that would fit a big oven — but there is no big oven here. Italian tomato, mozzarella and basil picked at the last minute.'
    },
    variacoes: [
      { id: 'classica',  mais: 0,    pt: 'clássica',                    en: 'classic' },
      { id: 'calabresa', mais: 900,  pt: 'com calabresa artesanal',     en: 'with artisan calabresa sausage' },
      { id: 'burrata',   mais: 1100, pt: 'com burrata no fim',          en: 'with burrata on top' }
    ]
  },
  {
    id: 'beringela-tahine', desenho: 'beringela', cat: 'brasa', preco: 3800, veg: true,
    alg: ['gergelim'],
    nome: { pt: 'Beringela na Brasa com Tahine', en: 'Ember Eggplant with Tahini' },
    historia: {
      pt: 'A beringela tosta direto sobre a brasa até a casca soltar. Vai para o prato com tahine batido e azeite verde.',
      en: 'The eggplant chars right on the embers until the skin lets go. Served with whipped tahini and green oil.'
    },
    variacoes: [
      { id: 'hortela', mais: 0, pt: 'com hortelã e azeite',      en: 'with mint and olive oil' },
      { id: 'picante', mais: 0, pt: 'com pimenta calabresa',     en: 'with chilli flakes' },
      { id: 'limao',   mais: 0, pt: 'com limão-siciliano',       en: 'with Sicilian lemon' }
    ]
  },
  {
    id: 'sardinha-na-brasa', desenho: 'sardinha', cat: 'brasa', preco: 4600, veg: false,
    alg: ['peixe', 'gluten'],
    nome: { pt: 'Sardinha na Brasa com Pão Quente', en: 'Ember Sardines with Warm Bread' },
    historia: {
      pt: 'Sardinha inteira, sal grosso, dois minutos de cada lado na brasa alta. Chega com pão quente para passar no azeite que sobrou.',
      en: 'Whole sardines, coarse salt, two minutes each side over high embers. Served with warm bread to mop up the oil.'
    },
    variacoes: [
      { id: 'duas',   mais: 0,    pt: 'duas sardinhas',   en: 'two sardines' },
      { id: 'quatro', mais: 1800, pt: 'quatro sardinhas', en: 'four sardines' }
    ]
  },
  {
    id: 'cabotia-canastra', desenho: 'cabotia', cat: 'brasa', preco: 4200, veg: true,
    alg: ['leite'],
    nome: { pt: 'Cabotiá Assado com Canastra', en: 'Roast Squash with Canastra' },
    historia: {
      pt: 'Fatias grossas de cabotiá que pegam cor no forno e recebem canastra derretido por cima. Melado, se você quiser.',
      en: 'Thick slices of squash that take colour in the oven and get melted canastra on top. Cane syrup, if you like.'
    },
    variacoes: [
      { id: 'simples', mais: 0,   pt: 'com canastra derretido', en: 'with melted canastra' },
      { id: 'melado',  mais: 200, pt: 'com melado de cana',     en: 'with cane syrup' }
    ]
  },
  {
    id: 'polenta-ragu', desenho: 'polenta', cat: 'panelas', preco: 5800, veg: false,
    alg: ['leite'],
    nome: { pt: 'Polenta Assada com Ragu de Costela', en: 'Baked Polenta with Short-Rib Ragu' },
    historia: {
      pt: 'A polenta cozinha devagar no leite e termina no forno, formando uma casquinha. O ragu de costela passou a tarde na panela.',
      en: 'The polenta cooks slowly in milk and finishes in the oven until a crust forms. The short-rib ragu spent the afternoon in the pot.'
    },
    variacoes: [
      { id: 'simples',   mais: 0,   pt: 'porção individual',            en: 'single portion' },
      { id: 'gratinada', mais: 700, pt: 'gratinada com canastra',       en: 'gratinated with canastra' }
    ]
  },
  {
    id: 'frango-caipira', desenho: 'frango', cat: 'panelas', preco: 6200, veg: false,
    alg: ['gluten'],
    nome: { pt: 'Frango Caipira na Panela de Ferro', en: 'Free-Range Chicken in an Iron Pan' },
    historia: {
      pt: 'Frango de quintal, alho e cebola, tampado na panela de ferro até o caldo reduzir. Vai à mesa com farofa de pão da casa.',
      en: 'Backyard chicken, garlic and onion, covered in the iron pan until the broth reduces. Served with crumbs of our own bread.'
    },
    variacoes: [
      { id: 'inteira', mais: 0,   pt: 'porção inteira',   en: 'full portion' },
      { id: 'angu',    mais: 900, pt: 'com angu de milho', en: 'with cornmeal angu' }
    ]
  },
  {
    id: 'costelinha-ferro', desenho: 'costelinha', cat: 'panelas', preco: 7400, veg: false,
    alg: ['soja'],
    nome: { pt: 'Costelinha em Panela de Ferro com Laranja', en: 'Pork Ribs in an Iron Pan with Orange' },
    historia: {
      pt: 'Costelinha dourada na panela, molho de laranja e pimenta. Volta ao forno para a crosta ficar no ponto e chega fumegando.',
      en: 'Ribs browned in the pan, orange and pepper sauce. Back into the oven for the crust, then straight to the table, still steaming.'
    },
    variacoes: [
      { id: 'um',    mais: 0,    pt: 'porção para um',             en: 'portion for one' },
      { id: 'dobro', mais: 3600, pt: 'porção dobrada, para dividir', en: 'double portion, to share' }
    ]
  },
  {
    id: 'torta-cebola-tomate', desenho: 'torta', cat: 'paes', preco: 4400, veg: true,
    alg: ['gluten', 'leite', 'ovo'],
    nome: { pt: 'Torta de Cebola e Tomate Confit', en: 'Onion and Confit Tomato Tart' },
    historia: {
      pt: 'Cebola em pétalas e tomate confit assados devagar até a borda ficar crocante. Sai inteira, em quatro fatias.',
      en: 'Onion petals and confit tomatoes baked slowly until the rim turns crisp. Comes whole, cut in four.'
    },
    variacoes: [
      { id: 'inteira', mais: 0,   pt: 'inteira, quatro fatias',    en: 'whole, four slices' },
      { id: 'salada',  mais: 800, pt: 'com salada de folhas',      en: 'with a leaf salad' }
    ]
  },
  {
    id: 'queijo-na-telha', desenho: 'queijo', cat: 'brasa', preco: 3600, veg: true,
    alg: ['leite'],
    nome: { pt: 'Canastra na Telha com Melado', en: 'Canastra Cheese on the Tile' },
    historia: {
      pt: 'Queijo curado derrete sobre a telha de barro até a borda borbulhar. Melado de cana por cima e nada mais.',
      en: 'Cured cheese melts on the clay tile until the edge bubbles. Cane syrup on top and nothing else.'
    },
    variacoes: [
      { id: 'melado',    mais: 0,   pt: 'com melado de cana', en: 'with cane syrup' },
      { id: 'goiabada',  mais: 300, pt: 'com goiabada',       en: 'with guava paste' }
    ]
  },
  {
    id: 'romeu-julieta', desenho: 'romeu', cat: 'doces', preco: 2400, veg: true,
    alg: ['leite', 'gluten'],
    nome: { pt: 'Romeu e Julieta de Forno', en: 'Baked Romeu and Julieta' },
    historia: {
      pt: 'Queijo fresco e goiabada derretem juntos até formarem uma crosta dourada. Servido morno, em dois pedaços.',
      en: 'Fresh cheese and guava paste melt together until a golden crust forms. Served warm, in two pieces.'
    },
    variacoes: [
      { id: 'morno',    mais: 0,   pt: 'servido morno',              en: 'served warm' },
      { id: 'sorvete',  mais: 600, pt: 'com sorvete de creme',       en: 'with a scoop of cream ice cream' }
    ]
  },
  {
    id: 'banana-brasa', desenho: 'banana', cat: 'doces', preco: 2200, veg: true, destaque: true,
    alg: [],
    nome: { pt: 'Banana na Brasa com Rapadura', en: 'Ember Banana with Rapadura' },
    historia: {
      pt: 'Banana-prata assada com casca na brasa, aberta ainda quente com rapadura ralada e canela. Sem farinha, sem leite, sem pressa.',
      en: 'Plantain-style banana roasted in its skin on the embers, split hot with grated rapadura and cinnamon. No flour, no milk, no hurry.'
    },
    variacoes: [
      { id: 'rapadura', mais: 0, pt: 'com rapadura ralada',  en: 'with grated rapadura' },
      { id: 'canela',   mais: 0, pt: 'só com canela',        en: 'cinnamon only' }
    ]
  }
];

const TEXTOS = {
  pt: {
    marca: 'Forno Miúdo',
    hero_local: 'Forno a lenha em Santa Tereza, Rio de Janeiro',
    hero_legenda_livre: 'Prato branco vazio: lugar livre',
    hero_legenda_ocupado: 'Prato com comida: lugar ocupado',
    car_versoes_rotulo: 'Versões',
    app_fornada_titulo: 'Escolha a fornada',
    app_fornada_texto: 'Cada fornada tem seis lugares e entra no forno de vinte em vinte minutos. Cada prato do seu pedido ocupa um lugar.',
    app_livre_rotulo: 'livre',
    app_seu: 'seu',
    app_ocupado_curto: 'ocupado',
    app_reservado_rotulo: 'reservado',
    app_lugares_resumo: '{meus} seus · {livres} livres de 6',
    app_fornada_escolhida: 'Fornada das {h}',
    app_pratos_titulo: 'Monte os pratos',
    app_sacola_rotulo: 'Seu pedido',
    app_cena_0: 'Na pedra da boca, esperando a vez',
    app_cena_1: 'Lá dentro, assando sobre a pedra quente',
    app_cena_2: 'Saindo do forno, ainda soltando vapor',
    app_cena_3: 'À mesa, prontos para comer',
    app_demo_40s: 'Demonstração: da entrada no forno até a mesa leva 40 segundos. É só acompanhar aqui.',
    app_usar_esta: 'Montar pratos',
    app_etapa_fila_x: 'Entra às {h}',
    app_etapa_forno_x: 'No forno até {h}',
    app_etapa_saiu_x: 'À mesa às {h}',
    app_etapa_mesa_x: 'Na mesa desde {h}',
    app_aviso_7: 'Os 6 lugares desta fornada já estão ocupados. Toque em “Revisar pedido” para tirar um prato, ou escolha outro horário.',
    app_aviso_passou: 'A fornada escolhida passou do horário. Guardei seus pratos para a fornada das {h}; toque em outro horário se preferir.',
    app_erro_cheia_acao: 'Não há lugar para tudo isso nesta fornada. Tire um prato na revisão ou escolha outro horário acima.',
    mesa_posta_aria: 'Mesa posta com os pratos do seu pedido',
    legenda_aria: 'Como ler os pratos no forno',
    proxima_aria: 'Próxima fornada',
    convite_titulo: 'Leve o forno no bolso',
    convite_texto: 'O mesmo app de pedidos direto no seu telefone.',
    convite_android: 'Baixar app para Android',
    convite_android_sub: 'Arquivo .apk · Android 8 ou mais novo',
    convite_iphone: 'Baixar pacote para iPhone',
    convite_iphone_sub: 'Arquivo .ipa · instalação por fora da App Store',
    convite_nota: 'Grátis, e nenhum pedido é cobrado.',
    app_falta_entrar: 'entra no forno em {t}',
    app_falta_forno: 'faltam {t} no forno',
    app_falta_mesa: 'chega à mesa em {t}',
    app_adicionar_rapido: 'Adicionar {nome}',
    app_na_fornada_1: '1 nesta fornada',
    app_na_fornada_n: '{n} nesta fornada',
    app_voltar: 'Voltar',
    app_anuncio_add: '{nome} entrou no lugar {n} da fornada.',
    hero_vivo: 'Ao vivo: de tempos em tempos entra mais um prato na boca do forno.',
    hero_proximas: 'Próximas fornadas',
    app_etapa_saiu_x: 'À mesa às {h}',
    pular: 'Pular para o conteúdo',
    nav_rotulo: 'Navegação principal',
    nav_inicio: 'Início',
    nav_cardapio: 'Cardápio',
    nav_casa: 'A casa',
    nav_app: 'O app',
    idioma_aria: 'Mudar para inglês',

    hero_titulo: 'Cabem seis pratos <em>no forno</em>. Nem um a mais.',
    hero_cta1: 'Ver o cardápio',
    hero_cta2: 'Montar meu pedido',
    tabua_rotulo: 'A próxima fornada',
    tabua_entra: 'entra no forno em',
    tabua_livres_1: '1 de 6 lugares livre',
    tabua_livres_n: '{n} de 6 lugares livres',
    tabua_cheia: 'Fornada cheia',
    tabua_cta: 'Reservar meu lugar',

    passos_titulo: 'Três passos e a brasa',
    passo1_t: 'Escolha a fornada',
    passo1_x: 'Cada fornada tem seis lugares. Você vê quais das próximas ainda têm espaço e reserva o seu antes de montar o pedido.',
    passo2_t: 'Monte os pratos',
    passo2_x: 'Um prato, um lugar. Se pedir quatro pratos, ocupa quatro dos seis — e o forno não aceita o sétimo.',
    passo3_t: 'Acompanhe até a mesa',
    passo3_x: 'A tela mostra o prato na fila, dentro do forno, saindo e chegando à mesa. Dezoito minutos de fogo e três de descanso.',

    destaque_titulo: 'Três pratos que valem a fornada',
    destaque_sub: 'Do pão que abre o forno ao doce que fecha a noite.',
    destaque_link: 'Ver os 14 pratos do cardápio',

    casa_titulo: 'Um forno do tamanho de uma janela',
    casa_p1: 'O forno veio de uma reforma no prédio vizinho: boca estreita, cúpula baixa, lugar para seis pratos de uma vez. Em vez de trocar por um maior, a gente aprendeu a cozinhar dentro dessa medida.',
    casa_p2: 'A cada vinte minutos a lenha está no ponto e seis pratos entram. Dezoito minutos depois, saem. Não tem prato feito na hora, não tem fritura e não tem pressa: quem chega sem lugar espera a próxima fornada, e é isso que dá o ritmo da casa.',
    casa_citacao: 'Seis lugares é pouco para um restaurante. É exatamente o certo para um forno.',
    casa_autor: 'Nilda Bandeira e Otávio Rangel, donos',
    casa_fato1_t: 'Lenha', casa_fato1_x: 'Eucalipto da serra, seco três meses.',
    casa_fato2_t: 'Massa', casa_fato2_x: 'Fermentação lenta, de um dia para o outro.',
    casa_fato3_t: 'Fornada', casa_fato3_x: 'Seis pratos a cada vinte minutos, todos os dias.',
    forno_aria: 'Desenho do forno a lenha visto de frente, com seis pratos na boca acesa',

    visita_titulo: 'Onde a lenha acende',
    visita_end: 'Rua do Forno Miúdo, 6, Santa Tereza',
    visita_hor: 'Todos os dias, o dia inteiro',
    visita_nota: 'Não reservamos mesa: reserva-se o lugar na fornada, e ele vale para a mesa. Também não fazemos entrega — o forno é longe demais para o prato chegar quente.',

    rodape_demo: 'Isto é uma demonstração. O Forno Miúdo, o cardápio, os preços e o app são fictícios: nenhum pedido é preparado nem cobrado.',
    rodape_feito: 'Feito com HTML, CSS e JavaScript, sem banco de dados. Funciona sem internet e guarda o seu pedido no aparelho.',

    car_titulo: 'Cardápio',
    car_sub: 'Catorze pratos que cabem no forno. Todos saem em fornadas de seis lugares, de vinte em vinte minutos.',
    car_busca: 'Buscar no cardápio',
    car_busca_ph: 'Nome, história ou ingrediente',
    limpar_busca: 'Limpar busca',
    car_filtro_cat: 'Categoria',
    car_todos: 'Todos',
    car_filtros: 'Filtros',
    car_veg: 'Vegetariano',
    car_sem_gluten: 'Sem glúten',
    car_sem_leite: 'Sem leite',
    car_res_1: '1 prato encontrado',
    car_res_n: '{n} pratos encontrados',
    car_nenhum_t: 'Nenhum prato assim',
    car_nenhum_x: 'Nada combina com “{q}”. Tente outro nome ou solte um filtro: o forno é pequeno, o cardápio não.',
    car_nenhum_x2: 'Nada combina com esses filtros. Solte um deles para ver mais pratos.',
    car_limpar: 'Limpar busca e filtros',
    car_alerg: 'Alergênicos',
    car_sem_alerg: 'Sem alergênicos declarados',
    car_veg_tag: 'Vegetariano',
    car_versoes_1: '1 versão',
    car_versoes_n: '{n} versões',
    car_pedir: 'Pedir no app',
    car_lista_rotulo: 'Pratos do cardápio',

    app_voltar_site: 'Site',
    app_passo2_sub_1: 'Resta 1 lugar nesta fornada.',
    app_passo2_sub_n: 'Restam {n} lugares nesta fornada.',
    app_passo2_cheia: 'Esta fornada está cheia. Escolha outra.',
    app_livres_1: '1 lugar livre',
    app_livres_n: '{n} lugares livres',
    app_cheia: 'cheia',
    app_busca_ph: 'Buscar prato',
    app_lista_rotulo: 'Pratos disponíveis',
    app_abrir_prato: 'Ver versões de {nome}',
    app_ficha_variacoes: 'Versão',
    app_ficha_qtd: 'Quantidade',
    app_menos: 'Menos um',
    app_mais: 'Mais um',
    app_adicionar: 'Adicionar {n} · {total}',
    app_adicionar_cheio: 'Sem lugar nesta fornada',
    app_ficha_alerg: 'Alergênicos',
    app_fechar: 'Fechar',
    app_barra_vazia: 'Escolha uma fornada e toque num prato',
    app_barra_1: '1 prato · {total}',
    app_barra_n: '{n} pratos · {total}',
    app_revisar: 'Revisar pedido',
    app_revisao_t: 'Confira antes de mandar',
    app_revisao_fornada: 'Fornada',
    app_revisao_lugares: 'Lugares',
    app_revisao_total: 'Total',
    app_revisao_enviar: 'Mandar para o forno',
    app_revisao_remover: 'Remover {nome}',
    app_pedido_t: 'Pedido nº {id}',
    app_etapa_fila: 'Fila do forno',
    app_etapa_forno: 'No forno',
    app_etapa_saiu: 'Saiu do forno',
    app_etapa_mesa: 'Na mesa',
    app_etapa_fila_x: 'Entra às {h}',
    app_etapa_forno_x: 'Sai às {h}',
    app_etapa_saiu_x: 'Descansa até {h}',
    app_etapa_mesa_x: 'Servido às {h}',
    app_feito: 'Pronto. Bom apetite.',
    app_novo: 'Fazer outro pedido',
    app_novo_nota: 'Que bom ter você à mesa. O forno segue aceso para a próxima fornada.',
    app_total: 'Total',
    app_rodape: 'Demonstração: o Forno Miúdo é fictício e nenhum pedido é preparado nem cobrado.',
  },

  en: {
    marca: 'Forno Miúdo',
    hero_local: 'Wood-fired oven in Santa Tereza, Rio de Janeiro',
    hero_legenda_livre: 'Empty white plate: seat free',
    hero_legenda_ocupado: 'Plate with food: seat taken',
    car_versoes_rotulo: 'Versions',
    app_fornada_titulo: 'Pick your batch',
    app_fornada_texto: 'Every batch has six seats and goes into the oven every twenty minutes. Each dish in your order takes one seat.',
    app_livre_rotulo: 'free',
    app_seu: 'yours',
    app_ocupado_curto: 'taken',
    app_reservado_rotulo: 'taken',
    app_lugares_resumo: '{meus} yours · {livres} of 6 free',
    app_fornada_escolhida: 'Batch at {h}',
    app_pratos_titulo: 'Build your plates',
    app_sacola_rotulo: 'Your order',
    app_cena_0: 'On the hearth, waiting its turn',
    app_cena_1: 'Inside, baking on the hot stone',
    app_cena_2: 'Coming out, still steaming',
    app_cena_3: 'On the table, ready to eat',
    app_demo_40s: 'Demo: from entering the oven to the table takes 40 seconds. Just watch it happen here.',
    app_usar_esta: 'Pick dishes',
    app_etapa_fila_x: 'Goes in at {h}',
    app_etapa_forno_x: 'In the oven until {h}',
    app_etapa_saiu_x: 'At the table at {h}',
    app_etapa_mesa_x: 'On the table since {h}',
    app_aviso_7: 'All 6 seats in this batch are taken. Tap “Review order” to remove a dish, or pick another time.',
    app_aviso_passou: 'Your chosen batch time has passed. We saved your dishes for the {h} batch — pick another time if you prefer.',
    app_erro_cheia_acao: 'Not enough room for all those dishes in this batch. Remove a dish in review or pick another time above.',
    mesa_posta_aria: 'Table set with the dishes from your order',
    legenda_aria: 'How to read the plates in the oven',
    proxima_aria: 'Next batch',
    convite_titulo: 'Take the oven with you',
    convite_texto: 'The same ordering app, right on your phone.',
    convite_android: 'Download Android app',
    convite_android_sub: '.apk file · Android 8 or newer',
    convite_iphone: 'Download iPhone package',
    convite_iphone_sub: '.ipa file · install outside the App Store',
    convite_nota: 'Free, and no order is charged.',
    app_falta_entrar: 'into the oven in {t}',
    app_falta_forno: '{t} left in the oven',
    app_falta_mesa: 'at the table in {t}',
    app_adicionar_rapido: 'Add {nome}',
    app_na_fornada_1: '1 in this batch',
    app_na_fornada_n: '{n} in this batch',
    app_voltar: 'Back',
    app_anuncio_add: '{nome} took seat {n} of the batch.',
    hero_vivo: 'Live: every few seconds another dish goes into the oven mouth.',
    hero_proximas: 'Next batches',
    app_etapa_saiu_x: 'At the table at {h}',
    pular: 'Skip to content',
    nav_rotulo: 'Main navigation',
    nav_inicio: 'Home',
    nav_cardapio: 'Menu',
    nav_casa: 'The house',
    nav_app: 'The app',
    idioma_aria: 'Switch to Portuguese',

    hero_titulo: 'Six plates fit <em>in the oven</em>. Not one more.',
    hero_cta1: 'See the menu',
    hero_cta2: 'Build my order',
    tabua_rotulo: 'The next batch',
    tabua_entra: 'goes into the oven in',
    tabua_livres_1: '1 of 6 seats free',
    tabua_livres_n: '{n} of 6 seats free',
    tabua_cheia: 'Batch full',
    tabua_cta: 'Book my seat',

    passos_titulo: 'Three steps and the embers',
    passo1_t: 'Pick the batch',
    passo1_x: 'Every batch holds six seats. You see which of the next ones still have room and book yours before you build the order.',
    passo2_t: 'Build the plates',
    passo2_x: 'One plate, one seat. Order four plates and you take four of the six — the oven will not take a seventh.',
    passo3_t: 'Follow it to the table',
    passo3_x: 'The screen shows the plate queued, in the oven, out of the oven and on the table. Eighteen minutes of fire, three of rest.',

    destaque_titulo: 'Three plates worth the batch',
    destaque_sub: 'From the bread that opens the oven to the sweet that closes the night.',
    destaque_link: 'See all 14 dishes',

    casa_titulo: 'An oven the size of a window',
    casa_p1: 'The oven came from a renovation next door: narrow mouth, low dome, room for six plates at a time. Instead of swapping it for a bigger one, we learned to cook inside that measure.',
    casa_p2: 'Every twenty minutes the wood is ready and six plates go in. Eighteen minutes later they come out. Nothing is made to order, nothing is fried and nothing is rushed: if you arrive without a seat you wait for the next batch, and that is what sets the rhythm of the house.',
    casa_citacao: 'Six seats is little for a restaurant. It is exactly right for an oven.',
    casa_autor: 'Nilda Bandeira and Otávio Rangel, owners',
    casa_fato1_t: 'Wood', casa_fato1_x: 'Eucalyptus from the hills, dried three months.',
    casa_fato2_t: 'Dough', casa_fato2_x: 'Slow fermentation, from one day to the next.',
    casa_fato3_t: 'Batch', casa_fato3_x: 'Six plates every twenty minutes, every day.',
    forno_aria: 'Drawing of the wood-fired oven seen from the front, six plates in the lit mouth',

    visita_titulo: 'Where the wood gets lit',
    visita_end: 'Rua do Forno Miúdo, 6, Santa Tereza',
    visita_hor: 'Every day, all day long',
    visita_nota: 'We do not take table reservations: you book a seat in the batch and it counts for the table too. We do not deliver either — the oven is too far for a plate to arrive hot.',

    rodape_demo: 'This is a demonstration. Forno Miúdo, its menu, prices and app are fictional: no order is cooked or charged.',
    rodape_feito: 'Built with HTML, CSS and JavaScript, no database. It works offline and keeps your order on this device.',

    car_titulo: 'Menu',
    car_sub: 'Fourteen dishes that fit the oven. All of them come out in batches of six seats, every twenty minutes.',
    car_busca: 'Search the menu',
    car_busca_ph: 'Name, story or ingredient',
    limpar_busca: 'Clear search',
    car_filtro_cat: 'Category',
    car_todos: 'All',
    car_filtros: 'Filters',
    car_veg: 'Vegetarian',
    car_sem_gluten: 'Gluten free',
    car_sem_leite: 'Milk free',
    car_res_1: '1 dish found',
    car_res_n: '{n} dishes found',
    car_nenhum_t: 'No dish like that',
    car_nenhum_x: 'Nothing matches “{q}”. Try another name or loosen a filter: the oven is small, the menu is not.',
    car_nenhum_x2: 'Nothing matches those filters. Loosen one of them to see more dishes.',
    car_limpar: 'Clear search and filters',
    car_alerg: 'Allergens',
    car_sem_alerg: 'No declared allergens',
    car_veg_tag: 'Vegetarian',
    car_versoes_1: '1 version',
    car_versoes_n: '{n} versions',
    car_pedir: 'Order in the app',
    car_lista_rotulo: 'Menu dishes',

    app_voltar_site: 'Site',
    app_passo2_sub_1: '1 seat left in this batch.',
    app_passo2_sub_n: '{n} seats left in this batch.',
    app_passo2_cheia: 'This batch is full. Pick another one.',
    app_livres_1: '1 seat free',
    app_livres_n: '{n} seats free',
    app_cheia: 'full',
    app_busca_ph: 'Search dishes',
    app_lista_rotulo: 'Available dishes',
    app_abrir_prato: 'See versions of {nome}',
    app_ficha_variacoes: 'Version',
    app_ficha_qtd: 'Quantity',
    app_menos: 'One less',
    app_mais: 'One more',
    app_adicionar: 'Add {n} · {total}',
    app_adicionar_cheio: 'No seat left in this batch',
    app_ficha_alerg: 'Allergens',
    app_fechar: 'Close',
    app_barra_vazia: 'Pick a batch and tap a dish',
    app_barra_1: '1 plate · {total}',
    app_barra_n: '{n} plates · {total}',
    app_revisar: 'Review order',
    app_revisao_t: 'Check before sending',
    app_revisao_fornada: 'Batch',
    app_revisao_lugares: 'Seats',
    app_revisao_total: 'Total',
    app_revisao_enviar: 'Send to the oven',
    app_revisao_remover: 'Remove {nome}',
    app_pedido_t: 'Order #{id}',
    app_etapa_fila: 'Oven queue',
    app_etapa_forno: 'In the oven',
    app_etapa_saiu: 'Out of the oven',
    app_etapa_mesa: 'On the table',
    app_etapa_fila_x: 'Goes in at {h}',
    app_etapa_forno_x: 'Out at {h}',
    app_etapa_saiu_x: 'Rests until {h}',
    app_etapa_mesa_x: 'Served at {h}',
    app_feito: 'Done. Enjoy it.',
    app_novo: 'Start another order',
    app_novo_nota: 'So glad to have had you at the table. The oven stays lit for the next batch.',
    app_total: 'Total',
    app_rodape: 'Demonstration: Forno Miúdo is fictional and no order is cooked or charged.',
  }
};
