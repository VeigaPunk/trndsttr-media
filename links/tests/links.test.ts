import assert from 'node:assert/strict';
import { test } from 'node:test';
import archive from '../data/videos.json' with { type: 'json' };
import { buildApps, type CatalogEntry } from '../lib/apps.ts';
import { mergeVideos, parseFeed, videosFor, type Video } from '../lib/videos.ts';

const entry = (id: string, name: string, group = 'apps'): CatalogEntry =>
  ({ id, name, group, blurb: `${name} in English`, repo: 'r', min: 'Android 8+', art: id, size: 5913969, date: '' });
const video = (id: string, title: string, published?: string): Video => ({ id, title, tall: true, published });

test('a feed entry becomes a video, with its title decoded', () => {
  const xml = '<feed><title>channel</title><entry><yt:videoId>-ooNEwouXqc</yt:videoId><title>Margin &amp; Mustard&#39;s &lt;b&gt;</title><published>2026-12-30T10:00:00+00:00</published></entry><entry><title>no id</title></entry></feed>';
  assert.deepEqual(parseFeed(xml, true), [{ id: '-ooNEwouXqc', title: "Margin & Mustard's <b>", tall: true, published: '2026-12-30T10:00:00+00:00' }]);
});

test('merging keeps one copy of each video, newest first, undated ones last', () => {
  const merged = mergeVideos([video('b', 'new title', '2026-12-31')], [video('z', 'old'), video('b', 'b'), video('a', 'a', '2026-12-30')]);
  assert.deepEqual(merged.map(({ id }) => id), ['b', 'a', 'z']);
  assert.equal(merged[0].title, 'new title');
});

test('a name matches whole and in its own case only', () => {
  const titles = ['Exa answers', 'Example of an exam', 'find, exa'].map((title, index) => video(String(index), title));
  assert.deepEqual(videosFor(['Exa'], [], titles, false).map(({ id }) => id), ['0']);
});

test('the visitor sees the video in their language, about this app alone', () => {
  const videos = [video('both', 'OPD Code + OPD Studio'), video('pt', 'Fiz um site no celular | OPD Code'), video('en', 'I built a site | OPD Code')];
  assert.equal(videosFor(['OPD Code'], ['OPD Studio'], videos, false)[0].id, 'en');
  assert.equal(videosFor(['OPD Code'], ['OPD Studio'], videos, true)[0].id, 'pt');
});

test('the builds of one app share a page', () => {
  const apps = buildApps([entry('search.apk', 'Search'), entry('search-fdroid.apk', 'Search, F-Droid build'), entry('search.ipa', 'Search', 'ios'),
    entry('search-extension.zip', 'Search', 'browser'), entry('new-game.apk', 'New Game', 'games')], [], 'pt');
  const search = apps.find(({ slug }) => slug === 'search')!;
  assert.equal(search.android?.url, 'https://veigapunk.dev/get/search.apk');
  assert.equal(search.ios?.url, 'https://veigapunk.dev/#search.ipa');
  assert.equal(search.extension, 'https://veigapunk.dev/#search-extension.zip');
  assert.match(search.blurb, /^Pergunte/);
  assert.ok(!apps.some(({ slug }) => slug.includes('fdroid')));
  const game = apps.find(({ slug }) => slug === 'new-game')!;
  assert.deepEqual([game.kind, game.blurb], ['game', 'New Game in English']);
});

test('saved videos are well formed and unique', () => {
  assert.equal(new Set(archive.map(({ id }) => id)).size, archive.length);
  for (const { id, title } of archive) assert.ok(/^[\w-]{11}$/.test(id) && title, id);
});
