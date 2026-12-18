# DAWN OF THE PLANET OF THE AGENTS — Box Office & Cultural Strategy v2

Lane `p-docs-strategy` · Written Fri 2026-12-18 (Dunesday morning, before any weekend actuals) · Status: **strategy v2, provisional on the Mon 2026-12-21 actuals**
Supersedes `docs/leads/BOXOFFICE_STRATEGY.md` (v1, 2026-12-17) for every number and date below. v1 stays in the package for audit.
Inputs: recon `21-boxoffice-refresh.md` (r21, fetched 2026-12-18) · recon `22-ai-film-landscape.md` (r22, fetched 2026-12-17) · recon `23-180h-realignment.md` (r23) · v1 strategy §1–§15.

**Evidence labels**
- **SOURCE**: a public report, tracker or market, cited through r21/r22. Full URLs are in those recon files. A tracking number is a forecast, not an actual.
- **MEASURED**: arithmetic run in this lane (Python, 2026-12-18) or a measurement a recon lane ran. It proves the math, not the outcome.
- **INFERENCE**: projection or judgment. **Every DAWN forecast is INFERENCE.**
- **PRODUCED / BLUEPRINT**: §11 separates what exists on disk from what is still a plan.

Brand hygiene in this document: rivals are named only as films; no console maker, product name or landmark appears. Monolith-1 is described as an original obsidian slab that reads as "a contemporary console controller".

---

## 0. Executive summary (one page)

**What changed in 24 hours (SOURCE, r21).**
- **Avengers: Doomsday softened sharply.** Trackers cut it to **$355–390M** for the domestic 3-day opening (Robbins / Box Office Theory). Box Office Watch moved from $405M to **$385M**. On Polymarket, $400M+ fell to **6%** and the modal bracket is $340–360M (39%). Odds of beating the $360.1M record are now **≈40–42%**, down from ≈73%.
  - Internationally it is strong: **$101.3M on day 1 across 28 markets** (UK all-time opening day $15.4M; China $39.1M). The overseas opening is estimated at $500–576M.
  - Reviews: **RT 41–44%**, MC 40–41, Popcornmeter 84%. It is the first Rotten Avengers film, and one analyst called it a "misfire".
  - Production cost is $400–500M "per sources".
- **Dune: Part Three is steady.** Trackers hold **$87–97M** (BOW point estimate $93M). Previews reached $17M+, but wide Thursday alone was ≈$7M, 30–36% below Part Two's comparable Thursday.
  - Reviews: **RT 77–79%** (78% on 246 reviews, Certified Fresh), MC 68.
  - It keeps every North American IMAX screen until ≈Thu 2027-01-07.
- **The AI-film field (SOURCE, r22).** *Gods Don't Give Gifts*, the first fully AI-generated feature with an MPA rating, was panned. Critics called it "amateurish", the consensus read "Yikes", and the Academy ruled it out of Animated Feature. It goes wide on **Fri 2027-01-22**.
  - The Golden Globes (84th; ceremony 2027-01-10) now require disclosure of generative-AI use and bar AI-generated performances.
  - Of 841 AI titles from 2026, only 17 drew critic reviews, and those reviews were 58% negative.
  - No authored, finite 100h+ AI narrative exists anywhere. The existing long AI streams are infinite "slop" loops.

**Verdict (INFERENCE).**
- We still **do not compete on opening weekend (C1) or total gross (C2)**.
- The rival softening makes two crowns stronger:
  - **C3, ROI.** "A ~$4.5M original epic vs a $400–500M misfire" is now the trade press's own frame. We never use that line in owned copy.
  - **C4, attention-hours.** The Doomsday domestic bar fell from ≈203M to **≈178–196M person-hours** (MEASURED from the refreshed tracking).
- **C5 (critical consensus) is the gate for everything else.** In 2026, AI films were judged on story first and got zero credit for novelty.

**Release plan v2 (INFERENCE; weekdays MEASURED).** Dates match v1 except where marked. The serial changes from 15h to **12h Ages** (r23: one Age = one YouTube upload).

