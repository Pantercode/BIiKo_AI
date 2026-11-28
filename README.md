# BiKô Aí

**Tem bico? BiKô Aí.** Plataforma que conecta empresas e famílias que precisam de gente por um ou poucos dias a pessoas que querem fazer bicos. Implementação completa da *Documentação do projeto v3.1*.

| Parte | Para quem | Tecnologia | Pasta |
|---|---|---|---|
| App do colaborador | Quem faz os bicos | React Native + Expo (Android, iPhone e navegador, um código só) | [mobile/](mobile/) |
| Portal das empresas | Quem contrata (computador, tablet e celular) | React + Vite | [empresa-web/](empresa-web/) |
| API | Os dois apps, WhatsApp, e-mail, pagamentos e IA | Python 3.12 + FastAPI + PostgreSQL (SQLite em desenvolvimento) | [backend/](backend/) |

## Os apps funcionando

Prints reais, tirados dos apps rodando com os dados de demonstração (para refazer: `python docs/telas/gerar_prints.py`). Cada tela individual está em [docs/telas/](docs/telas/).

### Portal das empresas, no computador
Quem contrata usa pelo navegador, sem instalar nada: vê o prazo do Pix em destaque, publica vagas em 3 passos, negocia com os candidatos, paga (Pix, cartão, boleto, TED), libera o pagamento, acompanha o relatório e conversa com o **Consultor IA**, que responde com os dados da própria empresa. No celular, o mesmo portal se reorganiza em uma coluna com menu embaixo.

![Portal das empresas no computador](docs/telas/galeria-desktop.png)

### App do colaborador, no iPhone
Quem faz os bicos conversa com o assistente, vê bicos perto de casa, negocia com + e −, acompanha do Pix da empresa até o dinheiro na conta, mostra a identidade digital com QR na chegada e tem o botão de emergência. Antes do 1º bico, faz os treinamentos de segurança e boas práticas.

![App do colaborador no iPhone](docs/telas/galeria-iphone.png)

### App do colaborador, no Android
O mesmo código gera o app do Android e o do iPhone (React Native + Expo); as telas são as mesmas, adaptadas ao tamanho de cada aparelho.

![App do colaborador no Android](docs/telas/galeria-android.png)

> Como os prints foram feitos: o app do colaborador roda aqui na sua versão navegador (Expo web), no tamanho exato da tela de um iPhone (390 × 844) e de um Android (412 × 915), com a moldura do aparelho desenhada por cima. No celular de verdade, a barra de status, o desbloqueio por digital/rosto, a câmera e os alertas são os nativos de cada sistema. Para ver no seu celular: Expo Go + QR Code (seção 1).

---

**Documentos do projeto** (pasta [docs/pdf/](docs/pdf/)): [Documentação do projeto v3.1](docs/pdf/BikoAi_Documentacao_v3.1.pdf) e [Infraestrutura em nuvem e escala v1.0](docs/pdf/BikoAi_Infraestrutura_Nuvem_v1.0.pdf). Guia prático das ferramentas pagas (AWS, Azure, Google Cloud, pagamentos, WhatsApp, biometria, e-mail, IA) ligado ao código: [docs/infraestrutura.md](docs/infraestrutura.md). Servidor pronto para o piloto e para vender (open source): [infra/fase1/](infra/fase1/).

---

## 1. Ver funcionando em 5 minutos

