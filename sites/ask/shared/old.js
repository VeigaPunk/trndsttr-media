// The old way: a menu chatbot with fixed answers that ends with a person who is not there. It is a recreation, not a real product.
(() => {
  const script = window.OLD_BOT, log = document.querySelector("#old-log"), form = document.querySelector("#old-form"), box = form.querySelector("input");
  let at = "start", misses = 0;
  const add = (who, text) => { const line = document.createElement("div"); line.className = `msg ${who}`; line.textContent = text; log.append(line); log.scrollTop = log.scrollHeight; };
  const say = (step) => {
    const wait = document.createElement("div"); wait.className = "msg bot typing"; wait.innerHTML = "<i></i><i></i><i></i>"; log.append(wait); log.scrollTop = log.scrollHeight;
    setTimeout(() => {
      wait.remove();
      for (const text of step.say) add("bot", text);
      const old = log.querySelector(".options:last-of-type"); old?.classList.add("used");
      if (step.options) {
        const row = document.createElement("div"); row.className = "options";
        for (const [label, next] of step.options) { const b = document.createElement("button"); b.type = "button"; b.textContent = label; b.onclick = () => { add("me", label); go(next); }; row.append(b); }
        log.append(row);
      }
      log.scrollTop = log.scrollHeight;
    }, 900);
  };
  const go = (name) => { at = name; for (const o of log.querySelectorAll(".options")) o.remove(); say(script[name]); };
  form.onsubmit = (event) => {
    event.preventDefault();
    const text = box.value.trim(); if (!text) return;
    box.value = ""; add("me", text);
    const step = script[at], pick = step.options?.[Number(text) - 1];
    if (pick) { misses = 0; return go(pick[1]); }
    if (at === "agent") return say(script.queue);
    for (const o of log.querySelectorAll(".options")) o.remove();
    go(++misses > 1 ? "agent" : "miss");
  };
  go("start");
})();
