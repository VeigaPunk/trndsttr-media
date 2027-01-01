/* =========================================================
   Bar Quinto Risco — todo o conteúdo mora aqui.
   18 itens do cardápio, horários e todos os textos em PT e EN.
   Cada texto é um par [português, inglês].
   ========================================================= */
(function (raiz) {
  'use strict';

  var CATEGORIAS = [
    { id: 'c600', nome: ['Cervejas de 600 ml', '600 ml bottles'] },
    { id: 'long', nome: ['Long necks', 'Long necks'] },
    { id: 'chope', nome: ['Chope', 'Draft beer'] },
    { id: 'petisco', nome: ['Petiscos', 'Bar snacks'] },
    { id: 'dose', nome: ['Doses', 'Shots'] },
    { id: 'sem', nome: ['Sem álcool', 'Alcohol free'] }
  ];

  var ETIQUETAS = {
    gelada: ['Bem gelada', 'Ice cold'],
    dacasa: ['Rótulo da casa', 'House label'],
    clara: ['Clara', 'Light'],
    escura: ['Escura', 'Dark'],
    lupulada: ['Lupulada', 'Hoppy'],
    maltada: ['Maltada', 'Malty'],
    refrescante: ['Refrescante', 'Refreshing'],
    divisao: ['Pra dividir', 'To share'],
    cozinha: ['Sai da cozinha', 'From the kitchen'],
    crocante: ['Crocante', 'Crunchy'],
    apimentado: ['Apimentado', 'A bit spicy'],
    forte: ['Forte', 'Strong'],
    docinha: ['Adocicada', 'Sweetish'],
    semalcool: ['Sem álcool', 'Alcohol free']
  };

  /* Preços em centavos. Rótulos inventados — nenhuma marca real. */
  var ITENS = [
    /* ---- Cervejas de 600 ml ---- */
    {
      id: 'risco-claro', cat: 'c600', arte: 'g600-clara', preco: 1900,
      nome: ['Risco Claro 600 ml', 'Risco Claro 600 ml'],
      desc: ['O rótulo da casa: pilsen leve, amarga no fim e com colarinho que insiste.', 'Our house label: a light pilsner, bitter at the end, with a head that refuses to die.'],
      tags: ['dacasa', 'clara', 'gelada']
    },
    {
      id: 'pedra-solo', cat: 'c600', arte: 'g600-malte', preco: 2400,
      nome: ['Pedra Solo Malte 600 ml', 'Pedra Solo Malte 600 ml'],
      desc: ['Escura de verdade: pão tostado, caramelo e um fundo de café.', 'Properly dark: toasted bread, caramel and a coffee finish.'],
      tags: ['escura', 'maltada']
    },
    {
      id: 'beira-calcada', cat: 'c600', arte: 'g600-esquina', preco: 1700,
      nome: ['Beira-Calçada Pilsen 600 ml', 'Beira-Calçada Pilsen 600 ml'],
      desc: ['A mais em conta da lousa. Clara, seca e feita para mesa cheia.', 'The cheapest one on the board. Light, dry and made for a full table.'],
      tags: ['clara', 'divisao', 'gelada']
    },

    /* ---- Long necks ---- */
    {
      id: 'lagoa-touriga', cat: 'long', arte: 'long-ipa', preco: 1600,
      nome: ['Lagoa Touriga IPA', 'Lagoa Touriga IPA'],
      desc: ['355 ml de lúpulo cítrico e amargor comprido. Vem com copo.', '355 ml of citrus hops and a long bitter finish. Served with a glass.'],
      tags: ['lupulada', 'gelada']
    },
    {
      id: 'poco-escuro', cat: 'long', arte: 'long-stout', preco: 1800,
      nome: ['Poço Escuro Stout', 'Poço Escuro Stout'],
      desc: ['Stout de cacau e café, corpo aveludado, final seco.', 'Cocoa and coffee stout, velvety body, dry finish.'],
      tags: ['escura', 'maltada']
    },
    {
      id: 'vira-lata', cat: 'long', arte: 'long-lager', preco: 1300,
      nome: ['Vira-Lata Lager', 'Vira-Lata Lager'],
      desc: ['Lager honesta, sem mistério nenhum. É a que sai mais rápido.', 'An honest lager, no mysteries. The first one to run out.'],
      tags: ['clara', 'refrescante']
    },
    {
      id: 'tres-pedras', cat: 'long', arte: 'long-weiss', preco: 1700,
      nome: ['Três Pedras Weiss', 'Três Pedras Weiss'],
      desc: ['Trigo com banana e cravo, turva de propósito.', 'Wheat with banana and clove, cloudy on purpose.'],
      tags: ['docinha', 'refrescante']
    },

    /* ---- Chope ---- */
    {
      id: 'chope-claro', cat: 'chope', arte: 'chope-pilsen', preco: 900,
      nome: ['Chope claro 300 ml', 'Pale draft 300 ml'],
      desc: ['Pilsen tirado na hora, com dois dedos de colarinho.', 'Pilsner poured to order, with two fingers of foam.'],
      tags: ['dacasa', 'gelada']
    },
    {
      id: 'chope-ipa', cat: 'chope', arte: 'chope-ipa', preco: 1400,
      nome: ['Chope IPA 300 ml', 'IPA draft 300 ml'],
      desc: ['Amarelo-âmbar, lupulado e seco. Enche a tulipa devagar.', 'Amber gold, hoppy and dry. Fills the tulip glass slowly.'],
      tags: ['lupulada', 'dacasa']
    },
    {
      id: 'chope-escuro', cat: 'chope', arte: 'chope-escuro', preco: 1300,
      nome: ['Chope escuro 300 ml', 'Dark draft 300 ml'],
      desc: ['Torrado, cremoso, com espuma cor de creme.', 'Roasted, creamy, with a cream-coloured head.'],
      tags: ['escura', 'maltada']
    },

    /* ---- Petiscos ---- */
    {
      id: 'bolinho-mandioca', cat: 'petisco', arte: 'prato-bolinho', preco: 3200,
      nome: ['Bolinho de mandioca com carne seca', 'Cassava and dried-beef fritters'],
      desc: ['Seis unidades, casquinha fina, recheio de carne seca desfiada.', 'Six pieces, thin crust, shredded dried-beef filling.'],
      tags: ['cozinha', 'divisao', 'crocante']
    },
    {
      id: 'torresmo', cat: 'petisco', arte: 'prato-torresmo', preco: 2800,
      nome: ['Torresmo de barriga', 'Pork belly crackling'],
      desc: ['Barriga em cubos, frita duas vezes, com limão à parte.', 'Cubed belly, fried twice, with lime on the side.'],
      tags: ['cozinha', 'crocante', 'divisao']
    },
    {
      id: 'amendoim', cat: 'petisco', arte: 'prato-amendoim', preco: 900,
      nome: ['Amendoim torrado com alho', 'Garlic-roasted peanuts'],
      desc: ['Tigela pequena, sal grosso e alho frito. Some antes da segunda rodada.', 'A small bowl, coarse salt and fried garlic. Gone before the second round.'],
      tags: ['divisao', 'crocante']
    },
    {
      id: 'linguica', cat: 'petisco', arte: 'prato-linguica', preco: 3400,
      nome: ['Linguiça na chapa com pão de alho', 'Griddled sausage with garlic bread'],
      desc: ['Linguiça de porco aberta na chapa, cebola e duas fatias de pão de alho.', 'Pork sausage split on the griddle, onion and two slices of garlic bread.'],
      tags: ['cozinha', 'apimentado', 'divisao']
    },

    /* ---- Doses ---- */
    {
      id: 'dose-cachaca', cat: 'dose', arte: 'dose-cachaca', preco: 1000,
      nome: ['Dose de cachaça Serra Velha', 'Serra Velha cachaça shot'],
      desc: ['De alambique, descansada em bálsamo. Doce e ardida na medida.', 'Pot-still cachaça, rested in balsam wood. Sweet and sharp in equal parts.'],
      tags: ['forte']
    },
    {
      id: 'dose-whisky', cat: 'dose', arte: 'dose-whisky', preco: 2200,
      nome: ['Dose de uísque Barril do Porto', 'Barril do Porto whisky shot'],
      desc: ['Oito anos em carvalho, servida com pedra grande de gelo.', 'Eight years in oak, served with a large ice cube.'],
      tags: ['forte']
    },

    /* ---- Sem álcool ---- */
    {
      id: 'guarana', cat: 'sem', arte: 'lata-guarana', preco: 800,
      nome: ['Guaraná Piracema lata 350 ml', 'Guaraná Piracema can 350 ml'],
      desc: ['O de sempre, bem gelado, com canudo de papel.', 'The usual one, ice cold, with a paper straw.'],
      tags: ['semalcool', 'gelada']
    },
    {
      id: 'limonada', cat: 'sem', arte: 'copo-limonada', preco: 1000,
      nome: ['Limonada de balcão 400 ml', 'Counter lemonade 400 ml'],
      desc: ['Limão espremido na hora, açúcar à parte, no copo americano.', 'Lemon squeezed to order, sugar on the side, in a US-style tumbler.'],
      tags: ['semalcool', 'refrescante']
    }
  ];

  /* 0 = domingo. fecha pode passar da meia-noite. */
  var HORARIOS = [
    { dia: 1, abre: null, fecha: null },
    { dia: 2, abre: '17:00', fecha: '00:00' },
    { dia: 3, abre: '17:00', fecha: '00:00' },
    { dia: 4, abre: '17:00', fecha: '00:00' },
    { dia: 5, abre: '17:00', fecha: '02:00' },
    { dia: 6, abre: '12:00', fecha: '02:00' },
    { dia: 0, abre: '12:00', fecha: '20:00' }
  ];

  var TEXTOS = {
    /* ---------- comum ---------- */
    'a11y.pular': ['Pular para o conteúdo', 'Skip to content'],
    'a11y.nav': ['Seções do site', 'Site sections'],
    'marca.lema': ['boteco de esquina', 'corner bar'],
    'lang.rotulo': ['Mudar para inglês', 'Switch to Portuguese'],
    'lang.sigla': ['EN', 'PT'],
    'meta.index': ['Bar Quinto Risco — boteco de esquina', 'Bar Quinto Risco — corner bar'],
    'meta.cardapio': ['Cardápio — Bar Quinto Risco', 'Menu — Bar Quinto Risco'],
    'meta.app': ['Comanda de mesa — Bar Quinto Risco', 'Table tab — Bar Quinto Risco'],
    'meta.desc.index': ['Bar Quinto Risco: boteco de esquina em Vila do Risco. A conta marcada a lápis, um risco por cerveja, e o quinto atravessa os quatro.', 'Bar Quinto Risco: corner bar in Vila do Risco. The tab kept in pencil: one mark per beer, and the fifth strikes through the four.'],
    'meta.desc.cardapio': ['Cardápio do Bar Quinto Risco: cervejas de 600 ml, long necks, chope, petiscos, doses e sem álcool. Dezoito itens, cada um com o seu desenho.', 'Bar Quinto Risco menu: 600 ml bottles, long necks, draft beer, snacks, shots and alcohol-free drinks. Eighteen items, each with its own drawing.'],
    'meta.desc.app': ['A comanda do Bar Quinto Risco: entre pelo número da mesa, peça em dois toques e feche a conta do jeito que a mesa quiser.', 'Bar Quinto Risco tab: join by table number, order in two taps and close the bill however your table prefers.'],
    'app.fechar.rodapeLegal': ['Beba com moderação. Proibido para menores de 18 anos.', 'Drink responsibly. Strictly for people aged 18 and over.'],
    'app.fechar.rodapeDemo': ['Demonstração: nada é enviado ao bar. Você paga no balcão.', 'Demo: nothing is sent to the bar. You pay at the counter.'],

    /* ---------- navegação ---------- */
    'nav.quem': ['Quem somos', 'Who we are'],
    'nav.onde': ['Onde', 'Where'],
    'nav.horarios': ['Horários', 'Hours'],
    'nav.comopedir': ['Como pedir', 'How to order'],
    'nav.cardapio': ['Cardápio', 'Menu'],
    'nav.comanda': ['Comanda', 'Tab'],

    /* ---------- capa ---------- */
    'hero.kicker': ['Boteco de esquina · Vila do Risco', 'Corner bar · Vila do Risco'],
    'hero.titulo': ['A conta aqui sempre foi <em>marcada a lápis</em>.', 'The tab here was always <em>kept in pencil</em>.'],
    'hero.sub': ['Um risco por cerveja, e o quinto atravessa os quatro. É assim que a comanda do Quinto Risco funciona desde 1987: papel pardo, lápis de carpinteiro e nenhuma dúvida sobre quem bebeu o quê.', 'One mark per beer, and the fifth strikes through the four. That is how the Quinto Risco tab has worked since 1987: brown paper, a carpenter\'s pencil and no argument about who drank what.'],
    'hero.cta.comanda': ['Abrir a comanda da mesa', 'Open the table tab'],
    'hero.cta.cardapio': ['Ver o cardápio', 'See the menu'],
    'hero.lousa.rotulo': ['Lousa a giz com 23 riscos em grupos de cinco e uma mesa de lata amarela com garrafa de cerveja e copo americano em cima', 'Chalk drawing of 23 marks in groups of five and a yellow tin table with a beer bottle and tumbler on top'],
    'hero.lousa.legenda': ['Vinte e três riscos a giz e a mesa da esquina: lata amarela, garrafa âmbar e copo americano com colarinho.', 'Twenty-three chalk marks and the corner table: yellow tin, amber bottle and a foamy American glass.'],

    /* ---------- quem somos ---------- */
    'quem.etiqueta': ['Quem somos', 'Who we are'],
    'quem.titulo': ['Mesa de lata amarela, conta de lápis.', 'A yellow tin table and a tab in pencil.'],
    'quem.p1': ['O Quinto Risco abriu em 1987 numa esquina da Vila do Risco, com quatro mesas de lata amarela na calçada e um balcão de fórmica que já viu de tudo. Quem senta é recebido pelo barulho da torneira do chope e pelo cheiro de torresmo saindo da cozinha.', 'Quinto Risco opened in 1987 on a corner in Vila do Risco, with four yellow tin tables on the pavement and a formica counter that has seen everything. Sit down and you are greeted by the sound of the draft tap and the smell of pork crackling from the kitchen.'],
    'quem.p2': ['A conta sempre foi marcada a lápis no papel pardo. Dava certo, era rápido e ninguém discutia: um risco por cerveja, e o quinto atravessa os quatro. Quase quarenta anos depois o lápis virou celular — mas o risco continua sendo o mesmo.', 'The tab was always kept in pencil on brown paper. It worked, it was quick and nobody argued: one mark per beer, and the fifth strikes through the four. Almost forty years later the pencil became a phone — but the mark is still the same.'],
    'quem.p3': ['Aqui não tem música alta nem letreiro piscando. Tem chope tirado na hora, petisco quente, mesa na calçada e a mesma turma de terça a domingo.', 'No loud music, no flashing signs. There is draft beer poured to order, hot snacks, tables on the pavement and the same crowd from Tuesday to Sunday.'],
    'quem.regras.titulo': ['As regras da casa', 'House rules'],
    'quem.regra1': ['Um risco por cerveja, e o quinto atravessa os quatro. O que não é cerveja também conta um risco.', 'One mark per beer, and the fifth strikes through the four. Anything that is not beer counts one mark too.'],
    'quem.regra2': ['Cada pessoa tem a sua coluna de riscos. Petisco é pra dividir, menos o bolinho de mandioca.', 'Everyone gets their own column of marks. Snacks are for sharing — except the cassava fritters.'],
    'quem.regra3': ['Chope só sai na tulipa. Quem pede em caneca ouve do garçom que a máquina está lavando.', 'Draft only leaves the tap in a tulip glass. Ask for a mug and the waiter will tell you the machine is being cleaned.'],
    'quem.regra4': ['Fechou a conta, agradeceu ao garçom e liberou a mesa. A casa abre de terça a domingo.', 'Close the tab, thank your waiter, free the table. We are open Tuesday to Sunday.'],

    /* ---------- onde ---------- */
    'onde.etiqueta': ['Onde', 'Where'],
    'onde.titulo': ['Na esquina da Vila do Risco.', 'On the corner in Vila do Risco.'],
    'onde.endereco': ['esquina com a Rua da Ladeira', 'corner of Rua da Ladeira'],
    'onde.bairro': ['Vila do Risco, São Paulo', 'Vila do Risco, São Paulo'],
    'onde.como': ['De ônibus, desça no ponto da Ladeira e ande uma quadra. De metrô, pegue a saída que dá para a praça: de lá são oito minutos a pé.', 'By bus, get off at the Ladeira stop and walk one block. By underground, take the exit towards the square: eight minutes on foot from there.'],
    'onde.dica': ['Não temos estacionamento. Deixe o carro na esquina de cima e venha a pé: a calçada é nossa até a do vizinho.', 'We have no car park. Leave the car a block up and walk: the pavement is ours up to the neighbour\'s.'],
    'onde.mapa.rotulo': ['Mapa desenhado a giz: a Rua do Risco cruza a Rua da Ladeira e o bar fica na esquina de baixo.', 'Map drawn in chalk: Rua do Risco crosses Rua da Ladeira and the bar sits on the lower corner.'],

    /* ---------- horários ---------- */
    'horarios.etiqueta': ['Horários', 'Opening hours'],
    'horarios.titulo': ['De terça a domingo.', 'Tuesday to Sunday.'],
    'horarios.dia.1': ['Segunda', 'Monday'],
    'horarios.dia.2': ['Terça', 'Tuesday'],
    'horarios.dia.3': ['Quarta', 'Wednesday'],
    'horarios.dia.4': ['Quinta', 'Thursday'],
    'horarios.dia.5': ['Sexta', 'Friday'],
    'horarios.dia.6': ['Sábado', 'Saturday'],
    'horarios.dia.0': ['Domingo', 'Sunday'],
    'horarios.fechado': ['Fechado', 'Closed'],
    'horarios.hoje': ['hoje', 'today'],
    'horarios.abertoAgora': ['Aberto agora', 'Open now'],
    'horarios.fechadoAgora': ['Fechado agora', 'Closed now'],
    'horarios.fechaAs': ['fecha às {hora}', 'closes at {hora}'],
    'horarios.abreHoje': ['abre hoje às {hora}', 'opens today at {hora}'],
    'horarios.abreAmanha': ['abre amanhã às {hora}', 'opens tomorrow at {hora}'],
    'horarios.abreDia': ['abre {dia} às {hora}', 'opens {dia} at {hora}'],
    'horarios.nota': ['Última rodada meia hora antes de fechar. A cozinha fecha uma hora antes.', 'Last round half an hour before closing. The kitchen closes an hour earlier.'],

    /* ---------- como pedir ---------- */
    'como.etiqueta': ['Como pedir da mesa', 'How to order from your table'],
    'como.titulo': ['Dois toques, um risco, nenhuma dúvida.', 'Two taps, one mark, no arguments.'],
    'como.sub': ['Cada mesa tem um QR no verso do suporte. Não precisa instalar nada: a comanda abre no navegador e continua funcionando sem internet.', 'Every table has a QR code on the back of the stand. Nothing to install: the tab opens in your browser and keeps working offline.'],
    'como.p1.t': ['Entre pela mesa', 'Come in through the table'],
    'como.p1.x': ['Aponte a câmera para o QR da mesa, ou digite o número dela. Diga seu nome e adicione quem está sentado com você.', 'Point your camera at the QR code on the table, or type the table number. Say your name and add whoever is sitting with you.'],
    'como.p2.t': ['Peça em dois toques', 'Order in two taps'],
    'como.p2.x': ['Um toque no item, outro em Adicionar. Se a mesa é sua e de mais gente, dá para escolher de quem é o risco antes de confirmar.', 'One tap on the item, another on Add. If you are sharing the table, pick whose mark it is before confirming.'],
    'como.p3.t': ['Mais uma', 'One more'],
    'como.p3.x': ['O botão amarelo repete a última rodada exatamente como ela foi: mesmo item, mesma quantidade, mesma pessoa. Cada repetição vira um risco novo.', 'The yellow button repeats the last round exactly as it was: same item, same quantity, same person. Every repeat becomes a new mark.'],
    'como.p4.t': ['Na hora de fechar', 'When it is time to close'],
    'como.p4.x': ['Escolha entre cada um paga o seu e dividir igual. Os 10% do garçom são opcionais e só entram na conta se você marcar. A comanda mostra o valor de cada pessoa antes de confirmar.', 'Choose between everyone pays their own and split evenly. The 10% tip is optional and only goes on the bill if you tick it. The tab shows each person\'s amount before you confirm.'],
    'como.cta': ['Abrir a comanda', 'Open the tab'],
    'como.nota': ['A comanda fica guardada neste celular. Nada é enviado ao bar — isto é uma demonstração.', 'The tab stays on this phone. Nothing is sent to the bar — this is a demo.'],

    /* ---------- rodapé ---------- */
    'rodape.demo': ['Demonstração. O Bar Quinto Risco é um boteco fictício: nada do que você pede chega ao bar, a nenhum garçom ou a qualquer sistema.', 'Demo. Bar Quinto Risco is a fictional corner bar: nothing you order reaches the bar, a waiter or any system.'],
    'rodape.moderacao': ['Beba com moderação.', 'Drink responsibly.'],
    'rodape.idade': ['Proibido para menores de 18 anos.', 'Strictly for people aged 18 and over.'],
    'rodape.credito': ['Site e comanda feitos em HTML, CSS e JavaScript puros. Funcionam sem internet.', 'Site and tab built with plain HTML, CSS and JavaScript. They work offline.'],

    /* ---------- cardápio ---------- */
    'cardapio.kicker': ['A lousa da casa', 'The house board'],
    'cardapio.titulo': ['Cardápio', 'Menu'],
    'cardapio.lead': ['Dezoito itens, preços em reais.', 'Eighteen items, prices in reais.'],
    'cardapio.sub': ['Do chope de 300 ml à dose de alambique. Busque pelo nome, filtre por tipo e etiqueta. Cada item tem o seu desenho, porque aqui não entra foto.', 'From the 300 ml draft to the pot-still shot. Search by name, filter by type and tag. Every item has its own drawing, because no photos allowed here.'],
    'cardapio.busca.rotulo': ['Buscar no cardápio', 'Search the menu'],
    'cardapio.busca.dica': ['Buscar por nome, sabor ou etiqueta', 'Search by name, flavour or tag'],
    'cardapio.busca.limpar': ['Limpar a busca', 'Clear the search'],
    'cardapio.filtro.cat': ['Filtrar por tipo', 'Filter by type'],
    'cardapio.filtro.tag': ['Filtrar por etiqueta', 'Filter by tag'],
    'cardapio.filtro.tudo': ['Tudo', 'Everything'],
    'cardapio.contagem': ['{n} itens', '{n} items'],
    'cardapio.contagem.um': ['1 item', '1 item'],
    'cardapio.vazio.q': ['Nada com “{q}”.', 'Nothing for “{q}”.'],
    'cardapio.vazio.filtro': ['Nada com essa combinação de filtros.', 'Nothing matches that combination of filters.'],
    'cardapio.vazio.texto': ['Tente uma palavra mais curta, o nome do rótulo ou menos filtros. A lousa inteira tem 18 itens.', 'Try a shorter word, a label name or fewer filters. The whole board has 18 items.'],
    'cardapio.vazio.botao': ['Limpar busca e filtros', 'Clear search and filters'],
    'cardapio.cta': ['Pedir da mesa', 'Order from the table'],
    'cardapio.cta.texto': ['A comanda da mesa aceita estes mesmos 18 itens, com os riscos separados por pessoa.', 'The table tab takes these same 18 items, with marks kept per person.'],
    'cardapio.nota': ['Os 10% do garçom são opcionais e só entram na conta se você marcar na hora de fechar.', 'The 10% tip is optional and only goes on the bill if you tick it when closing.'],

    /* ---------- app: entrar ---------- */
    'app.entrar.kicker': ['Comanda de mesa', 'Table tab'],
    'app.noscript': ['A comanda precisa de JavaScript para guardar os riscos neste celular. Ative o JavaScript e recarregue a página.', 'The tab needs JavaScript to keep marks on this phone. Turn on JavaScript and reload the page.'],
    'cardapio.filtros.rotulo': ['Busca e filtros', 'Search and filters'],
    'cardapio.lousa.rotulo': ['Lousa da casa', 'House chalkboard'],
    'app.aviso.addCurto': ['+{n} para {pessoa}', '+{n} for {pessoa}'],
    'app.aviso.maisumaCurto': ['+{n} pra {pessoa}', '+{n} for {pessoa}'],
    'app.recibo.titulo': ['Recibo da mesa {mesa}', 'Receipt for table {mesa}'],
    'app.recibo.pessoa': ['{pessoa} · {riscos}', '{pessoa} · {riscos}'],
    'app.fechar.atualiza': ['O valor de cada um já está na coluna ao lado.', 'Each person\'s amount is already in the box above.'],
    'app.entrar.titulo': ['Qual é a sua mesa?', 'Which table are you at?'],
    'app.entrar.sub': ['Digite o número que está no suporte da mesa. Se você chegou pelo QR, ele já vem preenchido.', 'Type the number on the stand on your table. If you came from the QR code, it is already filled in.'],
    'app.entrar.mesa.rotulo': ['Número da mesa', 'Table number'],
    'app.entrar.mesa.dica': ['De 1 a 99, como está na placa.', 'From 1 to 99, as shown on the plaque.'],
    'app.entrar.mesa.erro': ['Digite o número da mesa: de 1 a 99.', 'Type the table number: 1 to 99.'],
    'app.entrar.nome.rotulo': ['Seu nome', 'Your name'],
    'app.entrar.nome.dica': ['É o nome que fica em cima da sua coluna de riscos.', 'This is the name above your column of marks.'],
    'app.entrar.nome.erro': ['Diga seu nome, com pelo menos 2 letras.', 'Tell us your name, at least 2 letters.'],
    'app.entrar.acompanhe.titulo': ['Quem está com você', 'Who is with you'],
    'app.entrar.acompanhe.dica': ['Opcional. Cada pessoa ganha a própria coluna de riscos.', 'Optional. Everyone gets their own column of marks.'],
    'app.entrar.add': ['Adicionar pessoa', 'Add person'],
    'app.entrar.remover': ['Tirar esta pessoa da mesa', 'Remove this person'],
    'app.entrar.abrir': ['Abrir a comanda', 'Open the tab'],
    'app.entrar.continuar': ['Continuar na mesa {mesa}', 'Continue at table {mesa}'],
    'app.entrar.conflito': ['Você já tem uma comanda aberta na mesa {mesa}.', 'You already have an open tab at table {mesa}.'],
    'app.entrar.demo': ['Demonstração: nada é enviado ao bar nem a nenhum garçom. A comanda fica guardada só neste celular.', 'Demo: nothing is sent to the bar or to any waiter. The tab lives on this phone only.'],

    /* ---------- app: mesa ---------- */
    'app.mesa.titulo': ['Mesa {mesa}', 'Table {mesa}'],
    'app.mesa.mesa07': ['Mesa 07', 'Table 07'],
    'app.mesa.aberta': ['aberta às {hora}', 'opened at {hora}'],
    'app.mesa.trocar': ['trocar de mesa', 'change table'],
    'app.aba.pedir': ['Cardápio', 'Menu'],
    'app.aba.comanda': ['Comanda', 'Tab'],
    'app.aba.fechar': ['Fechar', 'Close'],
    'app.abas.rotulo': ['Telas da comanda', 'Tab screens'],
    'app.maisuma': ['Mais uma', 'One more'],
    'app.maisuma.sub': ['Repete: {item} · {qtd}× · {pessoa}', 'Repeats: {item} · {qtd}× · {pessoa}'],
    'app.maisuma.primeira': ['Abrir o cardápio', 'Open the menu'],
    'app.maisuma.aguarde': ['Peça a primeira rodada no cardápio', 'Order the first round from the menu'],
    'app.folha.qtde': ['Quantos?', 'How many?'],
    'app.folha.quem': ['De quem é o risco?', 'Whose mark is it?'],
    'app.folha.add': ['Adicionar · {valor}', 'Add · {valor}'],
    'app.folha.fechar': ['Fechar', 'Close'],
    'app.folha.menos': ['Um a menos', 'One less'],
    'app.folha.mais': ['Um a mais', 'One more'],

    /* ---------- app: comanda ---------- */
    'app.comanda.vazia.titulo': ['Ninguém pediu nada ainda.', 'Nobody has ordered yet.'],
    'app.comanda.vazia.texto': ['Comece pelo cardápio: um toque no item, outro em Adicionar. Depois o botão Mais uma repete a rodada inteira.', 'Start with the menu: one tap on the item, another on Add. After that the One more button repeats the whole round.'],
    'app.comanda.vazia.cta': ['Abrir o cardápio', 'Open the menu'],
    'app.comanda.total': ['Total da mesa', 'Table total'],
    'app.comanda.riscos': ['{n} riscos', '{n} marks'],
    'app.comanda.risco.um': ['1 risco', '1 mark'],
    'app.comanda.riscos.zero': ['nenhum risco', 'no marks'],
    'app.comanda.carimbo': ['Comanda', 'Tab'],
    'app.comanda.arraste': ['Deslize para ver todas as colunas →', 'Slide to see all columns →'],
    'app.comanda.voce': ['você', 'you'],
    'app.comanda.tirar': ['Tirar um risco de {item}', 'Remove one {item}'],
    'app.comanda.fechar': ['Fechar a conta', 'Close the tab'],
    'app.comanda.pessoas.titulo': ['Quem está na mesa', 'At the table'],
    'app.comanda.pessoas.add': ['Adicionar', 'Add'],
    'app.comanda.pessoas.dica': ['Nome de quem chegou agora', 'Name of whoever just arrived'],
    'app.comanda.pessoas.remover': ['Tirar {nome} da mesa', 'Remove {nome} from the table'],
    'app.comanda.pessoas.bloqueio': ['{nome} ainda tem {n} riscos. Tire esses itens antes de remover a pessoa.', '{nome} still has {n} marks. Remove those items before taking the person off the tab.'],
    'app.comanda.pessoas.ultima': ['Precisa ficar pelo menos uma pessoa na comanda.', 'At least one person has to stay on the tab.'],
    'app.comanda.pessoas.limite': ['A comanda já lista 8 pessoas.', 'The tab already lists 8 people.'],
    'app.comanda.pessoas.sem.nome': ['Digite um nome para adicionar.', 'Type a name to add.'],

    /* ---------- app: fechar ---------- */
    'app.fechar.titulo': ['Fechar a conta', 'Close the tab'],
    'app.fechar.sub': ['Escolha como dividir. Nada é enviado ao bar: o pagamento acontece no balcão.', 'Choose how to split. Nothing is sent to the bar: you pay at the counter.'],
    'app.fechar.modo': ['Como dividir', 'How to split'],
    'app.fechar.cada': ['Cada um paga o seu', 'Everyone pays their own'],
    'app.fechar.cada.sub': ['Sai por pessoa, risco por risco.', 'Each person pays for their own marks.'],
    'app.fechar.igual': ['Dividir igual', 'Split evenly'],
    'app.fechar.igual.sub': ['O total dividido entre {n} pessoas.', 'The total split between {n} people.'],
    'app.fechar.gorjeta': ['10% para o garçom (opcional)', '10% tip for the waiter (optional)'],
    'app.fechar.gorjeta.sub': ['Só entra se você marcar. O valor é rateado junto.', 'Only added if you tick it. It is shared in the split.'],
    'app.fechar.resumo': ['Quanto fica para cada um', 'What each person pays'],
    'app.fechar.subtotal': ['Subtotal', 'Subtotal'],
    'app.fechar.gorjeta.valor': ['10% opcional', 'Optional 10%'],
    'app.fechar.total': ['Total a pagar', 'Total to pay'],
    'app.fechar.confirmar': ['Confirmar fechamento', 'Confirm and close'],
    'app.fechar.voltar': ['Voltar para a comanda', 'Back to the tab'],
    'app.fechado.titulo': ['Conta fechada.', 'Tab closed.'],
    'app.fechado.sub': ['Mesa {mesa} · {riscos} · {total}', 'Table {mesa} · {riscos} · {total}'],
    'app.fechado.demo': ['Demonstração: nada foi enviado ao bar e nenhum pagamento foi feito. Pague no balcão, como manda o figurino.', 'Demo: nothing was sent to the bar and no payment was taken. Pay at the counter, as tradition demands.'],
    'app.fechado.aviso': ['Beba com moderação. Proibido para menores de 18 anos.', 'Drink responsibly. Strictly for people aged 18 and over.'],
    'app.fechado.nova': ['Abrir outra comanda', 'Open another tab'],
    'app.recibo.pagar': ['A pagar', 'To pay'],

    /* ---------- app: avisos ---------- */
    'app.aviso.salvar': ['Não consegui salvar neste navegador. A comanda vale só até você fechar a aba.', 'Could not save in this browser. The tab lasts only until you close this window.'],
    'app.aviso.add': ['{item} anotado pra {pessoa}.', '{item} added for {pessoa}.'],
    'app.aviso.maisuma': ['Mais uma rodada de {item} pra {pessoa}.', 'One more round of {item} for {pessoa}.'],
    'app.aviso.tirou': ['Um risco de {item} saiu da comanda.', 'One mark of {item} was taken off the tab.'],
    'app.aviso.entrou': ['{nome} entrou na mesa.', '{nome} joined the table.'],
    'app.aviso.saiu': ['{nome} saiu da mesa.', '{nome} left the table.'],
    'app.confirmar.titulo': ['Apagar a comanda da mesa {mesa}?', 'Delete the tab at table {mesa}?'],
    'app.confirmar.texto': ['Ela está aberta e tem {n} riscos. Abrir a mesa {nova} apaga tudo o que está anotado.', 'It is open and has {n} marks. Opening table {nova} deletes everything on it.'],
    'app.confirmar.sim': ['Apagar e abrir a mesa {nova}', 'Delete it and open table {nova}'],
    'app.confirmar.nao': ['Ficar na mesa {mesa}', 'Stay at table {mesa}']
  };

  var porId = {};
  ITENS.forEach(function (it) { porId[it.id] = it; });

  raiz.QR_DADOS = {
    CATEGORIAS: CATEGORIAS,
    ETIQUETAS: ETIQUETAS,
    ITENS: ITENS,
    HORARIOS: HORARIOS,
    TEXTOS: TEXTOS,
    item: function (id) { return porId[id] || null; },
    categoria: function (id) {
      for (var i = 0; i < CATEGORIAS.length; i++) if (CATEGORIAS[i].id === id) return CATEGORIAS[i];
      return null;
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
