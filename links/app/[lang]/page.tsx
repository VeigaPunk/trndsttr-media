import type { Metadata } from 'next';
import Image from 'next/image';
import { notFound } from 'next/navigation';
import { Finder } from '../../components/finder';
import { Icon } from '../../components/icons';
import { getApps } from '../../lib/apps';
import { COPY } from '../../lib/copy';
import { LANGS, REFERRAL, SITES, SOCIALS, type Lang } from '../../lib/links';

export const revalidate = 900;
type Props = { params: Promise<{ lang: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const lang = (await params).lang as Lang;
  const t = COPY[lang] ?? COPY.en;
  return {
    title: t.title, description: t.description,
    alternates: { canonical: `/${lang}`, languages: { en: '/en', 'pt-BR': '/pt', 'x-default': '/' } },
    openGraph: { title: t.title, description: t.description, images: [{ url: '/og.png', width: 1200, height: 630 }] },
    twitter: { card: 'summary_large_image' },
  };
}

export default async function Home({ params }: Props) {
  const lang = (await params).lang as Lang;
  if (!LANGS.includes(lang)) notFound();
  const t = COPY[lang];
  const apps = await getApps(lang);
  return (
    <main id="main" className="home">
      <div className="intro">
        <Image className="portrait" src="/veigapunk.jpg" alt="" width={72} height={72} priority />
        <h1>{t.h1} <em>{t.h1em}</em></h1>
        <p className="lede">{t.lede}</p>
        <ul className="socials" aria-label={t.follow}>
          {SOCIALS.map(({ id, name, url }) => (
            <li key={id}><a href={url} rel="me noopener" aria-label={name} title={name} data-track="follow" data-item={id}><Icon id={id} /></a></li>
          ))}
        </ul>
      </div>
      <Finder apps={apps} lang={lang} />
      <div className="after">
        <section>
          <h2>{t.sites}</h2>
          <ul className="sites">
            {SITES.map((site) => (
              <li key={site.url}><a href={site.url} data-track="site" data-item={site.name}><strong>{site.name}</strong><span>{site[lang]}</span></a></li>
            ))}
          </ul>
        </section>
        <section className="referral">
          <h2>{REFERRAL.name}</h2>
          <p>{t.referralText}</p>
          <a className="button quiet" href={REFERRAL.url} rel="sponsored nofollow noopener" data-track="referral" data-item="open-design">{t.open} {REFERRAL.name}</a>
          <small>{t.referral}</small>
        </section>
      </div>
    </main>
  );
}
