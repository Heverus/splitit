/* Splitit — service worker
   Casca do app em cache (funciona offline) + cache do leitor de recibo (Tesseract)
   depois do primeiro uso. Nada de dados do usuário passa por aqui. */
const VERSAO = 'splitit-v1-1';
const CASCA = [
  './', './index.html', './manifest.webmanifest', './privacidade.html',
  './icons/icon-192.png', './icons/icon-512.png', './icons/maskable-512.png',
  './icons/apple-touch-icon.png', './og-image.jpg'
];
const CDN_OCR = ['cdn.jsdelivr.net', 'tessdata.projectnaptha.com', 'unpkg.com'];
const CACHE_OCR = 'splitit-ocr-v1';
const MAX_OCR = 30;

self.addEventListener('install', ev => {
  ev.waitUntil(caches.open(VERSAO).then(c => c.addAll(CASCA)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', ev => {
  ev.waitUntil((async () => {
    const nomes = await caches.keys();
    await Promise.all(nomes.filter(n => n !== VERSAO && n !== CACHE_OCR).map(n => caches.delete(n)));
    await self.clients.claim();
  })());
});

async function redePrimeiro(req, fallback){
  try{
    const r = await fetch(req);
    if(r && r.ok){ const c = await caches.open(VERSAO); c.put(req, r.clone()); }
    return r;
  }catch(e){
    const c = await caches.open(VERSAO);
    return (await c.match(req)) || (await c.match(fallback)) || Response.error();
  }
}

self.addEventListener('fetch', ev => {
  const req = ev.request;
  if(req.method !== 'GET') return;
  const url = new URL(req.url);

  if(url.origin === location.origin){
    if(req.mode === 'navigate'){
      ev.respondWith(redePrimeiro(req, './index.html'));
      return;
    }
    ev.respondWith((async () => {
      const c = await caches.open(VERSAO);
      const guardado = await c.match(req);
      if(guardado) return guardado;
      const r = await fetch(req);
      if(r && r.ok) c.put(req, r.clone());
      return r;
    })());
    return;
  }

  // leitor de recibo (jsdelivr / tessdata): cache depois do primeiro download
  if(CDN_OCR.some(h => url.hostname.endsWith(h))){
    ev.respondWith((async () => {
      const c = await caches.open(CACHE_OCR);
      const guardado = await c.match(req);
      if(guardado) return guardado;
      const r = await fetch(req);
      if(r && r.ok){
        c.put(req, r.clone()).then(async () => {
          const chaves = await c.keys();
          if(chaves.length > MAX_OCR) await c.delete(chaves[0]);
        }).catch(() => {});
      }
      return r;
    })());
  }
});
