'use client';
import Image from 'next/image';
import { useEffect, useRef, useState } from 'react';
import type { Video } from '../lib/videos';

/** YouTube makes the large picture a little after a video goes up; until then the small one stands in. */
export function Thumb({ video, sizes, eager }: { video: Video; sizes: string; eager?: boolean }) {
  const [small, setSmall] = useState(false);
  const image = useRef<HTMLImageElement>(null);
  useEffect(() => {
    if (image.current?.complete && !image.current.naturalWidth && image.current.currentSrc) setSmall(true);
  }, []);
  const file = small ? 'hqdefault' : video.tall ? 'oardefault' : 'maxresdefault';
  return <Image ref={image} src={`https://i.ytimg.com/vi/${video.id}/${file}.jpg`} alt="" fill sizes={sizes}
    loading={eager ? 'eager' : 'lazy'} onError={() => setSmall(true)} />;
}
