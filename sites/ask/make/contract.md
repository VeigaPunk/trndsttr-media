Build one complete web page: a single `index.html` with its CSS and JavaScript inside. No libraries, no build step, no external requests except the files named here. Return only the HTML document.

## How it must work
- On load, fetch `/guide.json` and draw the whole guide from it. Shape: `{pages:[{id,name,source?,updated?,sections:[{id,title,blocks:[{kind,text}]}]}]}`. `kind` is `p`, `li` or `row`; a `row` holds table cells joined by " | " (consecutive rows make one table, the first row is its header). Put consecutive `li` blocks in one list.
- Every section's element must have `id` equal to the section's id, and every page's element must have `id` equal to the page's id. Never rewrite, shorten or invent rule text. Set text with `textContent`, not `innerHTML`.
- Another script links to sections as `#section-id`. When the address changes to a section's id, show it: open whatever holds it, scroll it to the middle of the screen, and add the class `found` for 4 seconds (a clear highlight). Do the same for a `#id` present when the page loads, after the guide is drawn.
- The whole guide must be reachable by ordinary browsing: a list of topics, then the sections of the topic. Hold closed sections in the document (hidden), so an id is always found.
- Leave the bottom right corner free: a small "Ask" button sits there, 60 by 36 px, added by another script. Do not make a chat, a search box or a button for it. Do not write about AI on the page.
- Works from 360 px wide phones to 1920 px screens. No sideways scrolling. Tap targets of at least 44 px, visible keyboard focus, good contrast, `prefers-reduced-motion` respected, `lang` set.
- No emoji. No gradients on text. No row of three identical feature cards. No invented statistics, reviews, logos, names or contact details.
