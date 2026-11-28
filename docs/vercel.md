# Publicar na Vercel

São **três projetos na Vercel**, todos ligados ao mesmo repositório do GitHub; muda só a pasta de cada um. A cada `git push` na branch `main`, a Vercel publica de novo sozinha (e cada pull request ganha um endereço de teste).

| Projeto na Vercel | Pasta (Root Directory) | Endereço sugerido | Já configurado em |
|---|---|---|---|
| Portal das empresas | `empresa-web` | `bikoai.com.br` | [empresa-web/vercel.json](../empresa-web/vercel.json) |
| App do colaborador (versão navegador) | `mobile` | `app.bikoai.com.br` | [mobile/vercel.json](../mobile/vercel.json) |
| API (opcional na Vercel) | `backend` | `api.bikoai.com.br` | [backend/vercel.json](../backend/vercel.json) |

> As versões **Android e iPhone** do app não vão para a Vercel: elas são geradas pelo Expo (EAS) e publicadas na Play Store e na App Store (seção 7 do README). A Vercel hospeda a versão **navegador** do mesmo app (para quem prefere não instalar) e o portal das empresas.

## Antes de começar
1. Suba o projeto para o GitHub (repositório privado).
2. Crie a conta na Vercel entrando com o GitHub.
3. Tenha um **PostgreSQL** acessível pela internet: o mais simples é o **Neon** pela própria Vercel (Storage > Create Database > Neon), que já cria a variável `DATABASE_URL` no projeto da API.
4. Tenha um **armazenamento S3** para as fotos e documentos (a Vercel não guarda arquivos): Cloudflare R2, Amazon S3 ou o MinIO da Fase 1.

## 1. API (backend)
**Add New > Project** > escolha o repositório > **Root Directory: `backend`** > Framework Preset: FastAPI (a Vercel detecta sozinha o `app` em `app/main.py`; Python 3.12 pelo arquivo `.python-version`).

Variáveis de ambiente (Settings > Environment Variables), copiando de [backend/.env.example](../backend/.env.example):

| Variável | Valor |
|---|---|
| `DATABASE_URL` | o do Neon (criado automaticamente se usar a integração) |
| `SECRET_KEY` | texto longo e aleatório (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `MODO_DEV` | `false` |
| `AMBIENTE` | `producao` |
| `API_URL` | `https://api.bikoai.com.br` |
| `WEB_URL` | `https://bikoai.com.br` |
| `CORS_ORIGINS` | `https://bikoai.com.br,https://app.bikoai.com.br` |
| `STORAGE` | `s3` |
| `S3_ENDPOINT`, `S3_BUCKET`, `S3_REGION`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` | do seu S3/R2 (`S3_ENDPOINT` vazio para Amazon S3) |
| `CRON_SECRET` | texto longo e aleatório (protege as rotinas) |
| `GEMINI_API_KEY` | sua chave do Gemini |
| `WEBHOOK_SECRET`, `PAGAMENTOS_PROVEDOR`, `ASAAS_API_KEY`, `WHATSAPP_*`, `EMAIL_PROVEDOR`... | quando contratar cada serviço |

Depois do primeiro deploy:
- Carregue as profissões uma vez: abra `https://api.bikoai.com.br/cron/diarias` com o cabeçalho `Authorization: Bearer SEU_CRON_SECRET` (ou espere a madrugada: o robô D-1 roda sozinho às 03:00 de Brasília pelo cron do [backend/vercel.json](../backend/vercel.json)).
- Crie o usuário admin da equipe (pelo banco ou por um script local apontando `DATABASE_URL` para o Neon: `python -m scripts.seed` cria contas de demonstração; em produção, crie só o admin).

**Rotinas (worker):**
- **Robô D-1 (CBO + conhecimento)**: já agendado no `backend/vercel.json`, 1 vez por dia (06:00 UTC = 03:00 em Brasília). Funciona no plano gratuito.
- **Worker de prazos (a cada 10 minutos)**: no plano **Hobby** a Vercel só permite cron 1 vez por dia, então use o workflow [worker-producao.yml](../.github/workflows/worker-producao.yml) do GitHub Actions: cadastre os segredos `API_URL_PRODUCAO` e `CRON_SECRET` no GitHub. No plano **Pro**, troque por um cron na própria Vercel, acrescentando em `backend/vercel.json`: `{ "path": "/cron/worker", "schedule": "*/10 * * * *" }`.

> Quando usar a API na Vercel: piloto e demonstração com baixo volume. Para operação contínua com muitos usuários, a API e o worker ficam melhor num serviço de processo contínuo (Render, Railway, o servidor da [Fase 1](../infra/fase1/) ou uma nuvem), mantendo o portal e o app na Vercel.

## 2. Portal das empresas
**Add New > Project** > mesmo repositório > **Root Directory: `empresa-web`** > Framework: Vite (já no `vercel.json`).

| Variável | Valor |
|---|---|
| `VITE_API_URL` | `https://api.bikoai.com.br` |

Domínio: Settings > Domains > `bikoai.com.br` e `www.bikoai.com.br`. Os links públicos (`/validar/...`, `/identidade/...`, `/criar-senha/...`) funcionam porque o `vercel.json` manda todas as rotas para o portal.

## 3. App do colaborador (versão navegador)
**Add New > Project** > mesmo repositório > **Root Directory: `mobile`** > Framework: Other (o `vercel.json` já define o build `npx expo export --platform web`).

| Variável | Valor |
|---|---|
| `EXPO_PUBLIC_API_URL` | `https://api.bikoai.com.br` |
| `EXPO_PUBLIC_WEB_URL` | `https://bikoai.com.br` (usado no QR da identidade digital) |

Domínio: `app.bikoai.com.br`. No navegador do celular, a câmera e a localização funcionam (o site é HTTPS); a digital/rosto e o cofre de senhas são recursos do app instalado.

## Conferir que está no ar
- `https://api.bikoai.com.br/` responde `{"app": "BiKô Aí", ...}` e `https://api.bikoai.com.br/docs` mostra as rotas.
- `https://bikoai.com.br` abre o portal e permite criar conta de empresa (o CEP completa o endereço).
- `https://app.bikoai.com.br` abre o app; crie uma conta de colaborador e aprove no painel do admin.
- No GitHub, a aba Actions mostra o "Worker em produção" rodando a cada 10 minutos.

## Custos na Vercel
Hobby (gratuito) serve para piloto e demonstração, mas é para uso não comercial; com o BiKô Aí faturando, a Vercel exige o plano **Pro** (por usuário da equipe, mensal). O Neon tem faixa gratuita. Confira os preços atuais em vercel.com/pricing.