Pré-requisitos: **Python 3.12+** e **Node.js 20+**.

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar-demo.ps1
```

O script instala o que faltar, cria o banco com dados de demonstração, **baixa as ~2.600 profissões da CBO** e abre no navegador:

| Endereço | O que é |
|---|---|
| http://localhost:5173 | Portal das empresas (e o painel da equipe, entrando como admin) |
| http://localhost:8081 | App do colaborador (versão navegador, use a janela estreita ou o modo celular do navegador: F12 > ícone de celular) |
| http://localhost:8000/docs | Todas as rotas da API, testáveis no navegador |

**Contas de demonstração** (senha de todas: `bikoai123`):

| Conta | Quem é | Onde entrar |
|---|---|---|
| `empresa@bikoai.dev` | Supermercado Bom Preço | Portal |
| `admin@bikoai.dev` | Equipe BiKô Aí (operação) | Portal |
| `ana@bikoai.dev` | Ana Souza, colaboradora com tudo pronto | App |
| `bruno@bikoai.dev` | Bruno Lima, colaborador com kit ainda não enviado | App |

> Ao entrar num navegador novo, o sistema pede o **código de 6 dígitos de aparelho novo** (segurança da seção 11). Em modo de teste o código aparece na própria tela.

**No celular de verdade:** instale o app **Expo Go** (Play Store / App Store), deixe o celular na mesma rede Wi-Fi do computador e escaneie o QR Code que aparece na janela "App do colaborador". A digital/rosto, a câmera e a localização funcionam no celular.

Para recomeçar os dados do zero: `.\iniciar-demo.ps1 -Zerar`.

### O que já vem nos dados de demonstração
Cada tela tem algo para mostrar: um contrato **aguardando Pix** (com contagem regressiva no portal), um **em andamento** (Ana fez check-in; o responsável tem um link para assinar), um **já pago** (com o desconto de R$ 40 do kit aplicado), uma **negociação** esperando a empresa (Ana pede R$ 290 com justificativa), um **cadastro** para o admin aprovar, um **kit** para enviar e uma **ocorrência**.

### Roteiro sugerido para conhecer tudo
1. **Portal (empresa):** veja o alerta do Pix no Início → abra a vaga "Cozinheiro para evento" e contraproponha ou contrate a Ana → em Pagamentos, gere o Pix (QR Code e copia e cola) e clique em "Simular pagamento confirmado (teste)" → abra o **Consultor IA** (botão no canto) e pergunte "quanto gastei esse mês?".
2. **App (Ana):** converse no Início ("tem bico pra amanhã?", "machuquei a mão") → em Meus bicos abra o bico confirmado, toque em "Trazer o bico para agora (teste)", tire as fotos e faça o check-in e o check-out.
3. **Validação:** o link de assinatura do responsável fica em `http://localhost:5173/validar/<token>`; o do contrato em andamento da demonstração é `http://localhost:5173/validar/demo-chegada-ana`.
4. **Portal (admin):** aprove o cadastro da Carla, envie o kit do Bruno, rode o robô da CBO, responda perguntas que a IA não soube.

---

## 2. Inteligência artificial (Gemini) — especialista no negócio, nos dois apps

### Como ligar
1. Crie uma chave em https://aistudio.google.com/apikey
2. Copie `backend/.env.example` para `backend/.env` e cole em `GEMINI_API_KEY=`
3. Reinicie a API.

> **A chave fica só no servidor.** O app do celular e o portal nunca recebem a chave: eles chamam a nossa API, que chama o Gemini. Chave dentro do app instalado pode ser extraída por qualquer pessoa. O arquivo `.env` está no `.gitignore` e não vai para o GitHub.

Modelo padrão: `gemini-3.5-flash-lite` (estável, rápido e barato; o `gemini-2.5-flash` está sendo descontinuado pela Google em 01/12/2026). Troque em `GEMINI_MODELO`. Também funciona com a API do Claude (`LLM_API_KEY`, `LLM_PROVEDOR=claude`).

### Como o assistente responde (app do colaborador e consultor da empresa)
Cada mensagem passa por camadas, da mais certa para a mais flexível:

1. **Dados da conta** — "quando eu recebo?", "tenho pagamento pendente?", "quem está trabalhando?": resposta montada com os dados reais do banco (não depende de IA, não erra número).
2. **Base fixa do negócio** — "como funciona o seguro?", "qual a taxa?", "adicional de domingo?": respostas tiradas da documentação ([backend/app/services/faq.py](backend/app/services/faq.py)).
3. **Gemini especialista** — qualquer outra pergunta. Ele recebe a **base de conhecimento inteira** ([backend/data/conhecimento.md](backend/data/conhecimento.md)) e os dados da conta, com instrução para usar só isso como verdade sobre o BiKô Aí, nunca inventar valores, e responder também dúvidas gerais.
4. **Nenhuma pergunta se perde** — se mesmo assim não houver resposta segura (sem internet, IA fora do ar), a pergunta é registrada e aparece no painel da equipe para responder.

