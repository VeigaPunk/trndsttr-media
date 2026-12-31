# Link page

The page behind the "link in bio". People arrive from a short video, so it shows the videos: tap the one you saw and install that app. It follows xsnap.app's look.

- **It fills itself.** Apps come from `veigapunk.dev/catalog.json` and videos from the channel's YouTube feeds, checked again at most every 15 minutes. An app is paired with every video that has its name in the title. Nothing to edit when a release or a video goes out.
- **Every app has a short address**, such as `/minerva`, for a caption or a description.
- **The visitor's language and phone come first.** `/` and `/<app>` answer in Portuguese or English by the browser's language; `/pt` and `/en` force one. Android and iPhone each get their own button first.
- **It knows the browsers inside TikTok and Instagram**, which can block downloads, and offers a way out of them.
- **It counts what gets tapped** in Vercel Web Analytics, without cookies: `pick`, `watch`, `install-android`, `install-iphone`, `follow`, `site`, `referral` and others, each with the app or site as `item`.

## Change it

`lib/links.ts` holds what is written by hand: socials, sites, the referral, projects outside the catalog and the Portuguese lines for the apps. Words on the page are in `lib/copy.ts`. An app with no Portuguese line shows its English one.

```sh
npm ci
npm run dev
npm test && npm run typecheck && npm run build
npm run sync   # save the videos now in YouTube's feeds
```

YouTube's feeds list only the newest 15 Shorts and 15 long videos. `data/videos.json` keeps the older ones, so run `npm run sync` and commit it before 15 more of either go up. A video that is in neither only loses its picture: its app moves to the plain list.

## Deploy

The Vercel project `veigapunk-links` builds this folder. The fonts are JetBrains Mono under the [OFL](app/fonts/OFL.txt).
