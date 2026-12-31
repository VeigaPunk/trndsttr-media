// The Ask button of the showcase sites, grown from the one on the VeigaPunk sites (sitecast/helper).
// New here: each answer points at the exact rules it used, a line says what the answer cost, and the owner can change model.
(() => {
  if (customElements.get("site-ask")) return;
  const PT = document.documentElement.lang.toLowerCase().startsWith("pt");
  const T = PT ? { open: "Ask", close: "Fechar", you: "Sua pergunta", hint: "Conte a sua situação", send: "Enviar", stop: "Parar", reading: "Lendo as regras", thinking: "Pensando",
      note: "Uma IA responde, só com as regras deste site. Não envie dados pessoais.", none: "A resposta não chegou. Tente de novo.", net: "Sem conexão com o site. Tente de novo.", stopped: "Parado.",
      read: "lidos", wrote: "escritos", free: "R$ 0 no omp pass", month: "do mês no OpenDesign Go", model: "Modelo", rule: "Ver a regra: " }
    : { open: "Ask", close: "Close", you: "Your question", hint: "Describe your situation", send: "Send", stop: "Stop", reading: "Reading the guide", thinking: "Thinking",
      note: "An AI answers, only from this guide. Leave out anything private.", none: "No answer came back. Please try again.", net: "Could not reach the site. Please try again.", stopped: "Stopped.",
      read: "read", wrote: "written", free: "$0 on omp pass", month: "of a month of OpenDesign Go", model: "Model", rule: "See the rule: " };
  const KEY = "ask-code";
  let code = "";
  try { code = localStorage.getItem(KEY) ?? ""; } catch { /* private window */ }
  // A link ending in #ask=CODE unlocks the owner's models in this browser.
  const unlock = location.hash.match(/^#ask=([\w-]+)$/);
  if (unlock) {
    code = unlock[1];
    try { localStorage.setItem(KEY, code); } catch { /* lasts for this page */ }
    history.replaceState(history.state, "", location.pathname + location.search);
  }

  const CSS = `
    :host { all: initial; position: fixed; right: max(16px, env(safe-area-inset-right)); bottom: max(16px, env(safe-area-inset-bottom)); z-index: 2147483000;
      --ink: #f3f1ea; --soft: #aaa79c; --paper: #121311; --lift: #1d1f1b; --line: #3a3c35; --mark: #ffd84d; --on-mark: #17150a; }
    :host([inline]) { position: static; display: block; height: 100%; }
    * { box-sizing: border-box; font-family: "JetBrains Mono Ask", "JetBrains Mono", ui-monospace, monospace; font-variant-ligatures: none; letter-spacing: 0; }
    [hidden] { display: none !important; }
    button, select { cursor: pointer; color: inherit; background: none; border: 0; font-size: 14px; }
    :focus-visible { outline: 2px solid var(--mark); outline-offset: 2px; }
    .slug { background: var(--mark); color: var(--on-mark); font-weight: 600; font-size: 11px; line-height: 1; padding: 5px 7px; border-radius: 3px; white-space: nowrap; }
    select.slug { appearance: none; padding-right: 20px; background: var(--mark) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 8 5'%3E%3Cpath d='M.5.5 4 4 7.5.5' fill='none' stroke='%2317150a' stroke-width='1.2'/%3E%3C/svg%3E") no-repeat right 7px center / 8px; }
    select.slug option { background: var(--paper); color: var(--ink); }
    .open { position: relative; display: block; margin-left: auto; padding: 10px 14px; font-size: 13px; line-height: 1; color: var(--ink); background: var(--paper); border: 1px solid var(--line); border-radius: 6px; }
    .open::after { content: ""; position: absolute; inset: -8px; }
    .open:hover { background: var(--lift); }
    .panel { display: flex; flex-direction: column; width: min(400px, calc(100vw - 32px)); max-height: min(560px, calc(100dvh - 32px)); color: var(--ink); background: var(--paper); border: 1px solid var(--line); border-radius: 8px; box-shadow: 0 6px 24px #0006; overflow: hidden; }
    :host([inline]) .panel { width: 100%; height: 100%; max-height: none; border: 0; border-radius: 0; box-shadow: none; }
    :host([inline]) .close, :host([inline]) .open { display: none; }
    :host([inline]) .log { flex: 1; }
    header { display: flex; align-items: center; justify-content: space-between; padding-left: 12px; min-height: 44px; }
    .close { width: 44px; height: 44px; font-size: 16px; color: var(--soft); }
    .close:hover { color: var(--ink); }
    .log { flex: 0 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 4px 14px 14px; font-size: 13.5px; line-height: 1.55; scrollbar-width: thin; scrollbar-color: var(--line) transparent; }
    .log > * + * { margin-top: 12px; }
    .you { color: var(--soft); white-space: pre-wrap; overflow-wrap: anywhere; }
    .answer { overflow-wrap: anywhere; }
    .answer > :first-child { margin-top: 0; } .answer > :last-child { margin-bottom: 0; }
    .answer p, .answer ul, .answer ol { margin: 0 0 9px; } .answer ul, .answer ol { padding-left: 18px; } .answer li + li { margin-top: 6px; }
    .answer strong { font-weight: 600; color: #fff; }
    .cite { display: inline-block; min-width: 20px; margin: 0 1px; padding: 2px 5px; font-size: 11px; line-height: 1.2; font-weight: 600; text-align: center; text-decoration: none; color: var(--mark); border: 1px solid #6b5f2b; border-radius: 3px; vertical-align: 1px; }
    .cite:hover, .cite.on { background: var(--mark); color: var(--on-mark); border-color: var(--mark); }
    .cost { font-size: 11px; line-height: 1.5; color: var(--soft); border-top: 1px solid var(--line); padding-top: 8px; }
    .wait { color: var(--soft); white-space: nowrap; }
    .wait::after { content: "..."; animation: dots 1.6s step-end infinite; display: inline-block; }
    @keyframes dots { 0% { clip-path: inset(0 100% 0 0); } 25% { clip-path: inset(0 66.67% 0 0); } 50% { clip-path: inset(0 33.33% 0 0); } 75%, 100% { clip-path: inset(0); } }
    form { display: flex; align-items: flex-end; border-top: 1px solid var(--line); }
    form:focus-within { border-color: var(--mark); }
    textarea { flex: 1; min-width: 0; min-height: 46px; max-height: 130px; resize: none; field-sizing: content; padding: 13px 14px; font-size: 13.5px; line-height: 20px; color: var(--ink); background: none; border: 0; caret-color: var(--mark); }
    textarea:focus-visible { outline: none; } textarea::placeholder { color: var(--soft); opacity: 1; }
    @media (pointer: coarse) { textarea { font-size: 16px; } }
    .send { min-height: 46px; padding: 0 14px; font-size: 13px; font-weight: 600; outline-offset: -3px !important; }
    .note { margin: 0; padding: 0 14px 12px; font-size: 11px; line-height: 1.45; color: var(--soft); }
    @media (prefers-reduced-motion: reduce) { .wait::after { animation: none; } }
    @media print { :host { display: none; } }`;
  const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
  const count = new Intl.NumberFormat(document.documentElement.lang);
  let titles = {};
  const guide = fetch("/guide.json").then((r) => r.json()).then((g) => { for (const p of g.pages) for (const s of p.sections) titles[s.id] = `${p.name}, ${s.title}`; }).catch(() => {});

  class Ask extends HTMLElement {
    #messages = []; #busy = null;
    async start(models) {
      await guide;
      const root = this.attachShadow({ mode: "open" }), sheet = new CSSStyleSheet();
      sheet.replaceSync(CSS);
      root.adoptedStyleSheets = [sheet];
      for (const weight of ["400", "600"]) document.fonts.add(new FontFace("JetBrains Mono Ask", `url(/ask/jbmono-nl-${weight}.woff2)`, { weight, display: "swap" }));
      this.opener = el("button", { className: "open", type: "button" }, T.open);
      const close = el("button", { className: "close", type: "button", textContent: "\u00d7", ariaLabel: T.close });
      this.model = models[0].id;
      let tag = el("span", { className: "slug", textContent: models[0].id });
      if (models.length > 1) {
        tag = el("select", { className: "slug", ariaLabel: T.model }, ...models.map((m) => el("option", { value: m.id, textContent: m.id })));
        tag.onchange = () => { this.model = tag.value; this.box.focus(); };
      }
      this.log = el("div", { className: "log", tabIndex: 0, role: "log", hidden: true });
      this.box = el("textarea", { rows: 1, maxLength: 1500, placeholder: T.hint, ariaLabel: T.you });
      this.sendButton = el("button", { className: "send", type: "submit", textContent: T.send });
      const form = el("form", {}, this.box, this.sendButton);
      this.note = el("p", { className: "note", textContent: T.note });
      this.panel = el("section", { className: "panel", hidden: !this.hasAttribute("inline"), role: "dialog", ariaLabel: "Ask" }, el("header", {}, tag, close), this.log, form, this.note);
      root.append(this.panel, this.opener);
      this.opener.onclick = () => this.toggle(true);
      close.onclick = () => this.toggle(false);
      form.onsubmit = (event) => { event.preventDefault(); if (this.#busy) this.#busy.abort(); else this.ask(this.box.value); };
      this.box.onkeydown = (event) => { if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); if (!this.#busy) this.ask(this.box.value); } };
      this.panel.addEventListener("keydown", (event) => { if (event.key === "Escape") this.toggle(false); });
      for (const type of ["keydown", "keyup", "keypress"]) this.addEventListener(type, (event) => event.stopPropagation());
    }
    toggle(open) {
      if (this.hasAttribute("inline")) return;
      this.panel.hidden = !open; this.opener.hidden = open;
      (open ? this.box : this.opener).focus({ preventScroll: true });
      if (open) this.log.scrollTop = this.log.scrollHeight;
    }
    // Text is never read as HTML. [[id]] becomes a small numbered link to that rule, if the rule exists.
    #inline(text, seen) {
      const out = []; let at = 0;
      for (const m of text.matchAll(/\*\*([^*\n]+)\*\*|\[\[([\w-]+)\]\]/g)) {
        out.push(text.slice(at, m.index));
        if (m[1]) out.push(el("strong", {}, ...this.#inline(m[1], seen)));
        else if (titles[m[2]]) {
          if (!seen.includes(m[2])) seen.push(m[2]);
          const link = el("a", { className: "cite", href: `${this.hasAttribute("inline") ? "/" : ""}#${m[2]}`, textContent: seen.indexOf(m[2]) + 1, title: titles[m[2]], ariaLabel: T.rule + titles[m[2]] });
          link.onclick = (event) => {
            for (const other of this.shadowRoot.querySelectorAll(".cite.on")) other.classList.remove("on");
            link.classList.add("on");
            if (this.hasAttribute("inline")) return;
            event.preventDefault();
            if (innerWidth < 700) this.toggle(false); // on a phone the rule needs the screen
            if (location.hash === `#${m[2]}`) history.replaceState(null, "", location.pathname);
            location.hash = m[2];
          };
          out.push(link);
        }
        at = m.index + m[0].length;
      }
      out.push(text.slice(at));
      return out;
    }
    #render(text, into) {
      const nodes = [], seen = []; let list = null;
      for (const line of text.replace(/\[\[[^\]]*$|\[$/, "").split("\n")) {
        const item = line.match(/^\s*(?:([-*\u2022])|\d+[.)])\s+(.*)/);
        if (item) {
          const tag = item[1] ? "ul" : "ol";
          if (list?.localName !== tag) nodes.push((list = el(tag)));
          list.append(el("li", {}, ...this.#inline(item[2], seen)));
        } else if (line.trim()) { list = null; nodes.push(el("p", {}, ...this.#inline(line.replace(/^#{1,6}\s+/, ""), seen))); }
      }
      into.replaceChildren(...nodes);
    }
    #cost(e) {
      const seconds = (e.ms / 1000).toLocaleString(document.documentElement.lang, { maximumFractionDigits: 1 });
      const price = e.credits === undefined ? T.free : `${(e.month * 100).toLocaleString(document.documentElement.lang, { maximumSignificantDigits: 2 })}% ${T.month}`;
      return el("div", { className: "cost", textContent: `${count.format(e.input)} tokens ${T.read}, ${count.format(e.output)} ${T.wrote} \u00b7 ${seconds} s \u00b7 ${price}` });
    }
    async ask(question) {
      question = question.trim();
      if (!question || this.#busy) return;
      this.note.hidden = true; this.log.hidden = false; this.box.value = ""; this.box.focus();
      const answer = el("div", { className: "answer" }, el("span", { className: "wait", textContent: T.reading })), you = el("div", { className: "you", textContent: question });
      this.log.append(you, answer);
      this.log.scrollTop = this.log.scrollHeight;
      this.#messages.push({ role: "user", content: question });
      const control = (this.#busy = new AbortController());
      this.sendButton.textContent = T.stop;
      let text = "", problem = "", end = null;
      try {
        const reply = await fetch("/api/ask", { method: "POST", signal: control.signal, headers: { "Content-Type": "application/json", "X-Ask-Code": code }, body: JSON.stringify({ model: this.model, messages: this.#messages.slice(-10) }) });
        if (!reply.ok) throw new Error((await reply.json().catch(() => ({}))).error);
        const reader = reply.body.pipeThrough(new TextDecoderStream()).getReader();
        for (let rest = ""; ;) {
          const { done, value } = await reader.read();
          if (done) break;
          const lines = (rest + value).split("\n");
          rest = lines.pop();
          for (const line of lines.filter((l) => l.startsWith("data:"))) {
            const event = JSON.parse(line.slice(5));
            if (event.error) problem = event.error;
            if (event.thinking && !text) answer.firstChild.textContent = T.thinking;
            if (event.text) { this.#render((text += event.text), answer); this.log.scrollTop = Math.min(this.log.scrollHeight, you.offsetTop - this.log.offsetTop - 4); }
            if (event.done) end = event;
          }
        }
        if (!text && !problem) problem = T.none;
      } catch (error) { problem = control.signal.aborted ? T.stopped : error instanceof TypeError ? T.net : error.message || T.none; }
      if (!text) answer.replaceChildren();
      if (problem) answer.append(el("p", { textContent: problem }));
      if (text) { this.#messages.push({ role: "assistant", content: text }); if (end?.input) this.log.append(this.#cost(end)); }
      else this.#messages.pop();
      this.#busy = null;
      this.sendButton.textContent = T.send;
      this.dispatchEvent(new CustomEvent("answered", { detail: { text, problem, end } }));
    }
  }
  customElements.define("site-ask", Ask);
  const begin = async () => {
    const reply = await fetch("/api/ask", { headers: { "X-Ask-Code": code } }).catch(() => null);
    const models = reply?.ok ? (await reply.json()).models : [];
    if (!models.length) return;
    const here = document.querySelector("site-ask") ?? document.body.appendChild(document.createElement("site-ask"));
    here.start(models);
  };
  if (document.readyState === "complete") begin(); else addEventListener("load", begin, { once: true });
})();
