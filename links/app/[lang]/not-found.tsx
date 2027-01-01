import Link from 'next/link';

// The language is not known here, so this page speaks both.
export default function NotFound() {
  return (
    <main id="main" className="app bare">
      <h1>404</h1>
      <p className="lede">That page is not here. <Link href="/en">See all apps</Link>.</p>
      <p className="lede" lang="pt-BR">Essa página não está aqui. <Link href="/pt">Ver todos os apps</Link>.</p>
    </main>
  );
}
