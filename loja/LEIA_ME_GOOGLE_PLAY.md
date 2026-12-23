# Publicar o Splitit no Google Play — passo a passo

> Versão interativa com caixas de progresso: abra `loja/passo-a-passo.html` no navegador.
> Resumo das regras atuais (conferido em 23/12/2026): taxa única de US$ 25; conta pessoal criada depois de
> 13/11/2023 exige **teste fechado com 12 testadores inscritos por 14 dias corridos** antes da produção;
> apps novos precisam de **targetSdk 36** desde 31/08/2026 (o nosso AAB já está em 36); desde set/2026 o
> Android exige desenvolvedor verificado para instalar apps fora da Play no Brasil (o APK avulso pode ser
> bloqueado — o caminho garantido é o PWA ou a própria Play).

## Onde está cada coisa

| Item | Caminho / URL |
|---|---|
| App no ar (PWA grátis, instalável hoje) | https://heverus.github.io/splitit/ |
| Repositório do app | https://github.com/Heverus/splitit |
| Política de privacidade (URL para o Console) | https://heverus.github.io/splitit/privacidade.html |
| Pacote Android para a loja (`.aab`, assinado) | `loja/android/splitit-1.0.0.aab` |
| APK para teste no celular (sideload) | `loja/android/splitit-1.0.0.apk` |
| Ícone da loja (512×512, 32 bits) | `loja/icone-512.png` |
| Gráfico de destaque (1024×500) | `loja/grafico-destaque.png` |
| Capturas de celular (1080×1920, 9:16) | `loja/capturas/01-inicio.png` … `07-recibo-lido.png` |
| Textos da ficha (nome, descrições, respostas) | `loja/textos.md` |
| `assetlinks.json` do TWA (obrigatório) | https://heverus.github.io/.well-known/assetlinks.json |
| Configuração do TWA | `loja/android/twa-manifest.json` |
| Regerar o pacote (nova versão) | `bash tools/gerar_aab.sh` |

- **Package ID:** `br.com.heverus.splitit`
- **Versão:** 1.0.0 (versionCode 2)
- **Chave de upload:** `~/YT/segredos/splitit-upload.jks`, alias `splitit` — senha em `~/YT/segredos/splitit-upload.pass` (fora do repositório; **guarde as duas**)
- **SHA-256 da chave de upload:** `88:4E:8E:1D:69:15:90:84:55:31:B2:44:7C:1D:E7:BD:38:CB:FB:6D:38:D9:D5:99:C4:F0:33:6B:C0:37:84:D9`
- **minSdk 24 / targetSdk 36** (Play exige 35+ para apps novos)

## O que já está pronto

- App completo, testado em Chromium (fluxo, matemática, OCR real, offline, PWA).
- Site publicado no GitHub Pages com HTTPS e manifest válido (TWA precisa disso).
- `.aab` assinado e alinhado com a chave de upload.
- `assetlinks.json` na raiz do domínio (é o que faz o app abrir em tela cheia, sem barra do Chrome).
- Ícone, gráfico de destaque, 7 capturas 1080×1920, textos e respostas dos formulários.

## O que só você pode fazer (dentro do Play Console)

### 1. Conta de desenvolvedor — US$ 25, uma vez
Isto **não é grátis**: o vídeo falava da stack do app (Cloudflare Pages, Convex, Better Auth, PostHog, R2)
todos gratuitos, mas o Google cobra a taxa única de cadastro para publicar na loja.

1. Acesse https://play.google.com/console e faça login com a conta Google que vai ser dona do app
   (use `hcp001@gmail.com`).
2. Escolha **Conta pessoal** (não organização, que exige comprovante de empresa).
3. Pague os US$ 25 com cartão internacional.
4. Verificação de identidade: documento com foto + endereço. Contas pessoais novas também pedem
   **verificação de endereço por cartão de crédito ou documento** (leva de horas a 2 dias).

### 2. Criar o app
1. **Criar app** → Nome: `Splitit` · Idioma padrão: Português (Brasil) · Tipo: Aplicativo ·
   Grátis · Não é jogo.
2. Aceite as declarações.

### 3. Preencher "App content" (Conteúdo do app)
Conforme `loja/textos.md`:
- **Política de privacidade:** `https://heverus.github.io/splitit/privacidade.html`
- **Segurança dos dados:** marque "Nenhum dado coletado" e "Nenhum dado compartilhado".
- **Anúncios:** contém anúncios? **Não**.
- **Classificação de conteúdo:** responda o questionário. Em "bebidas alcoólicas" responda **Sim**
  (o app cita bar/chopp no exemplo) — a classificação resultante deve ser 14+ ou 18+.
- **Público-alvo:** 18 anos ou mais.
- **Acesso ao app (App access):** "Todos nós" — nenhum login é exigido. Se pedirem instruções,
  escreva: "O app não tem login; qualquer pessoa pode abrir e usar".
