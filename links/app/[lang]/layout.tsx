import type { Metadata, Viewport } from 'next';
import localFont from 'next/font/local';
import Link from 'next/link';
import type { ReactNode } from 'react';
import { Track } from '../../components/track';
import { COPY } from '../../lib/copy';
import { LANGS, type Lang } from '../../lib/links';
import '../globals.css';

const mono = localFont({
  src: [
    { path: '../fonts/jetbrains-mono-nl-regular.woff2', weight: '400', style: 'normal' },
    { path: '../fonts/jetbrains-mono-nl-medium.woff2', weight: '500', style: 'normal' },
    { path: '../fonts/jetbrains-mono-nl-bold.woff2', weight: '700', style: 'normal' },
    { path: '../fonts/jetbrains-mono-nl-italic.woff2', weight: '400', style: 'italic' },
  ],
  variable: '--mono', display: 'swap',
});

// Before the first paint, so the right install button never jumps into place.
const OS = `(()=>{const u=navigator.userAgent;document.documentElement.dataset.os=/android/i.test(u)?'android':/iP(hone|ad|od)/.test(u)||/Mac/.test(u)&&navigator.maxTouchPoints>1?'ios':'desktop'})()`;

const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;
export const metadata: Metadata = { metadataBase: new URL(host ? `https://${host}` : 'http://localhost:3000') };
export const viewport: Viewport = { themeColor: '#000000', colorScheme: 'dark' };
export const generateStaticParams = () => LANGS.map((lang) => ({ lang }));

export default async function Layout({ children, params }: { children: ReactNode; params: Promise<{ lang: string }> }) {
  const lang: Lang = (await params).lang === 'pt' ? 'pt' : 'en';
  const other = lang === 'pt' ? 'en' : 'pt';
  const t = COPY[lang];
  return (
    <html lang={lang === 'pt' ? 'pt-BR' : 'en'} className={mono.variable} suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: OS }} /></head>
      <body>
        <a className="skip" href="#main">{t.skip}</a>
        <header className="top">
          <Link className="mark" href={`/${lang}`}><b>veiga</b>punk<i aria-hidden="true" /></Link>
          <a className="lang" href={`/${other}`} hrefLang={other} lang={other}>{t.other}</a>
        </header>
        {children}
        <Track />
      </body>
    </html>
  );
}