Quando a frase é ambígua para as regras, o Gemini também decide a **intenção** (saída em JSON com esquema fixo e nível de confiança; abaixo de 0,6 o sistema volta para as regras). Se a IA falhar, o app continua funcionando.

### Acurácia: como medir (e o que o número significa)
```bash
cd backend
python -m scripts.avaliar_ia            # conjunto de teste
python -m scripts.avaliar_ia --erros    # mostra cada frase errada
```
Mede "só regras", "só IA" e "regras + IA" com frases rotuladas em [backend/data/avaliacao/](backend/data/avaliacao/) (treino e teste separados). Hoje: **100% nas regras** nos dois conjuntos (57 + 48 frases). **Atenção:** esse número é otimista — eu escrevi as frases e as regras, e várias palavras-chave foram inspiradas nas frases de teste. A acurácia real só se mede com mensagens de colaboradores de verdade: no piloto, copie mensagens reais para o CSV de teste e rode de novo. Um teste automático impede que a acurácia caia abaixo de 95%.

### Robô de conhecimento (a IA aprende com o uso)
```bash
python -m scripts.robo_conhecimento                 # rascunha respostas para as perguntas sem resposta
python -m scripts.robo_conhecimento --cobertura 20  # inventa 20 perguntas por tema e mede quantas têm resposta
```
Fluxo: pergunta sem resposta → o robô rascunha com o Gemini (só com base nas regras) → a equipe **aprova ou corrige** no painel (Operação > Perguntas) → a resposta vai para a pessoa (app, WhatsApp, e-mail) e entra na base de conhecimento (guardada no banco, junto com as regras de `data/conhecimento.md`), que a IA passa a usar. Nada vai para o cliente sem aprovação humana. Roda sozinho todo dia junto com o worker.

---

## 3. Robô D-1 das profissões (todas as profissões do Brasil)

O Brasil classifica as profissões na **CBO** (Classificação Brasileira de Ocupações, Ministério do Trabalho): **2.684 ocupações**. O robô mantém todas no BiKô Aí e roda **todo dia a partir das 03:00** (D-1).

**Processo** ([backend/scripts/sync_cbo.py](backend/scripts/sync_cbo.py) e [import_cbo.py](backend/scripts/import_cbo.py)):
1. Baixa a lista completa da fonte.
2. **TRUNCATE** na tabela de carga `cbo_carga` e carga completa (staging).
3. **Merge** na tabela oficial `ocupacoes`: insere as que **não estão presentes**, atualiza nomes alterados, desativa as que saíram (nunca apaga, porque vagas e perfis apontam para elas) e reativa as que voltaram.
4. Grava cada mudança em `cbo_historico` com a data de referência — fica armazenado o que mudou em cada dia.
5. Profissões novas do dia são classificadas pelas regras da CBO e pelo Gemini (nível, se negocia, registro exigido como COREN/CRM).

Proteções: arquivo com menos de 2.000 profissões é considerado suspeito e nada é alterado; profissões cadastradas por pessoas (`origem=usuario`) nunca são desativadas pelo robô.

**Fontes, em ordem:** `CBO_URL` (se você configurar um link próprio) → **Base dos Dados** (cópia pública e aberta do diretório oficial da CBO 2002, sem captcha). O site oficial `mtecbo.gov.br` exige reCAPTCHA ("não sou um robô") para baixar o CSV, e o robô **não burla captcha**. Quando o Ministério publicar uma atualização mais nova que o espelho, baixe o CSV lá e envie em **Operação > Profissões > Enviar CSV oficial** (aplica o mesmo processo).

**Onde roda:** dentro do worker (`python -m scripts.worker --loop`, também no Docker), no GitHub Actions ([.github/workflows/cbo-diaria.yml](.github/workflows/cbo-diaria.yml)) e manualmente (`python -m scripts.sync_cbo` ou botão "Rodar agora" no painel).

