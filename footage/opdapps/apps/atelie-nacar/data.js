/* Ateliê Nácar — all content for the website and the booking app.
   Both languages live here; every string on both screens comes from this file.
   The studio is in São Paulo (fictional): prices in reais, warm Brazilian Portuguese
   and English side by side. */
window.NACAR = {

  brand: {
    name: 'Ateliê Nácar',
    address: 'Alameda das Nácares, 0 — Lote 0, Vila Imaginária, São Paulo – SP, CEP 00000-000',
    email: 'contato@atelienacar.invalid'
  },

  /* ---------- people: each shown through what they do, in a close crop of a photo ---------- */
  team: [
    {
      id: 'ines', name: 'Inês Mourão',
      role: { en: 'Hair director', pt: 'Diretora de cabelo' },
      line: { en: 'Curls, bobs and the blunt line.', pt: 'Cachos, bobs e corte reto na linha.' },
      note: {
        en: 'Cuts dry, standing up, with the pattern the hair already has. Inês will not cut wet what she can read dry.',
        pt: 'Corta o cabelo em seco, em pé, respeitando o desenho que ele já tem. Não corta molhado o que consegue ler melhor em seco.'
      },
      photo: {
        src: 'hair-bob.jpg', zoom: 195, position: '47% 27%',
        alt: { en: 'Close crop of a dark blunt bob line.', pt: 'Detalhe da linha reta de um bob escuro.' }
      },
      days: [2, 3, 4, 5, 6], hours: { start: '10:00', end: '19:00' }, break: { start: '13:00', end: '14:00' }
    },
    {
      id: 'teo', name: 'Téo Vaz',
      role: { en: 'Colourist', pt: 'Colorista' },
      line: { en: 'Copper, glosses and corrections.', pt: 'Cobre, matizações e correção de cor.' },
      note: {
        en: 'Keeps copper honest with glazes mixed warm on purpose, so it stays copper by the third week instead of turning red.',
        pt: 'Mantém o cobre bonito com matizações mornas misturadas na hora, para a cor continuar cobre na terceira semana, sem puxar para o vermelho.'
      },
      photo: {
        src: 'hair-copper-crop.jpg', zoom: 185, position: '78% 44%',
        alt: { en: 'Close crop of warm copper lengths after a glaze.', pt: 'Detalhe do cabelo cobre depois do banho de cor.' }
      },
      days: [3, 4, 5, 6], hours: { start: '11:00', end: '20:00' }, break: { start: '13:00', end: '14:00' }
    },
    {
      id: 'silvia', name: 'Sílvia Rocha',
      role: { en: 'Manicurist, keeper of the Lacquer Bar', pt: 'Manicure, guardiã do Bar de Esmaltes' },
      line: { en: 'Twelve lacquers, chrome and repairs.', pt: 'Doze cores de esmalte, cromado e reparos.' },
      note: {
        en: 'Paints the bar’s twelve and keeps three chrome bottles cold, because chrome settles better when it goes on chilled.',
        pt: 'Cuida das doze cores do bar e guarda os três cromados na geladeira, porque o esmalte cromado assenta melhor quando passa geladinho.'
      },
      photo: {
        src: 'nails-coral.jpg', zoom: 250, position: '46% 66%',
        alt: { en: 'Close crop of coral lacquer on the nails.', pt: 'Detalhe do esmalte coral nas unhas.' }
      },
      days: [2, 3, 4, 5, 6], hours: { start: '10:00', end: '18:00' }, break: { start: '13:00', end: '14:00' }
    },
    {
      id: 'bruna', name: 'Bruna Avelar',
      role: { en: 'Nail technician', pt: 'Técnica de unhas' },
      line: { en: 'Gel, pearl finishes, hands.', pt: 'Gel, acabamento perolado, cuidado com as mãos.' },
      note: {
        en: 'Builds gel in thin layers and works the cuticle with warm oil, never with dry nippers.',
        pt: 'Faz o alongamento em gel em camadas bem fininhas e cuida da cutícula com óleo morno, nunca com alicate seco.'
      },
      photo: {
        src: 'nails-pearl.jpg', zoom: 200, position: '43% 44%',
        alt: { en: 'Close crop of pearl-finished nails catching the light.', pt: 'Detalhe das unhas peroladas pegando a luz.' }
      },
      days: [2, 3, 4, 5], hours: { start: '12:00', end: '20:00' }, break: { start: '16:00', end: '16:30' }
    }
  ],

  /* ---------- services (prices in reais, BRL) ---------- */
  services: [
    {
      id: 'cut-finish', cat: 'hair', people: ['ines'], minutes: 60, price: 240,
      name: { en: 'Cut & Finish', pt: 'Corte & Acabamento' },
      blurb: {
        en: 'Cut dry to the shape of your head, washed, then finished by hand.',
        pt: 'Corte em seco feito para o formato da sua cabeça, com lavagem e acabamento feito à mão.'
      }
    },
    {
      id: 'curl-couture', cat: 'hair', people: ['ines'], minutes: 90, price: 360,
      name: { en: 'Curl Couture', pt: 'Cachos de Autor' },
      blurb: {
        en: 'Curl by curl, dry, for a shape that holds without a chart.',
        pt: 'Corte cachinho por cachinho, em seco, para um caimento que se sustenta sozinho.'
      }
    },
    {
      id: 'copper-glaze', cat: 'hair', people: ['teo'], minutes: 120, price: 540,
      name: { en: 'Copper Glaze', pt: 'Banho de Cobre' },
      blurb: {
        en: 'Copper built in layers over your own base, so the shine comes from the hair and not from the tube.',
        pt: 'Camadas de cobre sobre a sua cor natural, para o brilho vir do fio e não só do tubo de tinta.'
      }
    },
    {
      id: 'colour-correction', cat: 'hair', people: ['teo'], minutes: 150, price: 780,
      name: { en: 'Colour Correction', pt: 'Correção de Cor' },
      blurb: {
        en: 'When the last colour went wrong. Two sittings, sometimes three, and we take the time it takes.',
        pt: 'Para quando a última cor não saiu como você queria. Combinamos duas ou três sessões e cuidamos no seu tempo, sem pressa.'
      }
    },
    {
      id: 'pearl-gloss', cat: 'hair', people: ['ines'], minutes: 45, price: 170,
      name: { en: 'Pearl Gloss', pt: 'Brilho Pérola' },
      blurb: {
        en: 'A clear gloss to close the cuticle. Hair then holds light the way nacre does.',
        pt: 'Um banho de brilho transparente que fecha a cutícula. O cabelo reflete a luz como madrepérola.'
      }
    },
    {
      id: 'lacquer-bar', cat: 'nails', people: ['silvia', 'bruna'], minutes: 45, price: 120, signature: true,
      name: { en: 'Lacquer Bar', pt: 'Bar de Esmaltes' },
      blurb: {
        en: 'Five nails, one base, twelve lacquers. You choose them at the bar and we paint them in front of you.',
        pt: 'Cinco unhas, uma base, doze cores de esmalte. Você escolhe na bancada e a gente pinta com você vendo.'
      }
    },
    {
      id: 'pearl-gel', cat: 'nails', people: ['bruna'], minutes: 75, price: 210,
      name: { en: 'Pearl Gel Manicure', pt: 'Manicure em Gel Pérola' },
      blurb: {
        en: 'Shaped and built in gel, then sealed with an opalescent finish that moves as you turn your hand.',
        pt: 'Unhas modeladas e seladas em gel com um brilho perolado que muda de cor quando você move a mão.'
      }
    },
    {
      id: 'chrome-set', cat: 'nails', people: ['silvia'], minutes: 90, price: 250,
      name: { en: 'Chrome Set', pt: 'Unhas Cromadas' },
      blurb: {
        en: 'A mirror finish, one nail at a time, buffed flat and sealed for three weeks.',
        pt: 'Efeito espelho feito unha por unha, polido e selado para durar três semanas inteiras.'
      }
    },
    {
      id: 'nail-repair', cat: 'nails', people: ['silvia', 'bruna'], minutes: 30, price: 90,
      name: { en: 'Nail Repair', pt: 'Reparo de Unha' },
      blurb: {
        en: 'One split or lifted nail, rebuilt and blended until you cannot find the join.',
        pt: 'Aquela unha que lascou ou quebrou, reconstruída com delicadeza até a emenda sumir.'
      }
    },
    {
      id: 'hand-ritual', cat: 'nails', people: ['bruna'], minutes: 40, price: 160,
      name: { en: 'Hand Ritual', pt: 'Ritual das Mãos' },
      blurb: {
        en: 'Warm soak, cuticle work, and one layer of lacquer in the colour you pick at the bar.',
        pt: 'Banho morno, cuidado com a cutícula e uma camada de esmalte na cor que você escolher na bancada.'
      }
    }
  ],

  /* ---------- the twelve lacquers ---------- */
  finishes: [
    {
      id: 'cream', label: { en: 'Cream', pt: 'Cremoso' },
      note: { en: 'Glossy. One clean shine, no shift.', pt: 'Brilhante e liso, cor pura sem reflexo duplo.' }
    },
    {
      id: 'pearl', label: { en: 'Pearl', pt: 'Perolado' },
      note: { en: 'Shifts colour with the light you stand in.', pt: 'Muda de tom conforme a luz que bate na unha.' }
    },
    {
      id: 'chrome', label: { en: 'Chrome', pt: 'Cromado' },
      note: { en: 'Mirrors the room back at you.', pt: 'Espelha a sala como um espelho de verdade.' }
    }
  ],

  lacquers: [
    { id: 'coral', finish: 'cream', color: '#D9533B', name: { en: 'Coral Lacquer', pt: 'Coral da Casa' } },
    { id: 'abalone', finish: 'cream', color: '#16382E', name: { en: 'Abalone Ink', pt: 'Verde Abalone' } },
    { id: 'port', finish: 'cream', color: '#6B1F2B', name: { en: 'Port Wine', pt: 'Vinho Tinto' } },
    { id: 'midnight', finish: 'cream', color: '#121C2C', name: { en: 'Midnight', pt: 'Azul Meia-Noite' } },

    { id: 'nacre', finish: 'pearl', ramp: ['#EFD9D2', '#B8DEDB', '#D8B9D4', '#C9D6EE'], name: { en: 'Nacre', pt: 'Nácar' } },
    { id: 'lagoon', finish: 'pearl', ramp: ['#A9DCD6', '#8FCDE4', '#A8B6E8', '#CFE9EE'], name: { en: 'Lagoon', pt: 'Lagoa Azul' } },
    { id: 'orchid', finish: 'pearl', ramp: ['#E7B9D2', '#D3ACE6', '#B7B4EC', '#E6D4EE'], name: { en: 'Orchid', pt: 'Orquídea' } },
    { id: 'seaglass', finish: 'pearl', ramp: ['#BCDCBE', '#A8D8CC', '#9AC3D4', '#D8EBE0'], name: { en: 'Sea Glass', pt: 'Vidro do Mar' } },

    { id: 'silver', finish: 'chrome', chrome: { lo: '#3F4745', mid: '#A6AFAC', hi: '#EEF3F1', white: '#FFFFFF' }, name: { en: 'Silver', pt: 'Prata' } },
    { id: 'steel', finish: 'chrome', chrome: { lo: '#2E3B45', mid: '#8698A6', hi: '#DCEBF5', white: '#F7FCFF' }, name: { en: 'Steel', pt: 'Aço' } },
    { id: 'titanium', finish: 'chrome', chrome: { lo: '#24282B', mid: '#6E777C', hi: '#C9D2D8', white: '#F2F6F8' }, name: { en: 'Titanium', pt: 'Titânio' } },
    { id: 'rosechrome', finish: 'chrome', chrome: { lo: '#5E3438', mid: '#C99A9C', hi: '#F8DDDD', white: '#FFF6F4' }, name: { en: 'Rose Chrome', pt: 'Cromo Rosé' } }
  ],

  defaultLacquer: 'nacre',

  /* ---------- hero and gallery ---------- */
  heroPhoto: {
    src: 'nails-coral.jpg', width: 1152, height: 864,
    alt: {
      en: 'A relaxed hand with coral lacquered nails seen from above.',
      pt: 'Uma mão descontraída com unhas esmaltadas de coral, vista de cima.'
    }
  },

  gallery: [
    {
      src: 'hair-bob.jpg', width: 864, height: 1152,
      position: '48% 24%',
      alt: { en: 'A dark blunt bob seen from the side against a pale wall.', pt: 'Bob escuro e reto visto de lado contra uma parede clara.' },
      caption: { en: 'A blunt bob, cut dry and then washed. Nothing added.', pt: 'Bob na régua, cortado em seco e depois lavado. Nada mais foi preciso.' }
    },
    {
      src: 'nails-pearl.jpg', width: 864, height: 1152,
      position: '42% 26%',
      alt: { en: 'Almond nails finished in pearl, the colour turning from aqua to pink.', pt: 'Unhas amendoadas com acabamento perolado, do azul ao rosa.' },
      caption: { en: 'Pearl gel, week two. The shift is still moving.', pt: 'Gel perolado na segunda semana: o brilho continua mudando.' }
    },
    {
      src: 'hair-copper-crop.jpg', width: 864, height: 1152,
      position: '64% 28%',
      alt: { en: 'Copper-coloured hair falling in a smooth line, cut near the jaw.', pt: 'Cabelo cobre liso caindo reto na altura do queixo.' },
      caption: { en: 'Copper glaze, day one. The warmth sits at the ends, not at the root.', pt: 'Banho de cobre no primeiro dia: o calor da cor nas pontas, a raiz tranquila.' }
    },
    {
      src: 'hair-curls.jpg', width: 864, height: 1152,
      position: '46% 34%',
      alt: { en: 'A mass of dark curls, each one shaped separately.', pt: 'Cachos escuros volumosos, cada um moldado um a um.' },
      caption: { en: 'Curls shaped dry, one by one, with nothing to hold the shape.', pt: 'Cachos moldados em seco, um por um, sem nada pesando no fio.' }
    }
  ],

  barPhoto: {
    src: 'lacquer-hand.jpg', width: 800, height: 960,
    alt: {
      en: 'A hand seen from above, its five nails painted flat green so they can be repainted.',
      pt: 'Uma mão vista de cima com as cinco unhas pintadas de verde para experimentar os esmaltes.'
    }
  },

  /* ---------- the studio (São Paulo) ---------- */
  studio: {
    photo: {
      src: 'studio.jpg', width: 1344, height: 756,
      alt: {
        en: 'The studio: three hair chairs under tall windows and a long stone counter for the Lacquer Bar.',
        pt: 'O salão: três poltronas de cabelo perto das janelas grandes e uma bancada comprida de pedra para o Bar de Esmaltes.'
      }
    },
    copy: {
      en: 'Two floors of a quiet house on a leafy lane in São Paulo. Upstairs, three chairs for hair, one client at a time. Downstairs, the Lacquer Bar: a long stone counter, four stools, and the twelve lacquers kept in their own light. We work by appointment only, so nobody waits and nobody is rushed.',
      pt: 'Uma casa tranquila de dois andares no Jardim das Conchas, em São Paulo. Em cima, três poltronas para cabelo e um atendimento por vez. Embaixo, o Bar de Esmaltes: uma bancada comprida de pedra, quatro banquetas e as doze cores sempre na luz certa. Atendemos só com horário agendado, para você chegar, sentar e ficar sem pressa.'
    },
    details: [
      { en: 'Three hair chairs. One client at a time.', pt: 'Três poltronas de cabelo, uma cliente de cada vez.' },
      { en: 'The bar seats four, and each stool has its own lamp.', pt: 'Quatro lugares no Bar de Esmaltes, cada um com sua luminária.' },
      { en: 'Valet parking at the door and room to come as you are.', pt: 'Estacionamento conveniado na porta e café passado na hora.' }
    ],
    hours: [
      { days: [2, 3, 4, 5], open: '10:00', close: '20:00', label: { en: 'Tuesday to Friday', pt: 'Terça a sexta' } },
      { days: [6], open: '09:00', close: '18:00', label: { en: 'Saturday', pt: 'Sábado' } }
    ],
    closedLabel: { en: 'Sunday and Monday', pt: 'Domingo e segunda-feira' }
  },

  /* ---------- the pearl string ---------- */
  loyalty: {
    total: 10,
    gift: {
      en: 'the Lacquer Bar finish on any nail visit, or a Pearl Gloss after a hair service — yours to choose when you get there.',
      pt: 'o acabamento do Bar de Esmaltes em qualquer serviço de unhas, ou um Brilho Pérola depois de um serviço de cabelo. Você escolhe na hora.'
    },
    copy: {
      en: 'Every visit strings one pearl. Nacre is only made by adding, never by taking away, so the string grows instead of being counted down. The tenth pearl is a gift.',
      pt: 'Cada visita coloca uma pérola no seu fio. Madrepérola se faz camada por camada, nunca tirando de onde já cresceu. A décima pérola é um presente nosso para você.'
    }
  },

  /* ---------- take the app home (browser visitors only) ---------- */
  getApp: {
    androidUrl: 'get/atelie-nacar.apk',
    iosUrl: 'get/atelie-nacar.ipa',
    en: {
      title: 'Take the Ateliê Nácar app home.',
      deck: 'Book your hair and nail visits, keep your painted looks and watch your string of pearls grow — right from your home screen.',
      androidBtn: 'Get the Android app (.apk)',
      androidNote: 'Android 8 or newer. Open the downloaded file and allow installation from this source.',
      iosBtn: 'Get the iPhone package (.ipa)',
      iosNote: 'For people who install on iPhone outside the App Store (with a signing tool such as AltStore or Sideloadly).'
    },
    pt: {
      title: 'Leve o app do Ateliê Nácar para casa.',
      deck: 'Agende cabelo e unhas, guarde seus looks de esmalte e veja seu fio de pérolas crescer — direto da tela inicial do celular.',
      androidBtn: 'Baixar app Android (.apk)',
      androidNote: 'Android 8 ou superior. Abra o arquivo baixado e permita a instalação por esta fonte.',
      iosBtn: 'Baixar pacote iPhone (.ipa)',
      iosNote: 'Para quem instala no iPhone fora da App Store, com uma ferramenta de instalação como AltStore ou Sideloadly.'
    }
  },

  /* ---------- how to book on the website ---------- */
  steps: [
    {
      en: 'Choose a service — hair or nails, with the time and the price written plainly.',
      pt: 'Escolha o serviço de cabelo ou de unhas, já com o tempo e o preço em reais bem visíveis.'
    },
    {
      en: 'Choose who does it. Each person at the house keeps their own days.',
      pt: 'Escolha quem cuida de você. Cada pessoa da equipe tem os seus dias na casa.'
    },
    {
      en: 'Find a day on the calendar. A small dot marks the days that still have a free hour.',
      pt: 'Olhe o calendário: os dias com bolinha ainda têm horário livre.'
    },
    {
      en: 'Confirm the time and, if you like, paint a look at the bar to take with you. You can move or cancel afterwards, and every visit adds a pearl to your string.',
      pt: 'Confirme o horário e, se quiser, pinte seu look no Bar de Esmaltes para levar junto. Depois dá para mudar o horário ou cancelar, e cada visita soma uma pérola no seu fio.'
    }
  ],

  /* ---------- interface text ---------- */
  text: {
    en: {
      lang: { code: 'PT', label: 'Switch language to Portuguese' },
      nav: {
        label: 'Sections', bar: 'Lacquer Bar', services: 'Services', team: 'The team',
        gallery: 'Gallery', studio: 'Studio', book: 'Book a visit', skip: 'Skip to content',
        site: 'Website'
      },
      hero: {
        meta: 'Hair and nails · São Paulo',
        tagline: 'Light, laid down in patient layers.',
        title: 'Ateliê Nácar',
        cta: 'Book a visit'
      },
      statement: {
        quote: 'Nacre is not a colour. It is light, returned slowly, in layers thin enough to bend.',
        body: 'A nail is about forty layers of keratin; a pearl is nacre laid down in the same patient way, film over film, until the surface stops being flat and starts giving light back. That is the whole method here. We cut hair dry so the shape is true before it is washed. We build colour in glazes rather than in one guess. And we paint nails at the bar, where you can watch each layer go on.'
      },
      barSection: {
        title: 'The Lacquer Bar',
        deck: 'Five nails, twelve lacquers. Tap a nail on the hand, then a drop. Slide your finger across the hand to move the light.'
      },
      services: {
        title: 'Services and prices',
        note: 'Prices in reais, including the wash and the finish. Nothing is added at the counter.',
        hair: 'Hair', nails: 'Nails', signature: 'The house signature',
        minutes: '{n} min'
      },
      team: {
        title: 'Four pairs of hands.',
        weekdays: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        bookWith: 'Book with {name}',
        swipeHint: 'Swipe along the row to meet everyone.'
      },
      gallery: { title: 'Recent work' },
      studio: {
        title: 'A quiet house in São Paulo.',
        hours: 'Hours', hoursDash: '–', closed: 'Closed'
      },
      pearls: {
        title: 'Ten pearls, and the tenth is a gift.',
        gift: 'The gift',
        stringLabel: 'Ten pearls on a thread; the tenth is the gift.'
      },
      bookingSection: {
        title: 'Booking, without ceremony.',
        cta: 'Open the booking app',
        note: 'The app keeps your visits and your painted looks on this device, online or off.'
      },
      footer: {
        demo: 'Demonstration. Ateliê Nácar is a fictional studio: the people, the prices, the address, the email and the appointments live only on this device and nothing is ever sent anywhere.',
        contact: 'Write or visit'
      },
      bar: {
        hint: 'Tap a nail on the hand, then a drop. Slide a finger over the hand to move the light.',
        nails: 'Nails',
        nailNames: ['Thumb', 'Index', 'Middle', 'Ring', 'Little'],
        repeatAll: 'All five',
        reset: 'Reset',
        greenScreen: 'Green base',
        canvasLabel: 'A hand seen from above with five green-screen nails. Tap a nail to select it and choose a lacquer to paint it.',
        status: '{nail}: {lacquer}, {finish}.',
        carriedReady: 'Take this look to booking',
        rawShowing: 'Showing the unpainted green base.'
      },
      app: {
        title: 'Book a visit',
        brandHome: 'Ateliê Nácar — back to the website',
        tabsLabel: 'Booking app',
        tabs: { book: 'Book', visits: 'Visits', pearls: 'Pearls' },
        back: 'Back',
        steps: { service: 'Service', person: 'Person', day: 'Day', time: 'Time' },
        nextPerson: 'Choose who does it',
        nextDay: 'Choose the day',
        nextTime: 'Choose the time',
        nextReview: 'Review and confirm',
        morning: 'Morning',
        afternoon: 'Afternoon',
        qService: 'What would you like done?',
        qServiceNote: 'Prices in reais, including the wash and the finish.',
        qPerson: 'Who would you like to see?',
        qDay: 'Which day suits you?',
        qTime: 'What time suits you?',
        qReview: 'Is this right for you?',
        personDays: 'In the studio',
        dayLegend: 'Free days have a dot; full days are quiet.',
        noSlots: 'Nothing free on this day. Choose another on the calendar.',
        closed: 'The studio is closed on this day.',
        taken: 'taken',
        prevMonth: 'Previous month', nextMonth: 'Next month',
        total: 'Total',
        gift: 'The tenth pearl is a gift: the finish is on the house.',
        confirm: 'Confirm booking',
        moveConfirm: 'Confirm the new time',
        movingNote: 'Moving “{service}” with {person}. Only the day and time change.',
        keepOriginalShort: 'Never mind, keep it as it was',
        bookedHeadline: 'Your visit is written in.',
        movedHeadline: 'Your visit has a new hour.',
        paintedLook: 'Your painted nails',
        noLookNote: 'Choose your lacquers at the bar on the day.',
        demoAfter: 'Demonstration appointment. Nothing was sent to the studio: this time is kept only on this device.',
        seeVisits: 'See my visits',
        whatNext: 'Book another visit',
        mine: 'Visits',
        mineEmpty: 'No visits yet. When you book a service, it will appear here and a pearl will join your string.',
        bookFirst: 'Book a visit',
        upcoming: 'Coming up',
        past: 'Earlier visits',
        move: 'Move',
        cancel: 'Cancel',
        cancelAsk: 'Cancel this visit?',
        cancelYes: 'Yes, cancel it',
        cancelNo: 'Keep it',
        cancelled: 'Visit cancelled. A pearl came off the string.',
        pastBadge: 'Already happened',
        pearlsTitle: 'Your string of pearls',
        pearlsCount: '{n} of {total} pearls on the string.',
        giftReady: 'Your tenth pearl is a gift: the Lacquer Bar finish on any nail visit, or a Pearl Gloss after a hair service.',
        pearlsToGo: '{n} more visits until your gift pearl. Every visit counts, and moving a visit never takes a pearl away.',
        conflict: 'That time was just taken. Choose another free time above, or pick another day.',
        pastTime: 'That time has already passed. Please choose a later time or another day.',
        fullDayMove: 'There are no free times left on this day. Choose a day with a dot.',
      }
    },

    pt: {
      lang: { code: 'EN', label: 'Mudar o idioma para inglês' },
      nav: {
        label: 'Seções', bar: 'Bar de Esmaltes', services: 'Serviços', team: 'Equipe',
        gallery: 'Galeria', studio: 'O salão', book: 'Agendar horário', skip: 'Pular para o conteúdo',
        site: 'Site'
      },
      hero: {
        meta: 'Cabelo e unhas · São Paulo',
        tagline: 'Luz que se constrói devagar, camada por camada.',
        title: 'Ateliê Nácar',
        cta: 'Agendar horário'
      },
      statement: {
        quote: 'Nácar não é uma cor. É luz devolvida devagar, em camadas finas como folhas.',
        body: 'Uma unha tem umas quarenta camadas de queratina, e uma pérola nasce do mesmo jeito: camada por camada de madrepérola, até a superfície parar de ser fosca e começar a devolver luz. É assim que a gente trabalha aqui. Cortamos o cabelo em seco para enxergar o formato de verdade. A cor nasce em banhos de cor, nunca num chute. E as unhas são pintadas no bar, com você acompanhando cada camada.'
      },
      barSection: {
        title: 'Bar de Esmaltes',
        deck: 'Cinco unhas, doze cores. Toque numa unha da mão e escolha uma gota de esmalte. Deslize o dedo sobre a mão para mover a luz.'
      },
      services: {
        title: 'Serviços e preços',
        note: 'Preços em reais, com lavagem e acabamento incluídos. Nada de surpresa na hora de pagar.',
        hair: 'Cabelo', nails: 'Unhas', signature: 'Assinatura da casa',
        minutes: '{n} min'
      },
      team: {
        title: 'Quatro pares de mãos.',
        weekdays: ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'],
        bookWith: 'Agendar com {name}',
        swipeHint: 'Deslize a lista para conhecer cada uma.'
      },
      gallery: { title: 'Trabalhos recentes' },
      studio: {
        title: 'Nossa casa em São Paulo.',
        hours: 'Horários de funcionamento', hoursDash: '–', closed: 'Fechado'
      },
      pearls: {
        title: 'Dez pérolas, e a décima é presente.',
        gift: 'O presente',
        stringLabel: 'Dez pérolas num fio, e a décima é um presente.'
      },
      bookingSection: {
        title: 'Agendar sem burocracia.',
        cta: 'Abrir o app de agendamento',
        note: 'Seus horários e looks ficam salvos neste aparelho, com ou sem internet.'
      },
      footer: {
        demo: 'Demonstração. O Ateliê Nácar é um salão fictício: as pessoas, os preços, o endereço, o e-mail e os horários existem apenas neste aparelho, e nada é enviado para fora dele.',
        contact: 'Fale com a gente'
      },
      bar: {
        hint: 'Toque numa unha e escolha uma cor. Deslize o dedo na mão para mover a luz.',
        nails: 'Unhas',
        nailNames: ['Polegar', 'Indicador', 'Médio', 'Anelar', 'Mínimo'],
        repeatAll: 'Nas cinco',
        reset: 'Limpar',
        greenScreen: 'Ver base',
        canvasLabel: 'Mão vista de cima com cinco unhas verdes para pintar. Toque numa unha para escolher e pinte com um esmalte.',
        status: '{nail}: {lacquer}, {finish}.',
        carriedReady: 'Levar este look para agendar',
        rawShowing: 'Mostrando as unhas verdes originais.'
      },
      app: {
        title: 'Agendar horário',
        brandHome: 'Ateliê Nácar — voltar para o site',
        tabsLabel: 'Navegação do app',
        tabs: { book: 'Agendar', visits: 'Horários', pearls: 'Pérolas' },
        back: 'Voltar',
        steps: { service: 'Serviço', person: 'Profissional', day: 'Dia', time: 'Horário' },
        nextPerson: 'Escolher quem faz',
        nextDay: 'Escolher o dia',
        nextTime: 'Escolher o horário',
        nextReview: 'Revisar e confirmar',
        morning: 'Manhã',
        afternoon: 'Tarde',
        qService: 'O que você quer fazer?',
        qServiceNote: 'Preços em reais, já com lavagem e finalização.',
        qPerson: 'Com quem você quer agendar?',
        qDay: 'Qual dia fica bom pra você?',
        qTime: 'Que horário funciona melhor?',
        qReview: 'Pode confirmar assim?',
        personDays: 'Trabalha',
        dayLegend: 'Dias com bolinha têm horário livre; dias cheios ficam apagadinhos.',
        noSlots: 'Esse dia não tem mais horário livre. Escolha outro dia com bolinha.',
        closed: 'O salão não abre nesse dia.',
        taken: 'ocupado',
        prevMonth: 'Mês anterior', nextMonth: 'Próximo mês',
        total: 'Total',
        gift: 'Essa é a sua décima pérola: o acabamento é presente da casa!',
        confirm: 'Confirmar agendamento',
        moveConfirm: 'Confirmar novo horário',
        movingNote: 'Mudando o horário de “{service}” com {person}. Só o dia e a hora mudam.',
        keepOriginalShort: 'Deixar como está',
        bookedHeadline: 'Prontinho, horário agendado!',
        movedHeadline: 'Prontinho, horário mudado!',
        paintedLook: 'Suas unhas pintadas',
        noLookNote: 'Você escolhe o esmalte com a gente na hora da visita.',
        demoAfter: 'Agendamento de demonstração. Nada foi enviado ao salão: este horário fica salvo apenas neste aparelho.',
        seeVisits: 'Ver meus horários',
        whatNext: 'Agendar outro horário',
        mine: 'Meus horários',
        mineEmpty: 'Você ainda não tem horários agendados. Quando agendar uma visita, ela aparece aqui e ganha uma pérola.',
        bookFirst: 'Agendar horário',
        upcoming: 'Próximos horários',
        past: 'Visitas anteriores',
        move: 'Mudar horário',
        cancel: 'Cancelar',
        cancelAsk: 'Quer mesmo cancelar essa visita?',
        cancelYes: 'Sim, cancelar',
        cancelNo: 'Manter horário',
        cancelled: 'Visita cancelada. Uma pérola saiu do seu fio.',
        pastBadge: 'Já passou',
        pearlsTitle: 'Seu fio de pérolas',
        pearlsCount: '{n} de {total} pérolas no fio.',
        giftReady: 'Sua décima pérola virou presente: o acabamento do Bar de Esmaltes em qualquer visita de unhas, ou um Brilho Pérola depois de um serviço de cabelo.',
        pearlsToGo: 'Faltam só {n} visitas para o presente. Cada visita soma uma pérola, e mudar o horário não tira nenhuma.',
        conflict: 'Esse horário acabou de ser ocupado. Escolha outro horário livre acima, ou outro dia.',
        pastTime: 'Esse horário já passou. Escolha um horário mais tarde ou outro dia com bolinha.',
        fullDayMove: 'Não há mais horários livres nesse dia. Escolha um dia com bolinha.',
      }
    }
  }
};
