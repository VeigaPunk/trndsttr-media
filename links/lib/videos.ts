export type Video = { id: string; title: string; tall: boolean; published?: string };

const CHANNEL = '2S26NyGB0b-ZAlAyscB5yg';
// YouTube's own feeds hold the newest 15 of each: UUSH lists Shorts, UULF lists long videos.
export const FEEDS = [
  { url: `https://www.youtube.com/feeds/videos.xml?playlist_id=UUSH${CHANNEL}`, tall: true },
  { url: `https://www.youtube.com/feeds/videos.xml?playlist_id=UULF${CHANNEL}`, tall: false },
];

const ENTITIES: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
const decode = (text: string) =>
  text.replace(/&(?:#(\d+)|#x([\da-f]+)|(\w+));/gi, (whole, dec, hex, name) =>
    dec ? String.fromCodePoint(+dec) : hex ? String.fromCodePoint(parseInt(hex, 16)) : (ENTITIES[name] ?? whole));

export function parseFeed(xml: string, tall: boolean): Video[] {
  return xml.split('<entry>').slice(1).flatMap((entry) => {
    const id = entry.match(/<yt:videoId>([\w-]{11})<\/yt:videoId>/)?.[1];
    const title = entry.match(/<title>([^<]*)<\/title>/)?.[1];
    const published = entry.match(/<published>([^<]*)<\/published>/)?.[1];
    return id && title ? [{ id, title: decode(title), tall, published }] : [];
  });
}

/** Newest first. Archive entries without a date keep their order after the dated ones. */
export function mergeVideos(live: Video[], archive: Video[]): Video[] {
  const byId = new Map(archive.map((video) => [video.id, video]));
  for (const video of live) byId.set(video.id, video);
  return [...byId.values()].sort((a, b) => (b.published ?? '').localeCompare(a.published ?? ''));
}

const PORTUGUESE = /[ãõç]|\b(fiz|como|celular|jogos?|só|sem|você|um|uma|para|grátis)\b/i;
export const isPortuguese = (video: Video) => PORTUGUESE.test(video.title);

const mentions = (title: string, name: string) =>
  new RegExp(`(?<![\\p{L}\\p{N}])${name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{N}])`, 'u').test(title);

/** The videos about one thing, best first: the visitor's language, then videos about nothing else, then newest. */
export function videosFor(names: string[], others: string[], videos: Video[], pt: boolean): Video[] {
  const rank = (video: Video) =>
    (isPortuguese(video) === pt ? 0 : 2) + (others.some((other) => mentions(video.title, other)) ? 1 : 0);
  return videos.filter((video) => names.some((name) => mentions(video.title, name))).sort((a, b) => rank(a) - rank(b));
}
