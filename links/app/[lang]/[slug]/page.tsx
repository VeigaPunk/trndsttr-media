import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Player } from '../../../components/player';
import { Share } from '../../../components/share';
import { getApps } from '../../../lib/apps';
import { COPY } from '../../../lib/copy';
import { GUIDES, LANGS, type Lang } from '../../../lib/links';

export const revalidate = 900;
type Props = { params: Promise<{ lang: string; slug: string }> };

export async function generateStaticParams({ params }: { params: { lang: string } }) {
  return (await getApps(params.lang as Lang)).map(({ slug }) => ({ slug }));
}

async function find(params: Props['params']) {
  const { lang, slug } = await params;
  if (!LANGS.includes(lang as Lang)) notFound();
  const app = (await getApps(lang as Lang)).find((entry) => entry.slug === slug);
  return app ? { app, lang: lang as Lang, t: COPY[lang as Lang] } : notFound();
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { app, lang } = await find(params);
  const image = app.videos[0] ? `https://i.ytimg.com/vi/${app.videos[0].id}/hqdefault.jpg` : '/og.png';
  return {
    title: `${app.name} | VeigaPunk`, description: app.blurb,
    alternates: { canonical: `/${lang}/${app.slug}`, languages: { en: `/en/${app.slug}`, 'pt-BR': `/pt/${app.slug}`, 'x-default': `/${app.slug}` } },
    openGraph: { title: app.name, description: app.blurb, images: [image] },
    twitter: { card: 'summary_large_image' },
  };
}

export default async function AppPage({ params }: Props) {
  const { app, lang, t } = await find(params);
  const [video, ...others] = app.videos;
  return (
    <main id="main" className={`app ${video ? '' : 'bare'}`}>
      <Link className="back" href={`/${lang}`}>{t.back}</Link>
      {video && <Player video={video} label={t.watch} slug={app.slug} />}
      <div className="about">
        <h1>{app.icon && <img src={app.icon} alt="" width={48} height={48} />}{app.name}</h1>
        <p className="lede">{app.blurb}</p>
        <div className="actions installs">
          {app.android && <a className="button android" href={app.android.url} rel="nofollow" data-track="install-android" data-item={app.slug}>{t.install}</a>}
          {app.ios && <a className="button ios" href={app.ios.url} data-track="install-iphone" data-item={app.slug}>{t.iphone}</a>}
          {app.url && <a className="button" href={app.url} data-track="open" data-item={app.slug}>{t.open} {app.name}</a>}
          {app.extension && <a className="button quiet" href={app.extension} data-track="install-extension" data-item={app.slug}>{t.extension}</a>}
        </div>
        {app.android && !app.ios && <p className="only-ios">{t.androidOnly}</p>}
        {app.android && <p className="facts">{app.android.min}{app.ios && `, ${app.ios.min}`}. {t.size}: {app.android.mb} MB.</p>}
        <Share slug={app.slug} lang={lang} installs={!!app.android} />
        <ul className="help">
          {app.android && <li><a href={GUIDES.android[lang]} data-track="guide" data-item="android">{t.guideAndroid}</a></li>}
          {app.ios && <li><a href={GUIDES.ios[lang]} data-track="guide" data-item="iphone">{t.guideIos}</a></li>}
          {app.repo && <li><a href={app.repo}>{t.source}</a></li>}
        </ul>
        {others.length > 0 && (
          <section>
            <h2>{t.moreLike}</h2>
            <ul className="others">
              {others.slice(0, 5).map((other) => (
                <li key={other.id}><a href={`https://www.youtube.com/watch?v=${other.id}`} data-track="watch" data-item={app.slug}>{other.title}</a></li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </main>
  );
}
