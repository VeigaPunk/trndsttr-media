// Saves the videos now in YouTube's feeds to data/videos.json, so they stay on the page after newer ones push them out.
import { readFile, writeFile } from 'node:fs/promises';
import { fetchFeeds } from '../lib/apps.ts';
import { mergeVideos, type Video } from '../lib/videos.ts';

const file = new URL('../data/videos.json', import.meta.url);
const before = JSON.parse(await readFile(file, 'utf8')) as Video[];
const after = mergeVideos(await fetchFeeds(), before);
await writeFile(file, `[\n${after.map((video) => `  ${JSON.stringify(video)}`).join(',\n')}\n]\n`);
console.log(`${after.length} videos saved, ${after.length - before.length} new`);