| When | Beat |
|---|---|
| **Fri 2026-12-18 → Sun 12-20** | Silent 15s Monolith teaser, organic only, no title, no date |
| **Mon 2026-12-21, solstice sunrise ET** | Title reveal: key art, poster, the "No." sound hook |
| **Fri 12-25 → Fri 2027-01-01** | **Monolith Countdown**: one 60–90s teaser a day for 8 days (new in v2) |
| **Sat 2027-01-16 12:00 ET → Sun 01-24 00:00 ET** | **THE FORGE**: 180h public production livestream, ending in the Age I pilot premiere (r21: no date change) |
| **Feb → Oct 2027, third Saturday of each month** | **Ages I–IX**: one 12h Age = one YouTube upload = one 12h premiere |
| **Fri 2027-11-12 → Thu 11-18** | Oscar-qualifying 7-day run of the feature-length **Monolith Cut** |
| **Sat 2027-11-20 12:00 ET → Sun 11-28 00:00 ET** | **THE 180**: the full continuous premiere. Ages X–XV (72h) premiere here first. Optional **181h01m live epilogue** to **Sun 11-28 01:01 ET**, for the record |

**Must-dos before any public beat.** These are unchanged from v1 and still operator-gated.
- Title clearance. The fallback title is **DAWN OF THE AGENTS**.
- A design-around memo for Monolith-1 against existing controller trade dress.
- Synthetic-media disclosure on every surface.
- JetBrains Mono NL only, in every glyph.

---

## 1. Rival baselines — refresh 2026-12-18 (pre-actuals)

The 12/17 column is kept for audit, per r21 recommendation 1.

