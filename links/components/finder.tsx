'use client';
import Link from 'next/link';
import { useState } from 'react';
import type { App } from '../lib/apps';
import { COPY } from '../lib/copy';
import type { Lang } from '../lib/links';
import { Thumb } from './thumb';

// Most visitors come from a vertical feed, so the upright picture is the one they know. It also fits two to a row.
const cover = (app: App) => app.videos.find((video) => video.tall) ?? app.videos[0];
const fold = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

export function Finder({ apps, lang }: { apps: App[]; lang: Lang }) {
  const t = COPY[lang];
  const [query, setQuery] = useState('');
  const [kind, setKind] = useState<'all' | 'app' | 'game'>('all');
  const words = fold(query).split(/\s+/).filter(Boolean);
  const shown = apps.filter((app) => {
    const text = fold(`${app.name} ${app.slug} ${app.blurb}`);
    return (kind === 'all' || (app.kind === 'game') === (kind === 'game')) && words.every((word) => text.includes(word));
  });
  const seen = shown.filter((app) => app.videos.length);
  const rest = shown.filter((app) => !app.videos.length);
  const platforms = (app: App) => (app.kind === 'site' ? t.platforms.web : app.ios ? t.platforms.both : t.platforms.android);

  return (
    <div className="finder" id="apps">
      <div className="tools">
        <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t.search}
          aria-label={t.search} autoComplete="off" autoCapitalize="off" spellCheck={false} enterKeyHint="search" />
        <div className="kinds" role="group" aria-label={t.kind}>
          {(['all', 'app', 'game'] as const).map((value) => (
            <button key={value} type="button" aria-pressed={kind === value} onClick={() => setKind(value)}>
              {{ all: t.all, app: t.apps, game: t.games }[value]}
            </button>
          ))}
        </div>
      </div>
      {seen.length > 0 && (
        <ul className="tiles">
          {seen.map((app, index) => (
            <li key={app.slug} className={cover(app).tall ? 'tall' : 'wide'}>
              <Link href={`/${lang}/${app.slug}`} prefetch={false} data-track="pick" data-item={app.slug}>
                <span className="frame">
                  <Thumb video={cover(app)} eager={index < 3}
                    sizes={cover(app).tall ? '(width < 960px) 50vw, 250px' : '(width < 960px) 100vw, 510px'} />
                </span>
                <strong>{app.name}</strong><span className="on">{platforms(app)}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {rest.length > 0 && (
        <section>
          <h2>{t.more}</h2>
          <ul className="rows">
            {rest.map((app) => (
              <li key={app.slug}>
                <Link href={`/${lang}/${app.slug}`} prefetch={false} data-track="pick" data-item={app.slug}>
                  {app.icon && <img src={app.icon} alt="" width={40} height={40} loading="lazy" />}
                  <span><strong>{app.name}</strong><span className="blurb">{app.blurb}</span></span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      <div role="status">
        {!shown.length && (
          <p className="none">{t.none} {t.noneFix} <a href="https://veigapunk.dev">veigapunk.dev</a>.{' '}
            <button type="button" className="link" onClick={() => { setQuery(''); setKind('all'); }}>{t.clear}</button></p>
        )}
      </div>
    </div>
  );
}
