Do not write or rehearse the page's code while you think: settle the layout, colours and type in a few lines, then write the document once, straight into the answer.

Build one complete web page: a single `index.html` with its CSS and JavaScript inside. No libraries, no build step, no external requests except the files named here. Return only the HTML document.

## How it must work
- On load, fetch `/guide.json` and draw the whole guide from it. Shape: `{pages:[{id,name,source?,updated?,sections:[{id,title,blocks:[{kind,text}]}]}]}`. `kind` is `p`, `li` or `row`; a `row` holds table cells joined by " | " (consecutive rows make one table, the first row is its header). Put consecutive `li` blocks in one list.
- Every section's element must have `id` equal to the section's id, and every page's element must have `id` equal to the page's id. Never rewrite, shorten or invent rule text. Set text with `textContent`, not `innerHTML`.
- Another script links to sections as `#section-id`. When the address changes to a section's id, show it: open whatever holds it, scroll it to the middle of the screen, and add the class `found` for 4 seconds (a clear highlight). Do the same for a `#id` present when the page loads, after the guide is drawn.
- The whole guide must be reachable by ordinary browsing: a list of topics, then the sections of the topic. Hold closed sections in the document (hidden), so an id is always found.
- Leave the bottom right corner free: a small "Ask" button sits there, 60 by 36 px, added by another script. Do not make a chat, a search box or a button for it. Do not write about AI on the page.
- Works from 360 px wide phones to 1920 px screens. No sideways scrolling. Tap targets of at least 44 px, visible keyboard focus, good contrast, `prefers-reduced-motion` respected, `lang` set.
- No emoji. No gradients on text. No row of three identical feature cards. No invented statistics, reviews, logos, names or contact details.

## The site
"Zion, plainly": an unofficial, reimagined trip guide to Zion National Park in Utah, in English. It reorganises the park's own published rules so a visitor can find the one that decides their day. Visitors are on a phone, tired, with a car, a dog or children waiting.

Look: a field guide printed on warm sandstone paper. Navajo sandstone cream, deep iron-oxide red, dark juniper green, near-black ink. A strong serif for headings (use system serifs such as "Iowan Old Style", Palatino, Georgia) and a plain sans for text. Large, quiet, confident; wide photographs; fine rules between entries, like a printed guide.

Order of the page: a full-width photo opening with the name and one plain sentence; "Before you go", four short questions a visitor really has, each a link to the section that answers it (`#large-vehicles-single-vehicle-size-limits` "Will my vehicle fit?", `#shuttle-zion-canyon-line-schedule` "When does the shuttle run?", `#pets-please-follow-the-rules-of-b-a-r-k` "Where can my dog go?", `#angels-landing-how-to-time-your-application` "How do I get an Angels Landing permit?"); then the whole guide by topic; then a footer.
Show each topic's `updated` date and a link to its `source` when present.
Footer text: "An unofficial guide. The rules are the National Park Service's own words, read on December 31, 2026. Check nps.gov/zion before you travel." and "Photos: NPS / Wil Marischen, NPS / Abi Farish, NPS / Ally O'Rullian, NPS."

Photos, all wide JPEGs you can crop with `object-fit`: `/img/canyon.jpg` (Zion Canyon, 2400x1060, for the opening), `/img/shuttle.jpg` (white electric shuttle below cliffs, 2000x1333), `/img/dogs.jpg` (dogs on the Pa'rus Trail, 1920x1601), `/img/lodge.jpg` (Zion Lodge in spring, 2000x667), `/img/camp.jpg` (campers under cottonwoods, 2000x615). Give each a real `alt`.
