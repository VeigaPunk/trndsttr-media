/* Ateliê Nácar — every word, price and colour of the studio lives in this file. */
window.NACAR = {
  brand: "Ateliê Nácar",
  currency: "R$",
  bookDays: 14,

  /* Opening hours: 0 = Sunday … 6 = Saturday. Minutes from midnight. */
  hours: { 2: [600, 1140], 3: [600, 1140], 4: [600, 1140], 5: [600, 1140], 6: [540, 1020] },

  services: [
    {
      id: "cut", group: "hair", minutes: 60, price: 140, people: ["tomas", "yara"],
      name: { en: "Cut & finish", pt: "Corte e finalização" },
      desc: {
        en: "Cut on dry hair, then washed and finished, so you leave with the shape you can keep at home.",
        pt: "Corte feito no cabelo seco, depois lavado e finalizado, para você sair com o formato que dá para manter em casa."
      }
    },
    {
      id: "colour", group: "hair", minutes: 150, price: 320, people: ["yara"],
      name: { en: "Nacre colour", pt: "Coloração nácar" },
      desc: {
        en: "Depth first, light after — three thin passes, waited out between each. Includes a pearl bath.",
        pt: "Primeiro a profundidade, depois a luz: três camadas finas, com pausa entre elas. Inclui banho de nácar."
      }
    },
    {
      id: "light", group: "hair", minutes: 180, price: 420, people: ["yara"],
      name: { en: "Layered light", pt: "Luz em camadas" },
      desc: {
        en: "Painted by hand from mid-length down. The line grows out soft, never as a stripe.",
        pt: "Pintado à mão do meio do comprimento para baixo. A marca cresce suave, nunca em faixa."
      }
    },
    {
      id: "bath", group: "hair", minutes: 45, price: 110, people: ["yara", "tomas"],
      name: { en: "Pearl bath", pt: "Banho de nácar" },
      desc: {
        en: "Steam, mask and a cold rinse. Forty-five minutes for shine, not for weight.",
        pt: "Vapor, máscara e enxágue frio. Quarenta e cinco minutos para dar brilho, não peso."
      }
    },
    {
      id: "blow", group: "hair", minutes: 40, price: 90, people: ["tomas"],
      name: { en: "Blowout", pt: "Escova" },
      desc: {
        en: "Wash, dry and a round-brush finish that still holds on the third day.",
        pt: "Lavagem, secagem e escova redonda com acabamento que ainda segura no terceiro dia."
      }
    },
    {
      id: "lacquer", group: "nails", minutes: 45, price: 80, people: ["iris", "dalia"], look: true,
      name: { en: "Lacquer Bar", pt: "Barra de lacas" },
      desc: {
        en: "Twelve lacquers, three finishes, four shapes. Your five nails are dressed one by one, with a tap.",
        pt: "Doze lacas, três acabamentos, quatro formatos. Suas cinco unhas são vestidas uma a uma, com um toque."
      }
    },
    {
      id: "semi", group: "nails", minutes: 75, price: 130, people: ["iris", "dalia"], look: true,
      name: { en: "Semi-permanent", pt: "Esmaltação em gel" },
      desc: {
        en: "Lacquer cured under LED. Three weeks of wear and no chips at the tip.",
        pt: "Laca curada em LED. Três semanas de uso e nenhuma lasca na ponta."
      }
    },
    {
      id: "overlay", group: "nails", minutes: 90, price: 170, people: ["iris"], look: true,
      name: { en: "Pearl overlay", pt: "Camada perolada" },
      desc: {
        en: "A sheer powder pressed over the colour, so the light moves when your hand does.",
        pt: "Um pó translúcido prensado sobre a cor, para a luz se mover quando a mão se move."
      }
    },
    {
      id: "repair", group: "nails", minutes: 60, price: 110, people: ["dalia"], look: true,
      name: { en: "Repair & rebuild", pt: "Reparo e reconstrução" },
      desc: {
        en: "One broken nail, an uneven edge, an old set to remove — rebuilt and levelled.",
        pt: "Uma unha quebrada, uma borda irregular, uma aplicação antiga para tirar: reconstruída e nivelada."
      }
    }
  ],

  team: [
    {
      id: "yara", initials: "YS", offDays: [],
      name: "Yara Sampaio",
      role: { en: "Founder, colourist", pt: "Fundadora, colorista" },
      bio: {
        en: "She layers colour the way a shell does it: thin passes, and patience between them. Yara takes every nacre colour and all layered light.",
        pt: "Ela sobrepõe cor como a concha faz: camadas finas e paciência entre elas. Yara atende toda coloração nácar e toda luz em camadas."
      }
    },
    {
      id: "tomas", initials: "TB", offDays: [2],
      name: "Tomás Belo",
      role: { en: "Cutter", pt: "Cortador" },
      bio: {
        en: "Dry cutting, blunt bobs and fringes that grow out clean. Tomás also gives the blowouts and the pearl baths.",
        pt: "Corte a seco, chanel reto e franjas que crescem limpas. Tomás também faz as escovas e os banhos de nácar."
      }
    },
    {
      id: "iris", initials: "ÍC", offDays: [5],
      name: "Íris Cardoso",
      role: { en: "Nail artist", pt: "Artista de unhas" },
      bio: {
        en: "Íris drew the Lacquer Bar — the hand, the twelve colours, the way the pearl sits on a nail. She paints, then presses the powder.",
        pt: "Íris desenhou a Barra de Lacas: a mão, as doze cores, o jeito da pérola sobre a unha. Ela pinta e depois prensa o pó."
      }
    },
    {
      id: "dalia", initials: "DR", offDays: [3],
      name: "Dália Reis",
      role: { en: "Nail technician", pt: "Técnica de unhas" },
      bio: {
        en: "Gel, rebuilds and the repairs nobody else wants to look at. Dália keeps the table clean and the files cleaner.",
        pt: "Gel, reconstruções e os reparos que ninguém quer olhar. Dália mantém a bancada limpa e as lixas mais limpas ainda."
      }
    }
  ],

  gallery: [
    {
      img: "hair-bob.jpg", span: "tall",
      caption: {
        en: "Blunt bob, cut dry, finished with a cold rinse.",
        pt: "Chanel reto, cortado a seco, finalizado com enxágue frio."
      }
    },
    {
      img: "nails-pearl.jpg", span: "wide",
      caption: {
        en: "Sheer pearl over milk white, round shape, on all five.",
        pt: "Pérola translúcido sobre branco leitoso, formato redondo, nas cinco."
      }
    },
    {
      img: "hair-copper-crop.jpg", span: "",
      caption: {
        en: "Copper crop, coloured in two passes four weeks apart.",
        pt: "Corte curto acobreado, colorido em duas etapas com quatro semanas de intervalo."
      }
    },
    {
      img: "hair-curls.jpg", span: "tall",
      caption: {
        en: "Layered light through natural curls, no straightening.",
        pt: "Luz em camadas nos cachos naturais, sem alisar."
      }
    },
  ],

  hero: {
    img: "nails-coral.jpg",
    alt: {
      en: "A hand resting on pearl grey paper, all five nails in coral lacquer with a pearl finish.",
      pt: "Uma mão pousada sobre papel cinza-pérola, as cinco unhas em laca coral com acabamento pérola."
    },
    caption: {
      en: "Coral de Nácar, pearl finish, almond shape — Lacquer Bar",
      pt: "Coral de Nácar, acabamento pérola, formato amêndoa — Barra de Lacas"
    }
  },

  studio: {
    img: "studio.jpg",
    imgAlt: {
      en: "The studio: two hair chairs by a west window and a nail table near the door.",
      pt: "O ateliê: duas cadeiras de cabelo junto à janela oeste e uma bancada de unhas perto da porta."
    },
    address: { en: "Rua das Conchas 214, Loja 3", pt: "Rua das Conchas 214, Loja 3" },
    city: { en: "Vila Madalena, São Paulo", pt: "Vila Madalena, São Paulo" },
    body: {
      en: "Two hair chairs, one nail table, and a window that faces west. The afternoon light is the reason we took the room — it lands on the nail table first, then crosses to the mirror, and that is the light we chose every colour by.",
      pt: "Duas cadeiras de cabelo, uma bancada de unhas e uma janela voltada para o oeste. A luz da tarde foi o motivo de escolhermos esta sala: ela cai primeiro na bancada de unhas, depois atravessa até o espelho, e foi por essa luz que escolhemos cada cor."
    },
    details: [
      { en: "Metro Fradique Coutinho, seven minutes on foot.", pt: "Metrô Fradique Coutinho, sete minutos a pé." },
      { en: "Street door, no stairs. The nail table is on the ground floor.", pt: "Porta na rua, sem escada. A bancada de unhas fica no térreo." },
      { en: "Coffee, cold water, and a shelf of books you are welcome to borrow.", pt: "Café, água gelada e uma estante de livros que você pode levar emprestado." }
    ],
    hoursLabel: { en: "Hours", pt: "Horário" },
    hoursLines: [
      { en: "Tuesday to Friday, 10:00 – 19:00", pt: "Terça a sexta, 10h – 19h" },
      { en: "Saturday, 9:00 – 17:00", pt: "Sábado, 9h – 17h" },
      { en: "Sunday and Monday, closed", pt: "Domingo e segunda, fechado" }
    ]
  },

  lacquer: {
    colours: [
      { id: "coral", name: { en: "Coral de Nácar", pt: "Coral de Nácar" }, hex: "#e0533c" },
      { id: "abalone", name: { en: "Abalone", pt: "Abalone" }, hex: "#17493d" },
      { id: "pearl", name: { en: "Pearl", pt: "Pérola" }, hex: "#eceae4" },
      { id: "moon", name: { en: "Moon Milk", pt: "Leite de Lua" }, hex: "#d8dcd9" },
      { id: "shell", name: { en: "Wet Shell", pt: "Concha Molhada" }, hex: "#b9c7c1" },
      { id: "ink", name: { en: "Ink Tide", pt: "Maré de Tinta" }, hex: "#0f2420" },
      { id: "lining", name: { en: "Rose Lining", pt: "Forro de Rosa" }, hex: "#e2b3ac" },
      { id: "tidepool", name: { en: "Tidepool", pt: "Poça de Maré" }, hex: "#6d9d95" },
      { id: "seaglass", name: { en: "Sea Glass", pt: "Vidro do Mar" }, hex: "#a9d0c0" },
      { id: "lilac", name: { en: "Lilac Hinge", pt: "Dobradiça Lilás" }, hex: "#c3b5cf" },
      { id: "mussel", name: { en: "Deep Mussel", pt: "Mexilhão" }, hex: "#22344d" },
      { id: "vermilion", name: { en: "Faded Vermilion", pt: "Vermelhão" }, hex: "#a63f2d" }
    ],
    finishes: [
      { id: "cream", name: { en: "Cream", pt: "Creme" } },
      { id: "pearl", name: { en: "Pearl", pt: "Pérola" } },
      { id: "chrome", name: { en: "Chrome", pt: "Cromado" } }
    ],
    shapes: [
      { id: "round", name: { en: "Round", pt: "Redonda" } },
      { id: "almond", name: { en: "Almond", pt: "Amêndoa" } },
      { id: "square", name: { en: "Square", pt: "Quadrada" } },
      { id: "coffin", name: { en: "Coffin", pt: "Bailarina" } }
    ],
    digits: {
      en: ["Thumb", "Index", "Middle", "Ring", "Little"],
      pt: ["Polegar", "Indicador", "Médio", "Anelar", "Mínimo"]
    }
  },

  pearls: {
    size: 10,
    gift: {
      en: "Tenth pearl: your next visit is on the house — a pearl bath and a Lacquer Bar look.",
      pt: "Décima pérola: sua próxima visita é por conta da casa — um banho de nácar e um visual da Barra de Lacas."
    }
  },

  ui: {
    en: {
      "lang.button": "Português",
      "lang.aria": "Trocar para português",
      "nav.services": "Services",
      "brand.sub": "hair & nails",
      "nav.lacquer": "Lacquer Bar",
      "nav.team": "Team",
      "nav.gallery": "Work",
      "nav.studio": "Studio",
      "nav.book": "Book a visit",
      "nav.skip": "Skip to content",

      "hero.kicker": "Hair and nails — Vila Madalena",
      "hero.title": "Patient layers of light.",
      "hero.deck": "Ateliê Nácar is built the way a shell is: layer over layer, each one thin. We are slow about colour, careful about nails, and honest about how long a finish lasts.",
      "hero.cta1": "Book a visit",
      "hero.cta2": "Dress a hand in the Lacquer Bar",
      "hero.meta": "Two hair chairs. One nail table. Tue–Sat.",

      "services.kicker": "Services and prices",
      "services.title": "What we do, and what it costs",
      "services.note": "Per visit, in {currency}. Nothing is added at the desk — the price you read is the price you pay.",
      "services.hair": "Hair",
      "services.nails": "Nails",
      "services.min": "{n} min",
      "services.book": "Book {name}",

      "lacquer.kicker": "The signature",
      "lacquer.title": "The Lacquer Bar",
      "lacquer.deck": "Tap a nail, tap a lacquer. It moves to the next nail on its own. Twelve colours, three finishes, four shapes — and the look you build here travels with your booking.",
      "lacquer.handAria": "A hand, palm down, five nails to dress",
      "lacquer.hint": "Tap a nail, then tap a lacquer. It moves to the next nail on its own.",
      "lacquer.undressed": "All five are bare again.",
      "lacquer.selectNail": "Choose a nail",
      "lacquer.shelf": "Twelve lacquers",
      "lacquer.finish": "Finish",
      "lacquer.shape": "Shape",
      "lacquer.say": "{digit} nail · {colour} · {finish} finish · {shape}",
      "lacquer.moved": "{colour} on the {digit} nail. Next: {next}.",
      "lacquer.allDone": "{colour} on the little nail. All five are dressed.",
      "lacquer.use": "Take this look to my booking",
      "lacquer.reset": "Undress all five",
      "lacquer.ready": "Look saved: {colour} on all five nails, {finish} finish, {shape} shape.",
      "lacquer.savedHint": "Saved on this phone and waiting in the app.",

      "team.kicker": "The four of us",
      "team.title": "Four people, one table each",
      "team.does": "Takes",

      "gallery.kicker": "Work",
      "gallery.title": "Finished this month",

      "studio.kicker": "The studio",
      "studio.title": "A room that faces west",
      "studio.cta": "See the drawing and hours on the door",
      "studio.addressLabel": "Address",
      "studio.hoursLegend": "Hours",

      "how.kicker": "How to book",
      "how.title": "Three minutes on your phone",
      "how.steps": [
        "Pick a service and one of us — or let the studio choose.",
        "Choose a day and a free time. The app will not give the same slot twice.",
        "For nails, dress your five nails in the Lacquer Bar. The look is stored with the visit."
      ],
      "how.note": "No password, no account. Your appointments live on this phone; move or cancel them there and the slot goes back to the studio.",
      "how.cta": "Open the booking app",

      "pearls.kicker": "Pearl string",
      "pearls.title": "Every visit adds a pearl",
      "pearls.body": "One pearl per visit, kept on your string. The tenth is a gift from the house.",
      "pearls.count": "{n} of 10 pearls on your string",
      "pearls.none": "Your string is empty — the first pearl comes with your first visit.",
      "pearls.gift": "Tenth pearl reached. Your next visit is on us.",
      "pearls.aria": "Pearl string: {n} of 10",

      "footer.demo": "Ateliê Nácar is a fictional studio, built as a demonstration. No appointment is real, nobody reads your booking, and nothing leaves this device.",
      "footer.rights": "Demonstration built in 2025. All names, prices and addresses are invented.",

      "app.title": "Book with Ateliê Nácar",
      "app.backToSite": "Ateliê Nácar — back to the website",
      "app.bar": "Ateliê Nácar",
      "app.tabs": "Booking sections",
      "app.tab.book": "Book",
      "app.tab.appts": "My appointments",
      "app.tab.appts.count": "My appointments, {n} saved",
      "app.step": "Step {i} of {n}",
      "app.back": "Back",
      "app.next": "Continue",
      "app.cancel": "Cancel",
      "app.close": "Close",

      "step.service": "Pick a service",
      "step.person": "Pick a person",
      "step.day": "Pick a day",
      "step.time": "Pick a time",
      "step.look": "Dress your nails",
      "step.confirm": "Confirm",

      "pick.anyone": "First available",
      "pick.anyoneNote": "The studio picks whoever is free at your time.",
      "pick.personTakes": "{n} of your services",
      "pick.noTimes": "Nothing free",
      "pick.booked": "taken",
      "pick.free": "free",
      "pick.closed": "Closed",
      "pick.dayOff": "Not in today",
      "pick.noneLeft": "Nothing left this day. Try the next one.",
      "pick.timeAria": "{time}, {state}",
      "pick.freeWith": "with {name}",
      "pick.timeZone": "Times are São Paulo time.",

      "look.note": "You can change this in the app any time before you arrive.",
      "look.summary": "Your five nails",
      "look.mixed": "Mixed",
      "look.bare": "Bare",
      "look.allSame": "All five in {colour}",

      "form.legend": "Who is coming",
      "form.name": "Your name",
      "form.namePh": "First and last name",
      "form.nameErr": "Add a name so we know who is arriving.",
      "form.phone": "Mobile",
      "form.phonePh": "11 91234 5678",
      "form.phoneErr": "Add a mobile with at least 8 digits, with the area code.",
      "form.note": "We only use this to confirm the visit.",

      "confirm.title": "Check it over",
      "confirm.service": "Service",
      "confirm.person": "With",
      "confirm.when": "When",
      "confirm.duration": "Duration",
      "confirm.price": "Price",
      "confirm.look": "Look",
      "confirm.lookNone": "Not a nail service — no look needed.",
      "confirm.submit": "Confirm booking",
      "confirm.working": "Saving…",

      "appts.moved": "Moved to {date}, {time}.",
      "appts.cancelled": "Cancelled. The slot is back with the studio.",

      "err.conflict": "That slot went while you were choosing. Nothing was booked — pick another time.",
      "err.past": "That time has already passed. Pick a later one.",
      "err.generic": "The booking could not be saved on this device. Check that storage is allowed and try again.",

      "done.kicker": "Booked",
      "done.title": "{service}, {date}",
      "done.pearl": "Pearl added: {n} of 10 on your string.",
      "done.gift": "That is the tenth pearl — your next visit is a gift.",
      "done.demo": "This is a demonstration: nothing was sent to the studio and no one is expecting you.",
      "done.view": "See my appointments",
      "done.again": "Book another",

      "appts.title": "My appointments",
      "appts.count": "{n} on this phone",
      "appts.emptyTitle": "Nothing booked yet",
      "appts.emptyBody": "Pick a service, a person and a time, and it will wait for you here.",
      "appts.emptyCta": "Start a booking",
      "appts.move": "Move",
      "appts.cancel": "Cancel appointment",
      "appts.moveTitle": "Move this appointment",
      "appts.moveIntro": "{service} with {person}. Choose a new day and time.",
      "appts.moveSave": "Move it here",
      "appts.cancelTitle": "Cancel this appointment?",
      "appts.cancelBody": "{service} on {date} at {time} with {person}. The slot goes back to the studio.",
      "appts.cancelKeep": "Keep it",
      "appts.cancelYes": "Cancel it",
      "appts.lookLabel": "Look",
      "appts.ref": "Reference {ref}"
    },

    pt: {
      "lang.button": "English",
      "lang.aria": "Switch to English",
      "nav.services": "Serviços",
      "brand.sub": "cabelo & unhas",
      "nav.lacquer": "Barra de Lacas",
      "nav.team": "Equipe",
      "nav.gallery": "Trabalhos",
      "nav.studio": "Ateliê",
      "nav.book": "Agendar",
      "nav.skip": "Ir para o conteúdo",

      "hero.kicker": "Cabelo e unhas — Vila Madalena",
      "hero.title": "Camadas de luz, com paciência.",
      "hero.deck": "O Ateliê Nácar é feito como uma concha: camada sobre camada, cada uma fina. Somos lentos com cor, cuidadosos com unhas e honestos sobre quanto tempo um acabamento dura.",
      "hero.cta1": "Agendar uma visita",
      "hero.cta2": "Vestir uma mão na Barra de Lacas",
      "hero.meta": "Duas cadeiras de cabelo. Uma bancada de unhas. Ter–Sáb.",

      "services.kicker": "Serviços e preços",
      "services.title": "O que fazemos e quanto custa",
      "services.note": "Por visita, em {currency}. Nada é acrescentado na hora de pagar: o preço que você lê é o preço que você paga.",
      "services.hair": "Cabelo",
      "services.nails": "Unhas",
      "services.min": "{n} min",
      "services.book": "Agendar {name}",

      "lacquer.kicker": "A assinatura",
      "lacquer.title": "A Barra de Lacas",
      "lacquer.deck": "Toque numa unha, toque numa laca. Ela passa para a unha seguinte sozinha. Doze cores, três acabamentos, quatro formatos — e o visual que você monta aqui vai junto com o seu agendamento.",
      "lacquer.handAria": "Uma mão, palma para baixo, cinco unhas para vestir",
      "lacquer.hint": "Toque numa unha e depois numa laca. Ela passa para a unha seguinte sozinha.",
      "lacquer.undressed": "As cinco estão nuas de novo.",
      "lacquer.selectNail": "Escolha uma unha",
      "lacquer.shelf": "Doze lacas",
      "lacquer.finish": "Acabamento",
      "lacquer.shape": "Formato",
      "lacquer.say": "Unha {digit} · {colour} · acabamento {finish} · {shape}",
      "lacquer.moved": "{colour} na unha {digit}. Próxima: {next}.",
      "lacquer.allDone": "{colour} na unha mínima. As cinco estão vestidas.",
      "lacquer.use": "Levar este visual para o agendamento",
      "lacquer.reset": "Despir as cinco",
      "lacquer.ready": "Visual salvo: {colour} nas cinco unhas, acabamento {finish}, formato {shape}.",
      "lacquer.savedHint": "Salvo neste celular e esperando no app.",

      "team.kicker": "Nós quatro",
      "team.title": "Quatro pessoas, uma bancada cada",
      "team.does": "Atende",

      "gallery.kicker": "Trabalhos",
      "gallery.title": "Prontos neste mês",

      "studio.kicker": "O ateliê",
      "studio.title": "Uma sala voltada para o oeste",
      "studio.cta": "Ver o desenho e o horário na porta",
      "studio.addressLabel": "Endereço",
      "studio.hoursLegend": "Horário",

      "how.kicker": "Como agendar",
      "how.title": "Três minutos no celular",
      "how.steps": [
        "Escolha um serviço e uma de nós — ou deixe o ateliê escolher.",
        "Escolha um dia e um horário livre. O app não entrega o mesmo horário duas vezes.",
        "Para unhas, vista suas cinco unhas na Barra de Lacas. O visual fica guardado com a visita."
      ],
      "how.note": "Sem senha, sem cadastro. Seus agendamentos ficam neste celular; remarcar ou cancelar por aqui devolve o horário para o ateliê.",
      "how.cta": "Abrir o app de agendamento",

      "pearls.kicker": "Fio de pérolas",
      "pearls.title": "Cada visita acrescenta uma pérola",
      "pearls.body": "Uma pérola por visita, guardada no seu fio. A décima é presente da casa.",
      "pearls.count": "{n} de 10 pérolas no seu fio",
      "pearls.none": "Seu fio está vazio — a primeira pérola vem na primeira visita.",
      "pearls.gift": "Décima pérola alcançada. Sua próxima visita é por nossa conta.",
      "pearls.aria": "Fio de pérolas: {n} de 10",

      "footer.demo": "Ateliê Nácar é um ateliê fictício, feito como demonstração. Nenhum agendamento é real, ninguém lê o que você marca e nada sai deste aparelho.",
      "footer.rights": "Demonstração feita em 2025. Nomes, preços e endereços são inventados.",

      "app.title": "Agendar no Ateliê Nácar",
      "app.backToSite": "Ateliê Nácar — voltar ao site",
      "app.bar": "Ateliê Nácar",
      "app.tabs": "Seções do agendamento",
      "app.tab.book": "Agendar",
      "app.tab.appts": "Meus agendamentos",
      "app.tab.appts.count": "Meus agendamentos, {n} salvos",
      "app.step": "Passo {i} de {n}",
      "app.back": "Voltar",
      "app.next": "Continuar",
      "app.cancel": "Cancelar",
      "app.close": "Fechar",

      "step.service": "Escolha um serviço",
      "step.person": "Escolha uma pessoa",
      "step.day": "Escolha um dia",
      "step.time": "Escolha um horário",
      "step.look": "Vista suas unhas",
      "step.confirm": "Confirmar",

      "pick.anyone": "Primeiro horário livre",
      "pick.anyoneNote": "O ateliê escolhe quem estiver livre no seu horário.",
      "pick.personTakes": "{n} dos seus serviços",
      "pick.noTimes": "Sem horário",
      "pick.booked": "ocupado",
      "pick.free": "livre",
      "pick.closed": "Fechado",
      "pick.dayOff": "Não está hoje",
      "pick.noneLeft": "Não sobrou nada neste dia. Tente o próximo.",
      "pick.timeAria": "{time}, {state}",
      "pick.freeWith": "com {name}",
      "pick.timeZone": "Horários de São Paulo.",

      "look.note": "Você pode mudar isso no app até a hora de chegar.",
      "look.summary": "Suas cinco unhas",
      "look.mixed": "Misturado",
      "look.bare": "Nua",
      "look.allSame": "As cinco em {colour}",

      "form.legend": "Quem vem",
      "form.name": "Seu nome",
      "form.namePh": "Nome e sobrenome",
      "form.nameErr": "Coloque um nome para sabermos quem chega.",
      "form.phone": "Celular",
      "form.phonePh": "11 91234 5678",
      "form.phoneErr": "Coloque um celular com pelo menos 8 dígitos, com DDD.",
      "form.note": "Usamos só para confirmar a visita.",

      "confirm.title": "Confira tudo",
      "confirm.service": "Serviço",
      "confirm.person": "Com",
      "confirm.when": "Quando",
      "confirm.duration": "Duração",
      "confirm.price": "Preço",
      "confirm.look": "Visual",
      "confirm.lookNone": "Não é serviço de unha — não precisa de visual.",
      "confirm.submit": "Confirmar agendamento",
      "confirm.working": "Salvando…",

      "appts.moved": "Remarcado para {date}, às {time}.",
      "appts.cancelled": "Cancelado. O horário voltou para o ateliê.",

      "err.conflict": "Esse horário acabou de ser ocupado enquanto você escolhia. Nada foi agendado — escolha outro horário.",
      "err.past": "Esse horário já passou. Escolha um mais tarde.",
      "err.generic": "Não foi possível salvar o agendamento neste aparelho. Verifique se o armazenamento está liberado e tente de novo.",

      "done.kicker": "Agendado",
      "done.title": "{service}, {date}",
      "done.pearl": "Pérola adicionada: {n} de 10 no seu fio.",
      "done.gift": "Essa é a décima pérola — sua próxima visita é presente.",
      "done.demo": "Isto é uma demonstração: nada foi enviado ao ateliê e ninguém está esperando você.",
      "done.view": "Ver meus agendamentos",
      "done.again": "Agendar outro",

      "appts.title": "Meus agendamentos",
      "appts.count": "{n} neste celular",
      "appts.emptyTitle": "Nada agendado ainda",
      "appts.emptyBody": "Escolha um serviço, uma pessoa e um horário, e ele fica esperando aqui.",
      "appts.emptyCta": "Começar um agendamento",
      "appts.move": "Remarcar",
      "appts.cancel": "Cancelar agendamento",
      "appts.moveTitle": "Remarcar este agendamento",
      "appts.moveIntro": "{service} com {person}. Escolha um novo dia e horário.",
      "appts.moveSave": "Remarcar para aqui",
      "appts.cancelTitle": "Cancelar este agendamento?",
      "appts.cancelBody": "{service} em {date}, às {time}, com {person}. O horário volta para o ateliê.",
      "appts.cancelKeep": "Manter",
      "appts.cancelYes": "Cancelar",
      "appts.lookLabel": "Visual",
      "appts.ref": "Referência {ref}"
    }
  }
};
