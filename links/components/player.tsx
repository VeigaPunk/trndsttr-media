'use client';
import { useState } from 'react';
import type { Video } from '../lib/videos';
import { Thumb } from './thumb';

/** The picture first; YouTube's player loads only when it is tapped. */
export function Player({ video, label, slug }: { video: Video; label: string; slug: string }) {
  const [playing, setPlaying] = useState(false);
  return (
    <div className={`player ${video.tall ? 'tall' : 'wide'}`}>
      {playing ? (
        <iframe src={`https://www.youtube-nocookie.com/embed/${video.id}?autoplay=1&playsinline=1&rel=0`} title={video.title}
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen referrerPolicy="strict-origin-when-cross-origin" />
      ) : (
        <a href={`https://www.youtube.com/watch?v=${video.id}`} data-track="watch" data-item={slug}
          onClick={(event) => { if (!event.metaKey && !event.ctrlKey) { event.preventDefault(); setPlaying(true); } }}>
          <Thumb video={video} eager sizes={video.tall ? '(width < 960px) 70vw, 380px' : '(width < 960px) 100vw, 680px'} />
          <span className="play"><svg viewBox="0 0 10 10" aria-hidden="true"><path d="M2 1l7 4-7 4z" /></svg>{label}</span>
        </a>
      )}
    </div>
  );
}
