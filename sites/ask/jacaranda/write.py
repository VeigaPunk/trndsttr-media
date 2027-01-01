"""Writes guide.json for the fictional Condomínio Jacarandá. The rules are invented for the demo."""
import json, re, unicodedata

RULES = """
# mudancas | Mudanças
## Quando pode | Mudanças de entrada ou de saída acontecem de segunda a sexta, das 9h às 17h, e aos sábados, das 9h às 13h. Aos domingos e feriados não há mudança.
## Como agendar | O agendamento é feito com a administração, com pelo menos 5 dias úteis de antecedência. Só há uma mudança por bloco por dia. Informe o bloco, o apartamento, a placa do caminhão e o nome da transportadora.
## Elevador de serviço | A mudança usa só o elevador de serviço, protegido com as mantas que ficam na portaria. A cabine tem 2,10 m de altura, 1,40 m de profundidade e porta de 0,80 m. O que não couber sobe pela escada ou por içamento.
## Içamento | O içamento pela fachada precisa de empresa com seguro de responsabilidade civil e ART assinada por engenheiro. Os documentos chegam à administração 10 dias úteis antes. Não há içamento aos sábados.
## Caminhão | O portão de carga tem 2,60 m de altura. Caminhões mais altos param na Rua das Paineiras, na vaga de carga e descarga, por até 2 horas.
## Taxa e caução | A taxa de mudança é de R$ 180,00 e vem no boleto do mês seguinte. Há também uma caução de R$ 500,00, devolvida em até 7 dias úteis depois da vistoria do elevador e dos corredores.
# obras | Obras e reformas
## Horário de barulho | Furadeira, marreta e serra podem ser usadas de segunda a sexta, das 9h às 12h e das 13h30 às 17h. Aos sábados, domingos e feriados não pode haver barulho de obra.
## Serviços sem barulho | Pintura, montagem de móveis sem furadeira e troca de lâmpadas podem ser feitas também aos sábados, das 9h às 14h.
## Precisa de autorização | Qualquer obra que mexa em parede, piso, parte elétrica, água ou gás precisa de autorização do síndico e de ART ou RRT. A resposta sai em até 10 dias úteis.
## Paredes que não podem ser tocadas | Os blocos A e B são de alvenaria estrutural: nenhuma parede pode ser removida ou aberta. No bloco C, só as paredes marcadas em azul na planta do apartamento podem ser removidas.
## Prestadores | Prestadores são cadastrados na portaria com nome e documento até as 17h do dia anterior. Eles entram a partir das 8h30 e saem até as 17h30.
## Entulho | O entulho sai ensacado, pelo elevador de serviço, das 14h às 16h. O condomínio não oferece caçamba. A caçamba na rua depende de licença da prefeitura e é paga pelo morador.
## Ar-condicionado | A condensadora fica só na laje técnica da varanda de serviço. Não é permitido instalar na fachada. A instalação precisa de autorização e segue o horário de barulho.
# silencio | Silêncio e convivência
## Horário de silêncio | O silêncio vale das 22h às 8h, de domingo a quinta, e das 23h às 9h, às sextas, aos sábados e nas vésperas de feriado.
## Instrumentos musicais | Instrumentos podem ser tocados das 10h às 20h, por até 2 horas seguidas. Bateria só com abafador ou na sala de música do bloco C.
## Como reclamar | A reclamação é registrada na portaria ou por escrito com a administração, com data e hora. A identidade de quem reclama não é informada ao vizinho.
# animais | Animais
## Quantos e quais | Cada apartamento pode ter até 3 animais domésticos. Não há limite de peso nem de raça. A carteira de vacinação é entregue à administração todo ano.
## Elevador e áreas comuns | Animais usam o elevador de serviço, sempre com guia ou no colo. Se o elevador de serviço estiver reservado para mudança ou parado, podem usar o social no colo ou na caixa de transporte.
## Onde não podem entrar | Animais não entram na piscina, na academia, no salão de festas nem no parquinho. O cão-guia entra em todos os lugares.
## Espaço pet | O espaço pet fica atrás do bloco B e abre das 6h às 22h. Cães podem ficar soltos ali, com o dono presente.
# salao | Salão de festas e churrasqueiras
## Reserva do salão | O salão é reservado com até 90 dias de antecedência e no mínimo 7 dias. Cada apartamento pode ter uma reserva futura por vez. Quem está com o boleto atrasado não pode reservar.
## Valor | O salão custa R$ 250,00 de segunda a quinta e R$ 380,00 de sexta a domingo e em feriados. A limpeza está incluída.
## Lotação e horário | O salão recebe até 60 pessoas, das 10h às 23h. O som deve ser desligado às 22h, em qualquer dia.
## Convidados | A lista de convidados chega à portaria até as 18h da véspera. Convidados não usam a piscina e não estacionam na garagem.
## Churrasqueiras | As duas churrasqueiras custam R$ 90,00 por período: das 10h às 16h ou das 17h às 22h. Cada uma recebe até 20 pessoas.
## Cancelamento | Com 15 dias ou mais de antecedência, o valor é devolvido inteiro. Entre 14 e 5 dias, volta metade. Com menos de 5 dias, não há devolução.
# piscina | Piscina e academia
## Horário da piscina | A piscina abre de terça a domingo, das 8h às 21h. Às segundas fecha para tratamento da água. Se a segunda for feriado, abre, e a manutenção passa para terça.
## Exame médico | O exame dermatológico é obrigatório e vale 6 meses. É feito no próprio condomínio, no primeiro sábado do mês, das 9h às 12h, por R$ 25,00.
## Crianças | Menores de 12 anos só entram na piscina com um responsável maior de 18 anos.
## Visitantes na piscina | Cada apartamento pode levar até 2 visitantes por dia, de terça a sexta. Aos fins de semana e feriados a piscina é só dos moradores. Visitantes também fazem o exame.
## Academia | A academia abre todos os dias, das 5h30 às 23h. Menores de 16 anos entram só com um responsável. Personal trainers são cadastrados na portaria.
# garagem | Garagem e bicicletas
## Vagas | Cada apartamento tem uma vaga, marcada com o número da unidade. Os apartamentos de final 1 e 4 têm duas. A altura máxima da garagem é de 2,20 m.
## Aluguel de vaga | A vaga só pode ser alugada para outro morador, com contrato entregue à administração. Não é permitido alugar para quem não mora no condomínio.
## Visitantes | Há 6 vagas de visitantes, por ordem de chegada, por até 4 horas. Não é possível pernoitar nelas.
## Carro elétrico | Há 2 carregadores no subsolo 1, usados por até 4 horas com reserva na portaria. O consumo custa R$ 1,10 por kWh e vem no boleto. Não é permitido carregar o carro em tomada comum. Quem quiser um carregador na própria vaga precisa de projeto elétrico, ART e autorização.
## Bicicletas e patinetes | O bicicletário fica no subsolo 1 e tem 80 ganchos. Bicicletas podem subir pelo elevador de serviço. Baterias de bicicletas e patinetes elétricos não podem ser carregadas nos corredores nem na garagem.
# portaria | Portaria, entregas e visitas
## Encomendas | A portaria recebe encomendas 24 horas e guarda por até 7 dias. Volumes com mais de 20 kg ou mais de 1 metro só são aceitos com o morador presente.
## Entregas de comida | O entregador não sobe. O morador retira na portaria. Pessoas com mobilidade reduzida podem pedir que o funcionário leve até a porta.
## Entrega de móveis | Móveis e eletrodomésticos grandes chegam de segunda a sexta, das 9h às 17h, e aos sábados, das 9h às 13h, pelo elevador de serviço. A entrega de um ou dois volumes não paga taxa de mudança.
## Visitas | Visitas são anunciadas pelo interfone. O morador pode deixar uma lista permanente de até 10 pessoas autorizadas.
## Aluguel por temporada | Aluguel por menos de 30 dias não é permitido, conforme a assembleia de março de 2025.
# lixo | Lixo e reciclagem
## Coleta | O lixo comum fica na lixeira de cada andar e é retirado todos os dias às 20h. Depois das 20h, leve ao depósito do térreo.
## Recicláveis | Papel, plástico, metal e vidro vão nos contêineres verdes do térreo. A coleta seletiva passa às terças e sextas.
## Móveis e eletrônicos | Móveis velhos não podem ficar no depósito. A administração agenda o cata-treco da prefeitura, que passa na última quinta-feira do mês. Pilhas e eletrônicos vão na caixa da portaria.
# taxas | Boleto, multas e assembleia
## Vencimento | O boleto vence no dia 10. Se o dia 10 cair em fim de semana ou feriado, pode ser pago no próximo dia útil sem multa.
## Atraso | O atraso tem multa de 2% e juros de 1% ao mês. Depois de 60 dias, a cobrança passa para o advogado.
## Multas por descumprir regras | A primeira vez é uma advertência por escrito. A segunda custa metade da taxa mensal e a terceira custa uma taxa inteira. O morador tem 15 dias para se defender.
## Assembleia | A assembleia ordinária é em março. A convocação sai com 10 dias de antecedência. Inquilinos podem votar nas despesas comuns se o dono não comparecer e houver procuração.
# emergencia | Emergências e manutenção
## Vazamento de gás | Não acenda a luz nem use o elevador. Abra as janelas, feche o registro na área de serviço, saia e ligue 193. Depois avise a portaria.
## Vazamento de água | O registro geral do apartamento fica atrás da porta da área de serviço. Se a água vier do vizinho, a portaria aciona o zelador a qualquer hora.
## Quem paga o conserto | Canos verticais são do condomínio. Canos horizontais, dentro do apartamento, são do dono da unidade.
## Elevador parado | Aperte o botão do interfone e espere. A equipe técnica chega em até 40 minutos. Não tente sair da cabine.
## Falta de luz | O gerador cobre a portaria, a luz dos corredores e um elevador por bloco, por até 6 horas. Ele não alimenta os apartamentos.
"""

def slug(text):
    plain = unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")

pages = []
for line in RULES.strip().splitlines():
    if line.startswith("# "):
        id_, name = (p.strip() for p in line[2:].split("|"))
        pages.append({"id": id_, "name": name, "sections": []})
    else:
        title, text = (p.strip() for p in line[3:].split("|", 1))
        pages[-1]["sections"].append({"id": f"{pages[-1]['id']}-{slug(title)}", "title": title, "blocks": [{"kind": "p", "text": text}]})
json.dump({"pages": pages}, open("guide.json", "w"), ensure_ascii=False, indent=1)
print(len(pages), sum(len(p["sections"]) for p in pages))
