'use client';
import { useEffect, useState } from 'react';
import { COPY } from '../lib/copy';
import type { Lang } from '../lib/links';

const IN_APP = /Instagram|FBAN|FBAV|Barcelona|musical_ly|Bytedance|TikTok|Twitter/i;

/** The short address, plus a way out of the browsers inside TikTok and Instagram, which can block downloads. */
export function Share({ slug, lang, installs }: { slug: string; lang: Lang; installs: boolean }) {
  const t = COPY[lang];
  const [label, setLabel] = useState(t.copy);
  const [inApp, setInApp] = useState<'android' | 'other' | null>(null);
  useEffect(() => {
    if (IN_APP.test(navigator.userAgent)) setInApp(/Android/i.test(navigator.userAgent) ? 'android' : 'other');
  }, []);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(`${location.origin}/${slug}`);
      setLabel(t.copied);
    } catch { setLabel(t.copyFailed); }
    setTimeout(() => setLabel(t.copy), 2500);
  };
  const leave = () => {
    location.href = `intent://${location.host}/${slug}#Intent;scheme=https;action=android.intent.action.VIEW;category=android.intent.category.BROWSABLE;end`;
  };
  const button = <button type="button" className="button quiet" onClick={copy} data-track="copy" data-item={slug}><span role="status">{label}</span></button>;
  if (!inApp || !installs) return button;
  return (
    <div className="inapp">
      <p>{t.inapp}</p>
      <div className="actions">
        {inApp === 'android' && <button type="button" className="button quiet" onClick={leave} data-track="leave-in-app" data-item={slug}>{t.openBrowser}</button>}
        {button}
      </div>
    </div>
  );
}