**Pessoas podem cadastrar profissões:** quem não encontra a profissão (colaborador em Perfil > Minhas profissões; empresa em Publicar vaga) toca em "Não achou? Cadastrar". O sistema mostra antes as parecidas, para evitar duplicatas. A sugestão fica pendente (código `U00001`...) até a equipe aprovar no painel; aprovada, é classificada e avisada a quem sugeriu.

---

## 4. O que está implementado

**Colaborador (app):** cadastro com CPF, 18+, selfie e documento pela câmera → análise → senha por link de 48 h; desbloqueio por digital/rosto; login em aparelho novo com código de 6 dígitos; conversa com o assistente; bicos dentro do raio com selos Urgente/Negociável/Preço fixo; detalhe com + e − de R$ 10 e justificativa obrigatória; negociações (até 3 contrapropostas, 24 h, vez de jogar); meus bicos com linha do tempo; check-in com cerca de 300 m, foto da fachada e selfie; código de início para atendimento em casa; check-out; avaliação; checklist antes do 1º bico (termo, 3 treinamentos com pergunta, kit com tamanhos, chave Pix, "recebi meu kit" como ficha de EPI da NR-6); "Preciso de ajuda" com botão 192; identidade digital com QR que muda a cada 5 minutos; perfil com raio, turnos, dias, feriados, profissões, chave Pix, canais de aviso e **excluir conta** (exigência da Apple).

**Empresa (portal):** cadastro com CNPJ consultado na Receita (BrasilAPI) ou CPF; painel com contagem regressiva do Pix; publicar vaga em 3 passos com profissão da CBO, perfil, sugestão de preço justo e simulação dos adicionais por dia; candidatos com valor, diferença e justificativa em destaque; contratar, contrapropor ou recusar; 5 formas de pagamento (Pix com QR, Pix na chave com BR Code gerado pelo sistema, cartão, boleto só com 3+ dias úteis, TED com comprovante); código de início; liberar pagamento; relatar problema; bônus 100% para o colaborador; avaliação; relatório mensal com planilha CSV; equipe de responsáveis; consultor IA; páginas públicas de validação com assinatura no dedo (SHA-256, Lei 14.063/2020) e de verificação da identidade pelo QR.

**Equipe (portal, conta admin):** aprovar/reprovar cadastros vendo selfie e documento; enviar kits; ocorrências; confirmar pagamentos manuais; resolver disputas; robô da CBO e profissões sugeridas; perguntas que a IA não soube.

**Regras de negócio (API):** dias úteis com feriados nacionais, móveis (Carnaval, Sexta-feira Santa, Corpus Christi), 20/11 e locais de BH; prazo do Pix (fim do próximo dia útil e 2 h antes do início); repasse em até 2 dias úteis após o Pix, nunca antes do check-out confirmado; liberação antecipada; disputa retém; comissão 12% descontada ou acrescida; kit de R$ 40 abatido do 1º repasse (e do seguinte se não couber); transporte (2 passagens até 15 km, corrida com teto acima); adicionais noturno/sábado/domingo/feriado; fidelidade (4 bicos sem taxa a cada 100); reputação com os 5 pesos e níveis Bronze/Prata/Ouro/Diamante; 3 faltas suspendem por 15 dias; match e avisos de boas oportunidades por WhatsApp e e-mail; bloqueio de telefone, e-mail e links antes do contrato; respostas pelo WhatsApp (`ACEITO 12`, `RECUSO 12`, `CONTRA 12 320`, "topo por 320").

**Worker (a cada 10 minutos):** cancela contratos sem Pix no prazo e reabre a vaga; registra falta 2 h após o início sem check-in; confirma automaticamente a saída sem resposta em 12 h; libera repasses vencidos; expira propostas paradas; e uma vez por dia roda os robôs da CBO e do conhecimento.

Os exemplos numéricos da documentação viraram testes automáticos (R$ 1.160 → R$ 139,20 → R$ 1.020,80 → R$ 980,80; domingo 18h–2h a R$ 260 → R$ 351,00; prazos de 27/11).

---

## 5. Estrutura