- **Funcionalidades financeiras:** não (não é banco, não movimenta dinheiro).
- **Permissões:** o app usa a câmera apenas por seletor do sistema; não há permissões perigosas
  declaradas no `AndroidManifest` do TWA.

### 4. Enviar a versão (Teste fechado → Produção)
1. **Produção → Criar nova versão** (ou **Teste fechado** primeiro, se sua conta for pessoal criada
   depois de nov/2023 — o Google exige **12 testadores por 14 dias** antes de liberar produção).
2. Arraste `loja/android/splitit-1.0.0.aab`.
3. **Play App Signing:** aceite (padrão). O `.aab` que geramos é assinado com a **chave de upload**;
   o Google passa a assinar os downloads com a chave de aplicativo dele.
4. Se houver aviso de "targetSdk", ignore: já está em 36.
5. Libere a versão.

### 5. Depois do primeiro envio: autorizar o Google no `assetlinks.json`
Quando o Play App Signing atuar, o APK instalado pela loja é assinado pelo **Google**, não pela nossa
chave. O TWA só abre em tela cheia quando o SHA-256 do Google está no `assetlinks.json` da raiz.

1. No Console: **Testar e liberar → Configurar → Integridade do app → Chave de assinatura do app**
   → copie o SHA-256 da **chave de assinatura do aplicativo** (o texto da chave de certificado).
2. Rode:
   ```bash
   python3 publicar_raiz.py --fingerprint "AA:BB:CC:...:99"
   ```
   O script acrescenta o fingerprint ao `raiz-gh/.well-known/assetlinks.json`, faz push e espera o Pages.
   Confira: `curl https://heverus.github.io/.well-known/assetlinks.json`.
   (Leva alguns minutos para o Google revalidar; reinstale o app depois.)

### 6. Ficha da loja (Loja → Ficha principal)
- Nome do app, descrição curta e descrição completa: copie de `loja/textos.md`.
- Ícone 512×512: `loja/icone-512.png`
- Gráfico de destaque 1024×500: `loja/grafico-destaque.png`
- Capturas de celular: `loja/capturas/*.png` (a primeira deve ser a 01-inicio.png)
- Categoria: **Finanças** · E-mail de contato: `hcp001@gmail.com` · Site: o endereço do app.
- Se pedirem "tipo de app" para tablets: funciona, mas nenhuma captura de tablet foi enviada
  (tablet é opcional).

### 7. Revisão
Apps novos passam por análise (horas a poucos dias). Se vier "rejeitado" por algo, o motivo aparece em
**Qualidade → Política → Estados**; em geral é política de privacidade não acessível, "App access" mal
preenchido ou classificação de conteúdo. Tudo isso já está coberto acima.

## Alternativas gratuitas para instalar hoje (sem Play)

1. **PWA (recomendado, zero custo, ativa agora):** abra https://heverus.github.io/splitit/ no Chrome
   do Android → menu ⋮ → **Instalar aplicativo / Adicionar à tela inicial**. Vira ícone na tela
   inicial, abre em tela cheia e funciona offline.
2. **APK direto:** copie `loja/android/splitit-1.0.0.apk` para o celular e instale (precisa permitir
   "instalar apps desconhecidos"). É o mesmo app, assinado pela nossa chave — bom para testar antes de
   pagar a conta do Play.

## Custos

| Item | Custo |
|---|---|
| Hospedagem (GitHub Pages) | R$ 0 |
| OCR (Tesseract.js no aparelho) | R$ 0 |
| Domínio `heverus.github.io` | R$ 0 |
| Conta de desenvolvedor Google Play | **US$ 25, uma vez** |
| Assinaturas/renovações | R$ 0 |

## Regerar o pacote numa próxima versão

1. Edite `loja/android/twa-manifest.json`: `appVersionName` (ex.: `1.1.0`) e `appVersionCode` (sempre +1).
2. `bash tools/gerar_aab.sh` → novos `.aab`/`.apk` em `loja/android/`.
3. Suba o `.aab` novo no Console (o `versionCode` não pode repetir).
4. Se mudar arquivos web, rode `python3 publicar_github.py --repo splitit` antes (o TWA carrega o site).

## Problemas conhecidos

- O `bubblewrap` pede as senhas do keystore por prompt; o script passa por
  `BUBBLEWRAP_KEYSTORE_PASSWORD`/`BUBBLEWRAP_KEY_PASSWORD` e usa `tools/pty_auto.py` para responder os
  prompts do `update` (versão). Nunca coloque a senha no `twa-manifest.json` versionado.
- `assetlinks.json` precisa de `.nojekyll` na raiz do repositório `heverus.github.io`, senão o GitHub
  Pages (Jekyll) não serve pastas começando com ponto (já incluído em `raiz-gh/.nojekyll`).
- O OCR precisa de internet na **primeira** leitura de recibo (baixa o dicionário `por+eng`); depois
  funciona offline pelo cache do service worker.
