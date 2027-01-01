'use client';
import { track } from '@vercel/analytics';
import { Analytics } from '@vercel/analytics/next';
import { useEffect } from 'react';

/** Counts taps on anything marked data-track. No cookies, nothing about the person. */
export function Track() {
  useEffect(() => {
    const onClick = (event: MouseEvent) => {
      const target = (event.target as Element).closest<HTMLElement>('[data-track]');
      if (target) track(target.dataset.track!, { item: target.dataset.item ?? '' });
    };
    document.addEventListener('click', onClick, true);
    return () => document.removeEventListener('click', onClick, true);
  }, []);
  return <Analytics />;
}
