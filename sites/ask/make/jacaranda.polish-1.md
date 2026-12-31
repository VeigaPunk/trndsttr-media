You are the design lead giving this page its polish pass. The page works; the pictures show how it looks now, wide and on a phone. Return the whole improved HTML document and nothing else. The page's words stay in Brazilian Portuguese.

Keep every behaviour exactly: drawing the rules from `/guide.json`, ids on every topic and section, opening and highlighting a section from its `#id` with the class `found`, no rewritten rules, no external requests. Keep the bottom right 90 by 60 px free. Do not add a chat, a search box or anything about AI.

What is weak now, and what I want:
1. The drawing is small and sits in a box. Replace the whole inline SVG with `<img src="/img/fachada.svg" alt="...">`, a wide scene (1600 by 900, building on the right, open lilac sky on the left third) that fills the first screen edge to edge with `object-fit: cover; object-position: 78% 100%`. Set the name very large over the open sky on the left, dark violet, always readable. On a phone the name is at the top and the scene fills the rest of the screen.
2. Headings fall back to Arial. Load these two files with `@font-face`: `/font/jost.woff2` (Jost, geometric, weights 100 to 900) for headings and labels, and `/font/albert-sans.woff2` (Albert Sans, weights 100 to 900) for text.
3. Every topic is a rounded card, and every rule is another rounded card inside it. Remove the cards: use type, space, fine lines and full bands of colour. "Dúvidas de hoje" becomes one deep violet band across the page with the four questions in large light type, separated by fine lines.
4. The rules are eleven equal rows. On wide screens make two columns: topics on the left staying in view, the chosen topic's rules on the right, all of that topic's rules readable at once without opening each one. On a phone keep an accordion by topic, and show all the topic's rules once it is open. The first topic is open to begin with on wide screens.
5. The numbers 01 to 11 and the "6 seções" counts add nothing. Remove them.
6. Rule text at least 18 px on wide screens, line length 60 to 72 characters, numbers easy to spot.
7. The highlight `found` is a pale violet tint with a thick violet rule on the left, fading in.
8. Motion: only the highlight and the opening and closing of topics.
