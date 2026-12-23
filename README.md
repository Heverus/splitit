# Splitit — divida a conta do bar pela foto do recibo

**No ar:** https://heverus.github.io/splitit/ · **Repo:** https://github.com/Heverus/splitit
**Pacote Android (Play):** `loja/android/splitit-1.0.0.aab` (assinado) · APK de teste: `loja/android/splitit-1.0.0.apk`

PWA mobile-first em **HTML/CSS/JS único, sem build e sem backend**: fotografa o recibo, lê os itens
(OCR local com Tesseract.js), deixa atribuir cada item às pessoas, aplica gorjeta/taxa/desconto e
mostra quanto cada um paga, com acerto entre amigos. Funciona offline depois de carregar.

## Estrutura

- `index.html` — o app completo (CSS, JS e ícones SVG embutidos)
- `manifest.webmanifest` — identidade PWA (standalone, ícones 192/512/maskable, atalho "Escanear recibo")
- `sw.js` — service worker: casca do app em cache + cache do leitor de recibo (Tesseract/idioma)
- `privacidade.html` — política de privacidade (exigida pelo Google Play e linkada no app)
- `icons/` — 192, 512, maskable, apple-touch, play-512 (geradas por `tools/gerar_icones.py`)
- `og-image.jpg`, `tools/recibo_teste.png` — geradas por `tools/gerar_midias.py`
- `testa_app.py` — verificação em Chromium real (390×844), incluindo OCR e offline
- `publicar_github.py` — cria o repo e liga o Pages (token em `~/YT/segredos/token_github.txt`)
- `loja/` — material do Google Play (textos, gráficos, capturas de 1080×1920) e `android/` (TWA)

## Como o cálculo funciona

Tudo é feito em **centavos inteiros** (nunca float):

1. Cada item é dividido entre as pessoas marcadas nele (ninguém marcado = todos). As sobras de
   centavos vão para os primeiros da lista, então a soma fecha exata.
2. Gorjeta (% do subtotal), taxa/couvert e desconto formam os "extras" e são rateados
   proporcionalmente ao consumo de cada um (método do maior resto) — se o subtotal for zero, em partes iguais.
3. Modo "Igual pra todos": o total é dividido pelo número de pessoas, centavos para os primeiros.
4. "Quem pagou?" gera os acertos: cada um dos outros deve a sua parte a quem pagou.

Invariante testada: `soma(partes das pessoas) == subtotal + extras`.

## Leitura do recibo

- `parseRecibo(texto)` transforma linhas do recibo em itens. Entende `2x Caipirinha 24,90`
  (total da linha), `2x Caipirinha 12,45 24,90` (unitário + total), `3x Chopp 11,00` (unitário),
  `Agua 2 x 5,00` (unitário) e ignora `subtotal`, `total`, `gorjeta`, `taxa`, `serviço`, `cpf` etc.
- O OCR roda no aparelho (Tesseract.js do jsDelivr, idiomas `por+eng`). O dicionário é baixado na
  primeira leitura (precisa de internet uma vez) e depois fica em cache no service worker.
- Se a internet falhar ou a foto ficar ruim, o app cai para "colar texto do recibo" (funciona sempre).

## Editar

- Cores/fontes: bloco `:root` no `<style>`.
- Integrações opcionais: `CONFIG` no início do `<script>` — `POSTHOG_KEY` (métricas), `SYNC_URL`
  (Convex). Vazias = desligadas. Nenhum dado sai do aparelho por padrão.

## Testar

```bash
python3 testa_app.py              # fluxo completo + OCR real + offline (precisa de internet no teste de OCR)
python3 testa_app.py --sem-ocr    # só o que é offline
python3 testa_publicado.py        # confere a versão no ar (manifest, SW, instalável, OCR, assetlinks)
python3 loja/gerar_capturas.py    # refaz as capturas 1080x1920 do Google Play
```

O teste confere a matemática contra uma implementação independente em Python e salva capturas em `shots/`.

## Publicar (grátis)

```bash
python3 publicar_github.py --repo splitit
```

Fica em `https://heverus.github.io/splitit/`. No celular (Chrome): menu → **Adicionar à tela inicial**
instala como app (standalone, offline, ícone próprio).

## Google Play

Ver `loja/LEIA_ME_GOOGLE_PLAY.md`. Resumo: a conta de desenvolvedor do Google Play custa **US$ 25
uma vez** (não é grátis) e contas pessoais criadas depois de nov/2023 precisam de **12 testadores por
14 dias** em teste fechado antes de ir para produção. O pacote Android (TWA, `.aab`) é gerado com
Bubblewrap a partir da URL publicada; `loja/` traz textos, ícone 512, gráfico de destaque e capturas
1080×1920 prontos.
