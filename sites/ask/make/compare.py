"""Writes compare.html for both sites: the old menu chatbot beside Ask, with the same question for both."""
import json
SITES = {
 "zion": dict(lang="en", title="The old way and Ask", back="Zion, plainly", old="The old way", new="Ask", note="A recreation of a typical menu chatbot, written for this comparison. It is not the park's.",
   hint="Type a message", send="Send", bot="Park Assistant", status="Automated replies", ink="#2b1a14", paper="#f3e8d6", accent="#8c2f1b", font="national-park", bubble="#3a6ea5",
   steps={
    "start": dict(say=["Hi! I'm the Park Assistant. Please choose an option:"], options=[["1. Hours", "hours"], ["2. Fees", "fees"], ["3. Pets", "pets"], ["4. Vehicles", "cars"], ["5. Talk to an agent", "agent"]]),
    "hours": dict(say=["The park is open every day. Did that answer your question?"], options=[["1. Yes", "end"], ["2. No", "agent"]]),
    "fees": dict(say=["Fees vary. Please see our Fees page. Did that answer your question?"], options=[["1. Yes", "end"], ["2. No", "agent"]]),
    "pets": dict(say=["Pets are allowed in some areas of the park. Did that answer your question?"], options=[["1. Yes", "end"], ["2. No", "agent"]]),
    "cars": dict(say=["Some vehicles have restrictions. Please see our Vehicles page. Did that answer your question?"], options=[["1. Yes", "end"], ["2. No", "agent"]]),
    "miss": dict(say=["Sorry, I didn't understand that. Please choose an option from 1 to 5."], options=[["1. Hours", "hours"], ["2. Fees", "fees"], ["3. Pets", "pets"], ["4. Vehicles", "cars"], ["5. Talk to an agent", "agent"]]),
    "agent": dict(say=["I'll transfer you to an agent.", "All agents are busy. You are number 14 in line."]),
    "queue": dict(say=["Thanks for waiting. You are number 14 in line."]),
    "end": dict(say=["Great! Have a nice day."])}),
 "jacaranda": dict(lang="pt-BR", title="O jeito antigo e o Ask", back="Condomínio Jacarandá", old="O jeito antigo", new="Ask", note="Recriação de um chatbot de menu comum, escrita para esta comparação.",
   hint="Digite uma mensagem", send="Enviar", bot="Assistente Virtual", status="Respostas automáticas", ink="#2a1f3d", paper="#f5f0e8", accent="#4b2a73", font="jost", bubble="#1f7a5c",
   steps={
    "start": dict(say=["Olá! Sou a assistente virtual do condomínio. Escolha uma opção:"], options=[["1. Mudanças", "move"], ["2. Obras", "works"], ["3. Animais", "pets"], ["4. Salão de festas", "party"], ["5. Falar com atendente", "agent"]]),
    "move": dict(say=["Mudanças devem ser agendadas com a administração. Isso respondeu à sua dúvida?"], options=[["1. Sim", "end"], ["2. Não", "agent"]]),
    "works": dict(say=["Obras têm horário definido no regulamento. Isso respondeu à sua dúvida?"], options=[["1. Sim", "end"], ["2. Não", "agent"]]),
    "pets": dict(say=["Animais são permitidos, conforme o regulamento. Isso respondeu à sua dúvida?"], options=[["1. Sim", "end"], ["2. Não", "agent"]]),
    "party": dict(say=["O salão deve ser reservado com antecedência. Isso respondeu à sua dúvida?"], options=[["1. Sim", "end"], ["2. Não", "agent"]]),
    "miss": dict(say=["Desculpe, não entendi. Digite um número de 1 a 5."], options=[["1. Mudanças", "move"], ["2. Obras", "works"], ["3. Animais", "pets"], ["4. Salão de festas", "party"], ["5. Falar com atendente", "agent"]]),
    "agent": dict(say=["Vou transferir você para um atendente.", "Todos os atendentes estão ocupados. Você é o número 14 da fila."]),
    "queue": dict(say=["Obrigado por aguardar. Você é o número 14 da fila."]),
    "end": dict(say=["Que bom! Tenha um ótimo dia."])}),
}
PAGE = """<!doctype html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s | %(back)s</title>
<style>
@font-face { font-family: Head; src: url(/font/%(font)s.woff2) format("woff2"); font-weight: 100 900; }
* { box-sizing: border-box; margin: 0; }
html, body { height: 100%%; }
body { display: grid; grid-template-rows: auto 1fr; background: %(paper)s; color: %(ink)s; font: 16px/1.45 system-ui, sans-serif; }
header { padding: 20px 32px 12px; font: 600 17px/1.3 Head, sans-serif; } header a { color: %(accent)s; text-underline-offset: 3px; }
main { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; padding: 8px 32px 32px; min-height: 0; }
section { display: grid; grid-template-rows: auto 1fr; min-height: 0; }
h1, h2 { font: 600 clamp(26px, 3vw, 44px)/1.1 Head, sans-serif; padding-bottom: 14px; }
.old, .new { min-height: 0; overflow: hidden; border-radius: 10px; }
.old { display: grid; grid-template-rows: auto 1fr auto auto; background: #fff; border: 1px solid #0002; color: #222; font-family: Arial, Helvetica, sans-serif; }
.new { background: #121311; }
.bar { padding: 12px 16px; background: %(bubble)s; color: #fff; font-weight: 700; } .bar small { display: block; font-weight: 400; }
#old-log { overflow-y: auto; padding: 16px; background: #eef1f4; min-height: 0; }
.msg { width: fit-content; max-width: 82%%; margin-bottom: 8px; padding: 9px 12px; border-radius: 12px; background: #fff; border: 1px solid #0001; }
.me { margin-left: auto; background: %(bubble)s; color: #fff; }
.options { display: grid; gap: 6px; justify-items: start; margin: 4px 0 12px; } .options button { min-height: 44px; padding: 8px 14px; font: inherit; color: #1d4f82; background: #fff; border: 1px solid #1d4f82; border-radius: 20px; cursor: pointer; }
.typing i { display: inline-block; width: 7px; height: 7px; margin-right: 4px; border-radius: 50%%; background: #888; animation: t 1s infinite; } .typing i:nth-child(2) { animation-delay: .15s; } .typing i:nth-child(3) { animation-delay: .3s; }
@keyframes t { 50%% { opacity: .25; } }
#old-form { display: flex; border-top: 1px solid #0002; } #old-form input { flex: 1; min-width: 0; min-height: 48px; padding: 0 16px; border: 0; font: inherit; } #old-form button { min-width: 80px; border: 0; background: #fff; color: #1d4f82; font: 700 16px Arial; cursor: pointer; }
.note { padding: 8px 16px; font-size: 13px; color: #555; background: #fff; border-top: 1px solid #0001; }
:focus-visible { outline: 3px solid %(accent)s; outline-offset: -3px; }
@media (max-width: 760px) { body { height: auto; } main { grid-template-columns: 1fr; padding: 8px 16px 24px; } .old, .new { height: 70vh; } header { padding: 16px 16px 8px; } }
@media (prefers-reduced-motion: reduce) { .typing i { animation: none; } }
</style>
</head>
<body>
<header><a href="/">%(back)s</a></header>
<main>
<section aria-labelledby="a"><h1 id="a">%(old)s</h1><div class="old">
<div class="bar">%(bot)s<small>%(status)s</small></div><div id="old-log" role="log" tabindex="0"></div>
<form id="old-form"><input aria-label="%(hint)s" placeholder="%(hint)s" autocomplete="off"><button>%(send)s</button></form><p class="note">%(note)s</p></div></section>
<section aria-labelledby="b"><h2 id="b">%(new)s</h2><div class="new"><site-ask inline></site-ask></div></section>
</main>
<script>window.OLD_BOT = %(script)s;</script>
<script src="/ask/old.js"></script>
<script src="/ask/ask.js" defer></script>
</body>
</html>
"""
for name, site in SITES.items():
    open(f"../{name}/compare.html", "w", encoding="utf-8").write(PAGE % {**site, "script": json.dumps(site["steps"], ensure_ascii=False)})
