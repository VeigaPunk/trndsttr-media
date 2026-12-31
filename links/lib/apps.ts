import archive from '../data/videos.json' with { type: 'json' };
import { PROJECTS, PT_BLURBS, type Lang } from './links.ts';
import { FEEDS, mergeVideos, parseFeed, videosFor, type Video } from './videos.ts';

export type CatalogEntry = {
  id: string; name: string; blurb: string; group: string; repo: string; min: string; art: string; size: number; date: string;
};
export type App = {
  slug: string; name: string; blurb: string; kind: 'app' | 'game' | 'site'; icon?: string; repo?: string; url?: string;
  android?: { url: string; min: string; mb: string }; ios?: { url: string; min: string }; extension?: string; videos: Video[];
};

const SITE = 'https://veigapunk.dev';
const HIDDEN = new Set(['search-fdroid']); // a second build of an app that is already listed

export function buildApps(catalog: CatalogEntry[], videos: Video[], lang: Lang): App[] {
  const apps = new Map<string, App>();
  for (const entry of catalog) {
    const [, base, type] = entry.id.match(/^([a-z0-9-]+)\.(apk|ipa|zip)$/) ?? [];
    const slug = base?.replace(/-extension$/, '');
    if (!slug || HIDDEN.has(slug)) continue;
    const app = apps.get(slug) ?? {
      slug, name: entry.name, blurb: (lang === 'pt' && PT_BLURBS[slug]) || entry.blurb, kind: 'app' as const,
      icon: `${SITE}/art/${entry.art}`, repo: entry.repo, videos: [],
    };
    if (entry.group === 'games') app.kind = 'game';
    if (type === 'apk') app.android = { url: `${SITE}/get/${entry.id}`, min: entry.min, mb: (entry.size / 1e6).toFixed(1) };
    if (type === 'ipa') app.ios = { url: `${SITE}/#${entry.id}`, min: entry.min };
    if (type === 'zip') app.extension = `${SITE}/#${entry.id}`;
    apps.set(slug, app);
  }
  for (const { slug, name, url, ...text } of PROJECTS) {
    if (!apps.has(slug)) apps.set(slug, { slug, name, blurb: text[lang], kind: 'site', url, videos: [] });
  }

  const all = [...apps.values()];
  const names = new Map(all.map((app) => [app.slug, [app.name, ...(app.slug === 'afv' ? ['afv'] : [])]]));
  for (const app of all) {
    const others = all.filter((other) => other !== app).flatMap((other) => names.get(other.slug)!);
    app.videos = videosFor(names.get(app.slug)!, others, videos, lang === 'pt');
  }
  // In the order of each app's newest video, so what was just posted is on top.
  const position = new Map(videos.map((video, index) => [video.id, index]));
  const newest = (app: App) => Math.min(Infinity, ...app.videos.map((video) => position.get(video.id)!));
  return all.sort((a, b) => {
    const [x, y] = [newest(a), newest(b)];
    return x === y ? a.name.localeCompare(b.name) : x - y;
  });
}

export async function fetchFeeds(init?: RequestInit): Promise<Video[]> {
  const feeds = await Promise.all(FEEDS.map(async ({ url, tall }) => {
    const response = await fetch(url, init);
    if (!response.ok) throw new Error(`YouTube feed answered ${response.status}`);
    return parseFeed(await response.text(), tall);
  }));
  return feeds.flat();
}

export async function getApps(lang: Lang): Promise<App[]> {
  const next = { revalidate: 900 };
  const [catalog, live] = await Promise.all([
    // A failure here fails the refresh, and visitors keep the last good page.
    fetch(`${SITE}/catalog.json`, { next }).then((response) => {
      if (!response.ok) throw new Error(`Catalog answered ${response.status}`);
      return response.json() as Promise<CatalogEntry[]>;
    }),
    // Without the feeds the page is still complete, only without the newest videos.
    fetchFeeds({ next } as RequestInit).catch((error) => { console.error(error); return [] as Video[]; }),
  ]);
  return buildApps(catalog, mergeVideos(live, archive as Video[]), lang);
}