```
BIiKo_AI/
├── iniciar-demo.ps1            sobe tudo para demonstração
├── docker-compose.yml          API + worker + PostgreSQL
├── .github/workflows/          testes a cada push; robô diário da CBO
├── docs/marca/noite.svg        ícone da marca (vetor 1024)
├── docs/telas/                 prints reais das telas
├── backend/
│   ├── app/
│   │   ├── main.py             cria a API
│   │   ├── models.py           tabelas (seção 21 + staging/histórico da CBO + perguntas da IA)
│   │   ├── schemas.py          validação das entradas
│   │   ├── serial.py           JSON de saída
│   │   ├── security.py         senhas, tokens, permissões
│   │   ├── routers/            auth, cadastro, ocupacoes, vagas, propostas, contratos, seguranca,
│   │   │                       assistente, webhooks, publico, empresa, admin, dev (só teste)
│   │   └── services/           dias_uteis, financeiro, adicionais, negotiation, contratos, pricing,
│   │                           match, reputacao, payments, brcode, seguranca, seguro, kyc, storage,
│   │                           ai (Gemini/Claude), assistente, assistente_empresa, faq, sem_resposta,
│   │                           cbo, whatsapp, email, notifications
│   ├── data/                   conhecimento.md (base da IA), treinamentos.json, CBO (amostra), avaliacao/
│   ├── scripts/                seed, worker, sync_cbo (robô D-1), import_cbo, robo_conhecimento, avaliar_ia
│   └── tests/                  43 testes
├── mobile/                     app do colaborador (Expo)
│   ├── app/                    telas: (tabs) início-conversa, bicos, negociações, meus bicos, perfil;
│   │                           login, cadastro, vaga/[id], bico/[id], seguranca, treinamento/[id], ajuda, identidade
│   └── src/                    api.ts, ui.tsx (Tela, Secao, Linha, Botao, Stepper...), sessao, fotos, storage
└── empresa-web/                portal (React + Vite)
    └── src/pages/              Entrar, Painel, NovaVaga, VagaDetalhe, Contratos, Relatorio, Equipe,
                                Validar, Identidade, CriarSenha, Admin  (+ Assistente.tsx)
```

---

## 6. Rodar cada parte à mão

```bash
# API
cd backend
python -m venv .venv && .venv\Scripts\activate      # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                  # e preencha
python -m scripts.seed                                # dados de demonstração + robô da CBO
uvicorn app.main:app --reload                         # http://localhost:8000/docs
python -m scripts.worker --loop                       # prazos + robôs diários

# Portal das empresas
cd empresa-web && npm install && npm run dev          # http://localhost:5173

# App do colaborador
cd mobile && npm install && npx expo start            # QR Code para o Expo Go; tecla "w" abre no navegador
```

Com Docker (API + worker + PostgreSQL): `docker compose up --build`.

### Testes
```bash
cd backend && python -m pytest -q           # 43 testes: regras, fluxo completo, IA (simulada), robô da CBO
cd empresa-web && npm run build              # checagem de tipos + build
cd mobile && npx tsc --noEmit                # checagem de tipos
```
Os testes nunca usam a sua chave do Gemini (as chamadas são simuladas).

---

## 7. Publicar

**Na Vercel (mais simples para começar):** o portal e a versão navegador do app já estão prontos para a Vercel, e a API também pode ir para lá. São três projetos ligados ao mesmo repositório do GitHub, um por pasta (`empresa-web`, `mobile`, `backend`), com publicação automática a cada `git push`. Passo a passo, variáveis e agendamentos: [docs/vercel.md](docs/vercel.md).

**Caminho recomendado para começar (Fase 1, open source, para o piloto e para vender):** um servidor no Brasil com tudo pronto em [infra/fase1/](infra/fase1/) — HTTPS automático, PostgreSQL + PostGIS, MinIO para fotos (padrão S3), Metabase para os painéis de negócio, Uptime Kuma e backup diário. Um comando: `docker compose up -d --build`. Para crescer (Fase 2), a mesma configuração vai para AWS, Azure ou Google Cloud trocando variáveis: veja [docs/infraestrutura.md](docs/infraestrutura.md).