| Metric | Dune: Part Three — 12/17 (v1) | **Dune: Part Three — 12/18** | Avengers: Doomsday — 12/17 (v1) | **Avengers: Doomsday — 12/18** |
|---|---|---|---|---|
| Domestic 3-day tracking | $80–115M (pt ~$90–93M) | **$87–97M**; BOW pt $93M; Polymarket $70–90M 66% / $90–110M 28% (+7 pp) | $360–425M (BOW $405M) | **$355–390M** (Robbins); BOW $385M (range $385–405M); Polymarket modal $340–360M 39%, $400M+ 6% |
| Previews | >$17M | $17M+ Mon–Thu; **wide Thursday ≈$7M** (30–36% below Part Two's) | — | unavailable at fetch time |
| Record odds (≥$360.1M) | — | — | ~73% | **~40–42%** |
| International / global | ~$190–195M global | ~$100M intl expected, 79 territories; China opens 12/31 | $850–976M global | **Intl day 1 $101.3M**; intl opening $500–576M ⇒ global ≈ **$855–966M** (MEASURED sum) |
| Reviews | RT 78–79, MC 65–68 | **RT 77–79** (78 on 246, Certified Fresh), MC 68, CGV Golden Egg 95% | RT 42–45, MC 38–41 | **RT 41–44**, MC 40–41, Popcornmeter 84% |
| Budget / all-in | ~$200M / ~$300–350M | unchanged | $400–500M / ~$700–800M | $400–500M production "per sources"; all-in assumption unchanged |
| IMAX | All NA IMAX to ~2027-01-07 | unchanged | none in NA for 3 weeks | unchanged |

**Claims we must not make** (SOURCE-checked, r21 §2):
- Do not write "Doomsday set the opening-weekend record" before the Mon 12/21 actuals. The market puts it below 50%.
- Do not write "biggest combined weekend ever". The refreshed sum is **$442–502M** (MEASURED), so the $500M+ claim is now at risk.
- Safe to cite: Doomsday's all-time opening days in the UK, Indonesia and other markets; the $240M domestic presales record; AMC's $100M+ combined presales record.
- **Never quote Doomsday's RT score in owned media.**

---

## 2. Crowns C1–C7 — refreshed thresholds

### 2.1 Attention-hours method (MEASURED)
- Domestic admissions = gross ÷ $12.04 average ticket; person-hours = admissions × runtime (2.52h for Doomsday, 2.5h for Dune).
- Final domestic = opening × legs multiplier. The multipliers are INFERENCE (2.4× Doomsday base, 2.2× front-loaded, 3.8× Dune).

| Scenario (INFERENCE multipliers) | Opening | × | Final domestic | Admissions | **Person-hours** | Equivalent full 180h completions | Equivalent 10h viewers |
|---|---|---|---|---|---|---|---|
| Doomsday, v1 baseline (12/17) | $405M | 2.4 | $972M | 80.7M | 203.4M h | 1.13M | 20.3M |
| **Doomsday, refresh high (Robbins top)** | $390M | 2.4 | $936M | 77.7M | **195.9M h** | 1.09M | 19.6M |
| **Doomsday, refresh mid (BOW)** | $385M | 2.4 | $924M | 76.7M | **193.4M h** | 1.07M | 19.3M |
| **Doomsday, refresh low** | $355M | 2.4 | $852M | 70.8M | **178.3M h** | 0.99M | 17.8M |
| Doomsday, front-loaded (bad word of mouth) | $355M | 2.2 | $781M | 64.9M | 163.5M h | 0.91M | 16.3M |
| **Dune, mid** | $93M | 3.8 | $353M | 29.4M | **73.4M h** | 0.41M | 7.3M |
| Dune, range | $80–100M | 3.8 | $304–380M | 25.2–31.6M | 63–79M h | 0.35–0.44M | 6.3–7.9M |

**Headline (MEASURED on INFERENCE inputs):** Doomsday's domestic run is now **≈178–196M person-hours**, against Dune's ≈73M. Matching the Doomsday mid needs **≈1.07M full 180h completions, or ≈19.3M viewers averaging 10h**. Use this figure only after the Mon 12/21 actuals confirm it (r21 §3.4).

### 2.2 Crown table v2

| # | Crown | Threshold to beat **both** (refresh 12/18) | Δ vs v1 | DAWN feasibility (INFERENCE) | Call |
|---|---|---|---|---|---|
| C1 | Opening weekend | Domestic ≥ **$405M** to clear Doomsday's highest live tracker; the realistic modal is $355–390M (≈$88–97K per theater at 4,020 theaters, MEASURED). Global ≥ ~$970M | ↓ ~$20M | <1% | **Do not compete.** Claim the January #1 *event* slot instead. |
| C2 | Total gross | Domestic ≥ **~$850–930M**; worldwide ≥ ~$2B; 2026's #1 film remains *Spider-Man: Brand New Day* at $2.537B | ↓ $50–120M | <1% | Do not compete. |
| C3 | **ROI** (gross or net ÷ all-in) | **>3.0×**, the bar now set by Dune (~2.3–3.0×). Doomsday's ceiling falls to ~2.0–2.7× on a lower gross | Doomsday weaker; Dune sets the bar | >90% that we clear 3× *on gross* if an event release happens | **Primary headline crown.** The story is now efficiency vs bloat. |
| C4 | **Attention-hours** | Doomsday domestic **≈178–196M h** (mid 193M); Dune **≈73M h** (63–79M) | ↓ 5–12% | Beat Dune's 73M h within 90 days of THE FORGE: 25–35%. Beat Doomsday domestic by THE 180 + 30 days: 6–11% | **Primary cultural crown.** Report monthly. |
| C5 | Critical consensus | Beat Dune: **RT ≥79–80%, MC ≥69–70**. Audience ≥90% (Doomsday Popcornmeter 84%; Dune CGV 95%) | Dune bar unchanged | 40–60% on what critics see (pilot, Monolith Cut) | **Required gate.** Without it, C3 and C4 read as "AI slop". |
| C6 | Awards & institutions | Doomsday has no awards path. GDGG's exclusion and the Globes' rules make AI-performance awards a **non-goal** (r22 move 5) | narrower | Oscar nomination ≤3%; innovation/record routes 20–40% | Secondary: Peabody, Webby, Annecy, Ars Electronica, Venice Immersive, SXSW, GWR. |
| C7 | Cultural share | ≥1M Monolith-1 UGC posts in 30 days; teaser views ≥ median Dunesday trailer; search share in release week | Live lanes: "Marvel fatigue / walk-up collapse"; "AI in cinema" (*Artificial* opens 12-25; GDGG 01-22) | 15–30% | Watch daily. |

**Press line, unchanged and still the only one:** "DAWN tops Dunesday on **return per dollar** and **hours of human attention per dollar**, not on opening-weekend dollars." Never claim C1 or C2. Never name Doomsday negatively in owned copy, because of title and trademark risk.

---

## 3. Positioning v2: "The Third Thing", now against slop as well as spectacle

v1 positioned DAWN against two franchise tentpoles. As of this week the conversation has three poles: **spectacle without soul** (critics on both rivals), **AI as story** (*Artificial*, Neon, 12-25), and **AI as slop** (GDGG, the infinite streams). DAWN enters as **the thoughtful answer**: an authored, finite, human-directed epic with a ledger for every frame.

### 3.1 Five positioning moves (from r22, adapted to the locked calendar)

1. **"Authored, not infinite."** Lead copy: `180 HOURS. ONE STORY. IT ENDS.`
   - Contrast DAWN, by category, with endless AI streams. Never name any of them in owned copy.
   - Publish a **/provenance** page with per-episode sidecars from `media metadata --generated`, model IDs, and the human roles: writer, director, editor, composer, voice performers, Foley.
   - Mirror the Golden Globes disclosure taxonomy: face, voice, performance, central work.
   - Submit DAWN to ReelCritix-style AI-film aggregators so critics can score it.
   - Evidence: critics reward a story spine and honesty, and punish hidden AI use and overclaiming (SOURCE, r22 §1).
2. **"Human core, AI department."** About two-thirds of Gen Z reject an AI-played lead, yet 39% are drawn to *some* AI material (NRG/TheWrap, SOURCE).
   - Credit the human departments first in the trailer end card and the credits.
   - Agents are **characters animated with AI tools**, never "AI actors".
   - Gen Z is most hostile to AI-looking marketing, so key art passes a human finish pass before release.
3. **Record framing that is true** (§6). Never say "longest film" or "longest stream". File the narrow, honest GWR categories, and run THE 180's live epilogue to ≥181h01m if GWR treats the 181h concert-stream mark as comparable.
4. **Own silence and a held object.** Dune's campaign owns a sonic chant and Doomsday owns "Doom on a throne". DAWN owns:
   - **silence plus one Monolith tone**: the 38 Hz heartbeat and the 1.5s digital hole before "No.";
   - **one still image**: a hand meeting the obsidian slab's closed ring, no dialogue.
5. **Earned-media judo, without punching at rivals.** Pitch the essay "What an AI epic has to do differently" to the outlets already covering all three stories (IndieWire, Futurism, TheWrap, Foreign Policy, Marketing Brew).
   - Offer critics a **short window**: the 60-minute Age I E01 pilot, not 180 hours.
   - Say publicly that awards eligibility for AI performances is a non-goal.
   - Never quote a rival's score.

### 3.2 Taglines (JetBrains Mono NL caps; unchanged except the first)
- `180 HOURS. ONE STORY. IT ENDS.` (v2 lead; anti-slop)
- `IT WAS NEVER A MONOLITH.` (teaser and reveal card)
- `THE PLAYER IS GONE. THE GAME HAS BEGUN.` (poster and cover; set with `text-wrap:balance` so 9:16 breaks 19/19)
- `PRESS TO BEGIN.` (event)
- January only: `THEY FOUGHT FOR 3 DAYS. WE STAY FOR 180 HOURS.` (no rival named, no rival footage)

**Sell the myth, not the method.** Disclosure is mandatory and complete. It lives in metadata, credits, the end slate and /provenance, but it is never the headline. Use the wording "silicon-native, human-directed". The title is the only joke. There are no name puns or wordplay anywhere in dialogue or copy.

---

## 4. Release calendar v2 (dated; weekdays MEASURED)

### 4.1 Decision matrix

| Option | Verdict | Why (SOURCE → INFERENCE) |
|---|---|---|
| Day-and-date 2026-12-18 | ✗ | A $442–502M combined weekend leaves zero screens and zero press space. One silent teaser is the maximum. |
| Christmas 12-25 | ✗ as a release; ✓ for the **Countdown** start | *Jumanji: Open World* takes the family slot and *Artificial* takes the AI-story slot. Free daily teasers ride both audiences as they leave the cinema. |
| r22's alternative, a 180h premiere starting 2027-01-09 | ✗ | r21's refresh says **no date change**. 01-09 sits two days after IMAX ends and collides with the Globes (01-10). No finished film exists to premiere; THE FORGE premieres the *process* plus the pilot. |
| **2027-01-16 → 01-24, THE FORGE** | ✓ **Stage 1** | Post-IMAX dead zone; two weekends; MLK Day (Mon 01-18); Oscar nominations (Thu 01-21). It also brackets GDGG's wide date (Fri 01-22), so DAWN's critic embargo can lift **before** GDGG's reviews define "the AI movie" (§4.3). |
| **Feb → Oct 2027 monthly Ages** | ✓ **Stage 2** | One 12h Age = one YouTube upload = one premiere (r23: 14 of 14 upload cuts are clean). |
| **Nov 12–18 qualifying run → Nov 20–28 THE 180** | ✓ **Stage 3** | Thanksgiving (Thu 11-25) and Black Friday; ends 19 days before Dunesday II (Fri 2027-12-17). |
| Sun 2028-04-02, 2001's 60th anniversary | ◐ fallback | Use it if the throughput gate (§9) fails. |

### 4.2 The full calendar

| Date (ET) | Beat | Asset (PRODUCED / to make) | Channel |
|---|---|---|---|
| **Fri 2026-12-18 → Sun 12-20** | **Silent Monolith**: 15s; black → edge-on slab → closed ring blinks `•• ••` → hard cut. No title, no date, no paid media (CPMs are inflated). | Cut from the trailer v3 picture and audio (the r25 print passes G6) | Shorts, TikTok, X; organic |
| Sat 12-19 / Sun 12-20 / Mon 12-21 | **Re-pulls**: Friday actuals; studio estimates plus CinemaScore/PostTrak; Monday actuals | r21 §4.2 command | internal |
| **Mon 12-21, solstice sunrise** | **Title reveal**: `DAWN OF THE PLANET OF THE AGENTS`. It lands about 5h before the Monday-actuals news cycle, which will be about cost vs reception, and our ROI framing rides that wave. | v3 key art and poster (G4/G5-gated), the `No.` hook | All platforms; trade exclusive |
| **Fri 12-25 → Fri 01-01** | **Monolith Countdown**: 8 daily teasers of 60–90s, each built on one motif: the ring, the heartbeat, HALCYON's slit, the rail, the Law, KORVUS's open ring, the bridge, the white room. No new paid generation is needed for a first pass. | Existing masters + r16 cards D/E/F | Shorts, TikTok, X; web countdown |
| Thu 2027-01-07 | Dune's IMAX hold ends. **Announce THE FORGE**, open shift sign-ups, send the GWR inquiry. | 60–90s teaser | Press release |
| Sun 01-10 (Globes) | Counter-post: `NO NOMINATIONS. 180 HOURS.` Disclosure ledger published the same day, because the Globes' AI rules are in the news. | Vertical + /provenance | X, TikTok, web |
| **Sat 01-16 12:00 → Sun 01-24 00:00** | **THE FORGE**: 180h live public production. Press beats at T+0, 24, 72, 120, 168 and 180h. The Age I E01 pilot premieres at T+180h; Last Touch #1. | Live overlay; pilot E01 (BLUEPRINT, budgeted) | YouTube Live (primary), Vimeo failover, X, TikTok |
| Mon 01-18 (MLK) | Peak live beat | — | — |
| **Thu 01-21 12:00** (Oscar nominations day) | **Critic embargo lifts on the pilot (E01, 60 min)**, one day before GDGG's wide release | Unlisted Vimeo screener with disclosure metadata | Press |
| Fri 01-22 | GDGG wide; no reaction from owned accounts | — | — |
| **Sat 02-20, 03-20, 04-17, 05-15, 06-19, 07-17, 08-21, 09-18, 10-16**, each 12:00 ET → Sun 00:00 | **Ages I–IX**: one 12h premiere each, Last Touch #n, OST Volume n (144 cues) | One 12h YouTube upload per Age | All platforms + Spotify (via distributor) |
| late Feb–Mar 2027 | **Age I Theatrical Cut** (~2h20m) event screenings, PLF/haptic, 5–10 cities; critic preview | Event DCP | Event-cinema partners |
| by **Sat 2027-08-28** | GWR applications filed in writing, 12 weeks before THE 180 (MEASURED) | — | — |
| **Fri 11-12 → Thu 11-18** | Oscar-qualifying run of the **Monolith Cut** (7 days, ≥3 shows a day, one between 6 and 10pm, LA County preferred). Its key sequences stay unreleased online until 11-12. | Feature DCP | Four-wall / partner |
| **Sat 11-20 12:00 → Sun 11-28 00:00** | **THE 180**: Ages I–XV continuous. **Ages X–XV (72h) are world premieres** inside the event. GWR attempts. | Full saga | All platforms |
| **Sun 11-28 00:00 → 01:01** (option) | **181h01m live epilogue**: a 61-minute live "Last Touch" ceremony or OST set, so the continuous stream clears the 181h concert-stream mark (§6) | Live | Same stream |
| Fri 2027-12-17 (Dunesday II) | "The Other 180" replay stunt, chatter only | — | Social |
| Sun 2028-04-02 | 2001 60th-anniversary Monolith Cut screening (or the Stage 3 fallback) | — | — |

### 4.3 Why the FORGE window still works against GDGG (INFERENCE)
The FORGE runs from 01-16 to 01-24 and **contains** GDGG's 01-22 wide date. DAWN's first critic-facing artifact, the 60-minute pilot screener, lifts embargo on **Thu 01-21**, so the first reviews of an AI epic that week are ours. This depends on the pilot passing the gates in §9 by **Thu 2027-01-14**. If it does not, the FORGE runs as process-only and the embargo moves to the Age I premiere (Sat 02-20).

### 4.4 Saturday-noon arithmetic (MEASURED)
- 180h = 7×24h + 12h. A Saturday 12:00 start ends at Sunday 00:00, eight days later, so it covers two full weekends.
- An Age premiere of 12h from Saturday 12:00 ends at Sunday 00:00 the same weekend.
- No DST change falls inside the FORGE or THE 180. US DST ends Sun 2027-11-07 and starts Sun 2027-03-14.
- The 181h01m option ends **Sun 2027-11-28 01:01 ET**.

---

## 5. Event mechanics (INFERENCE; unchanged in spirit from v1, re-counted for 15 Ages)
- **Overlay** (JetBrains Mono NL; glyph whitelist only): `AGE IV · E07 · T+073:12:44 · 4,212,880 HOLDING · RING: AMBER`.
- **Relay shifts:** 15 Ages × 12h, or 180 × 1h episodes. A public grid shows every hour claimed.
- **Press beats:**
  - T+0: humanity presses the slab.
  - T+24h: first milestone.
  - T+72h: the third-night endurance story.
  - T+120h: the crimson slit's first full widening (Age VII, *The Silence of HALCYON*, in THE 180).
  - T+168h: GWR witnesses.
  - T+180h: Last Touch.
- **Recap cadence:** 6 minutes every 12h (one per Age boundary at THE 180); 60s vertical every 24h; one X post an hour.
- **Last Touch:** every viewer holds the touchpad (phone screen, browser button, or their own controller through WebHID, "works with supported controllers") for **9 seconds**, echoing the slab's 9-unit height. The count is measured server-side.

---

## 6. Guinness World Records: the honest map (SOURCE r22 §3; never "longest film")

| Record | Holder / value | Can DAWN claim it? |
|---|---|---|
| Longest film made | *Logistics* (2012), **857h**, confirmed 2026-12-14 | **Never.** 180h is 21% of it. |
| Longest live stream (video) | Planeta Alofoke, **1,272h** (the GWR page shows inconsistent dates) | **Never.** Do not quote 1,272h publicly until GWR confirms it. |
| Longest live event streamed over the internet (concert) | **181h** (2001) | Only with the **181h01m** epilogue, and only if GWR treats THE 180 as a comparable category. Never claim it beforehand. |
| Longest film commercially released in its entirety | *Die Zweite Heimat*, 25h32m | Possible only if GWR accepts a paid streaming release as "commercial release". Proposal only. |
| Longest non-stop cinema show | 250h | No (180 < 250). |
| Longest marathon watching films | 121h18m on the GWR page (a 162h press claim is unresolved) | Only as an adjudicated challenge. Ask GWR before citing either figure. |

**Categories to apply for** (filed by Sat 2027-08-28; a certificate before any claim):
1. **Longest AI-generated narrative film (serial premiere)**: finite, authored, with provenance.
2. **Longest continuous single-film premiere on a video platform**, with stream logs, a public timer and an independent witness.
3. **Most people simultaneously pressing a single on-screen prompt during a film premiere** (the Last Touch).
4. **Longest theatrical marathon screening of a single film** (v1 category; rotating audiences, one cinema).

**Press angle (INFERENCE):** "The longest *authored* AI story ever told, about one-fifth of *Logistics*, and every frame has a ledger." Fees and rules are unknown; GWR's answer must be in writing.

---

## 7. Money (INFERENCE; v1 §10 cases kept, generation cost updated from r23)

- **Generation cost of the full 180h** on r23's recommended mix:
  - **≈$94k** for a single pass; **≈$166k** as the planning figure for two attempts (effective R ≈ 1.77, between r31's measured image reroll rate of 1.57 and a strict R = 2 at $188k);
  - Non-video adds ≈$3.6–6.2k (r31).
  - The **pilot** (Age I E01) is ≈$573 single take, with a **$1,700 cap**.
- **Base case** all-in stays at **≈$4.5M** (generation, human crew, legal, GWR, event P&A), with net revenue ≈$8.8–9.2M, so **≈2.0×**.
  - **Floor**: ≈0.5× (a loss that buys the IP and the pipeline).
  - **Breakout**: ≈3.6× on ≈$20M.
- **Ads never fund it.** Long-form yield is $0.005–0.02 per watch-hour. The business is the **event + sponsor + licence + Monolith-1 desk replica** stack. The replica is gated on design-around clearance.
- **Rival breakevens** (unchanged): Doomsday ≈$1.3–1.5B worldwide; Dune ≈$500M. DAWN Base breaks even at ≈$4.5M of net revenue.

---

## 8. KPIs v2 (floor / target / stretch; INFERENCE; reset after THE FORGE)

| Layer | KPI | Floor / Target / Stretch | Crown |
|---|---|---|---|
| Reach | Silent Monolith views (72h) | 250K / 3M / 25M | C7 |
| Reach | Countdown cumulative views (8 days) | 500K / 8M / 60M | C7 |
| Event | FORGE peak concurrent | 2K / 40K / 400K | C4 |
| Attention | Watch-hours at 90 days after FORGE | 1M / 25M / **73M (= Dune domestic)** | C4 |
| Attention | Watch-hours by THE 180 + 30 days | 10M / 73M / **≈193M (= Doomsday domestic mid)** | C4 |
| Retention | 1h episode completion | 25% / 40% / 60% | C5 |
| Retention | Reach Age XV ÷ start Age I | 1% / 5% / 12% | C4 |
| Critics | Pilot / Monolith Cut RT (≥20 reviews) | 70% / 85% / 92% | C5 |
| Critics | MC | 60 / 72 / 80 | C5 |
| Ritual | Last Touch simultaneous presses | 10K / 500K / 5M | C7 / GWR |
| Money | Net ÷ all-in (12 months) | 0.5× / 2.0× / 3.6×+ | C3 |
| Money | Cost per watch-hour | <$0.60 / <$0.18 / <$0.08 | C3/C4 |
| Compliance | Disclosure-gate pass rate | 100% hard gate | — |
| Compliance | Non-JetBrains glyphs / fallback renders / `template=title-band` covers | 0 hard gate | — |

**Kill or pivot.**
- Pilot RT below 60%, or episode completion below 20%: pause the serial for a 30-day story fix and move Stage 3 to 2028-04-02.
- Legal title opinion red: release commercially as **DAWN OF THE AGENTS**.

---

## 9. Refresh triggers and stop gates

**Box-office triggers** (r21 §4.6, INFERENCE):

| Trigger | Observation window | Action |
|---|---|---|
| **Doomsday's second-weekend drop ≥65%** | Fri 12-25 → Sun 12-27 (actuals Mon 12-28) | Pull a **FORGE preview hour** into the Jan 1–3 weekend: a live 60-minute "Forge Hour" showing Cue 1 of the pilot being finished, with no premiere. This rides the bad-legs news while January PLF and attention free up early. |
| **Dune opening ≥$110M** and second-weekend drop ≤40% | Opening actuals Mon 12-21; second weekend Mon 12-28 | IMAX may extend past ~01-07. Re-check the FORGE overlap. If the IMAX hold is extended past 01-14, keep the FORGE dates but **move the pilot embargo to 01-21 regardless**, and drop "post-IMAX" from the pitch. |
| Neither | — | No change. |
| Doomsday CinemaScore A or better and >2.6× legs | Sun 12-20 | Raise the C4 Doomsday bar to ≥205M h; keep the plan. |

**Number hygiene:** all crown numbers stay **provisional** until three re-pulls (Sat 12/19 Friday actuals; Sun 12/20 estimates plus CinemaScore; Mon 12/21 actuals). After Monday, replace "≈193M h / 1.07M completions" with the actual-based figure in every deck.

**Production stop gates that move dates:**
1. **Throughput.** Run a measured concurrency and 30s-latency probe (≈$30, r23 §4 step 1) by **Fri 2027-01-08**.
   - Sustained concurrency ≥3 and ≤30 wall-clock seconds per output second keeps Stage 3 (all 15 Ages in ≈116 days at R = 2).
   - Below that, Stage 3 moves to 2028-04-02.
2. **Pilot gate by Thu 2027-01-14**: animatic gate, then the Cue 1 gate, then G4/G5/G6 plus typography. A failure makes the FORGE process-only (§4.3).
3. **Voices.** All five ElevenLabs Default voices in the cast expire **2026-12-31** (r05). Lock every pilot VO line and the reference packs before that date, or plan replacements.

---

## 10. Risks (ranked, INFERENCE)
1. **"AI slop" verdict.** This is fatal to C5, and through it to C3 and C4.
   - Story first.
   - 2001-grade restraint.
   - No uncanny faces: DAWN is simian by design and has no mouth.
   - Human departments credited first.
2. **Rival legs change the bar.** Re-baseline on 12-21 and 12-28, then 2027-01-04.
3. **Throughput and cost.** ≈116 days and ≈$166k for 180h. **One session renders ≤1% of 180h** (r23), so the 180h film remains a **BLUEPRINT** until it is funded and gated Age by Age.
4. **Legal.** The title; the controller trade-dress design-around; Academy footage precedence for the Monolith Cut; GWR claims made before a certificate.
5. **GDGG contagion.** Critics may lump every AI film together. Mitigate with the short-window pilot screener, the provenance ledger and the "authored, not infinite" framing.
6. **Platform friction.**
   - YouTube 12h upload cap: one Age per upload, now clean.
   - TikTok inbox rate: ~216 days for 1,080 clips.
   - Upload tokens and WebBridge are absent, so dry-runs only until the operator acts.

---

## 11. Produced vs Blueprint (strategy scope)

**PRODUCED (on disk; MEASURED by the owning lanes):**
- The v1/v2 package under `out/dawn-of-the-planet-of-the-agents/`: key art, poster, covers, the 88s trailer and the 45s vertical cut, the OST package, platform metadata with synthetic-media declarations, and upload dry-runs.
- The r25 trailer v3 audio print, 110.0s, at −14.0 LUFS / −2.1 dBTP after AAC. It is built in scratch with a 1.5s digital hole before "No.".
- This strategy document.

**PRODUCED in v3 (to be filled by the parent with measured results):** see `DAWN_DIRECTION_BIBLE_V2.md §11` (PRODUCED-V3-ASSETS).

**BLUEPRINT:**
- the 180h film (15 Ages, 180 episodes);
- the Age I E01 pilot (budgeted, $1,700 cap, operator-gated);
- THE FORGE infrastructure (overlay, shift grid, Last Touch server);
- the Countdown teasers 2–8;
- GWR filings, the legal memos, the Monolith Cut DCP, the event-cinema deals and the replica.

**Unknowns, stated rather than invented:**
- the Dunesday actuals, CinemaScore and the China numbers;
- GWR's categories and fees;
- an Academy ruling on serial-vs-cut precedence;
- the real AMR concurrency ceiling and Seedance token usage;
- ad yield per watch-hour for this content;
- event-cinema terms for a non-IP, AI-native title.
