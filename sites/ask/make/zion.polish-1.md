You are the design lead giving this page its polish pass. The page works; the pictures show how it looks now, wide and on a phone. Return the whole improved HTML document and nothing else.

Keep every behaviour exactly: drawing the guide from `/guide.json`, ids on every topic and section, opening and highlighting a section from its `#id` with the class `found`, no rewritten rules, no external requests. Keep the bottom right 90 by 60 px free. Do not add a chat, a search box or anything about AI.

What is weak now, and what I want:
1. The opening is a photo with a title under it on an empty strip. Make it a full-height opening: the photo fills the screen edge to edge, the name set very large over the darker lower part of the picture with a real scrim so it reads at WCAG AA, the sentence beside or under it. On a phone the name must still fill the width.
2. Headings fall back to Times. Load these two files with `@font-face`: `/font/national-park.woff2` (National Park, the open typeface drawn from the parks' routed wooden signs, weights 200 to 800) for headings and labels, and `/font/source-serif.woff2` (Source Serif 4, weights 200 to 900) for reading text.
3. "Before you go" is a plain list in a narrow column with half the page empty. Give the four questions weight: large type, one per row, the full width of the page, each with the two or three words that name its topic on the right (Large vehicles, Shuttle, Pets, Angels Landing).
4. The guide's topic list is sixteen equal rows. On wide screens make it two columns side by side: topics on the left staying in view, the chosen topic's sections on the right with its photo, its `updated` date and its source link. On a phone keep it as an accordion. The first topic is open to begin with on wide screens.
5. The highlight is a lemon box with a hard red outline. Make it a warm sandstone tint with a thick iron-red rule on the left, fading in.
6. Text on wide screens is too small. Rule text at least 18 px, line length 60 to 72 characters, tables that read like a printed timetable (tabular figures, fine rules, scroll inside their own box on a phone).
7. One moment of motion only: the opening photo settles from 1.06 to 1 scale in 1.2 s. Nothing else moves except opening and closing.