Alternativa com serviços gerenciados separados:

| O quê | Como |
|---|---|
| API + worker | Render ou Railway com o `Dockerfile` (dois serviços: `uvicorn ...` e `python -m scripts.worker --loop`); banco PostgreSQL (Supabase, Neon ou Render). Em produção: `MODO_DEV=false`, `SECRET_KEY` longa e aleatória, `CORS_ORIGINS` com o domínio do portal. |
| Portal | `npm run build` e publicar `empresa-web/dist` na Vercel ou Netlify, com `VITE_API_URL=https://api.seudominio`. |
| App Android | `cd mobile && npx eas-cli@latest build -p android` e `npx eas-cli@latest submit -p android` (Play Console, US$ 25 uma vez). |
| App iPhone | `npx eas-cli@latest build -p ios` (compila na nuvem, sem Mac) e `submit -p ios` (Apple Developer, US$ 99/ano). |

Ajuste `EXPO_PUBLIC_API_URL` e `EXPO_PUBLIC_WEB_URL` em [mobile/eas.json](mobile/eas.json).

### Marca e visual

- **Ícone** em duas versões, em vetor de 1024: [docs/marca/icone-noite.svg](docs/marca/icone-noite.svg) (recomendado) e [icone-claro.svg](docs/marca/icone-claro.svg). Todos os PNGs do app (lojas, Android adaptativo, monocromático, abertura, favicon) saem deles: `python docs/marca/gerar_icones.py`.
- **Paleta "Sol de BH"**, tirada do ícone: fundo claro `#F5F8FF`, textos em tinta `#1B2559`, ações em azul `#2F6BFF`, dinheiro em verde `#12A06B`. Os destaques usam o **degradê do K** (azul → verde) e alertas usam o **amarelo-sol** — um destaque por tela, o resto claro e calmo. Tokens em [mobile/src/tema.ts](mobile/src/tema.ts) e no topo de [empresa-web/src/styles.css](empresa-web/src/styles.css).

---

## 8. O que falta para operar de verdade

Pontos que dependem de contratos, contas ou decisões fora do código (detalhes nas seções 24 e 25 da documentação):

- **Pagamentos reais:** o provedor `fake` gera Pix válido (BR Code) mas a confirmação é simulada. Para produção, `PAGAMENTOS_PROVEDOR=asaas` + `ASAAS_API_KEY` (a integração de cobrança está escrita, **o repasse ao colaborador ainda só registra no log** — falta plugar a transferência/split do provedor). Valide o desenho de custódia com o provedor e um advogado.
- **Biometria (prova de vida):** hoje a análise é manual no painel; o ponto de integração está em `services/kyc.py` (unico, idwall, BigID, Serpro Datavalid, Rekognition...).
- **WhatsApp:** conta na Meta, número verificado e template de oferta aprovado (`WHATSAPP_*`). Sem token, as mensagens só aparecem no log.
- **E-mail:** chave do Resend (`EMAIL_PROVEDOR=resend`).
- **Seguro:** fechar a apólice de acidentes pessoais antes de lançar.
- **Jurídico:** vínculo empregatício, desconto do kit e LGPD — leve a seção 24 a um advogado trabalhista. Termos de uso e política de privacidade são exigidos pelas lojas.
- **Migrações de banco (Alembic):** hoje as tabelas são criadas automaticamente; antes de ter dados reais, adote migrações para mudar o banco sem perder dados.
- **Notificações push** no celular (Expo Notifications), monitoramento de erros (Sentry) e backup diário.
- Ainda não feito (fase de crescimento): multa para empresa que cancela em cima da hora, antecedentes criminais, recontratação com 1 toque, turnos recorrentes, nota fiscal da comissão.
- **Uma divergência na documentação:** a seção 8 diz que o repasse sai "sempre dentro da semana do bico (até domingo)", mas o exemplo da mesma seção (serviço no sábado 28/11, recebe na terça 01/12) passa do domingo. O código segue o exemplo (2 dias úteis após o Pix, nunca antes do fim do serviço). Se a regra do domingo for a correta, é uma linha em `services/financeiro.py`.
