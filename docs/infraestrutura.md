# Infraestrutura: do open source às nuvens pagas

Resumo prático do PDF [BikoAi_Infraestrutura_Nuvem_v1.0.pdf](pdf/BikoAi_Infraestrutura_Nuvem_v1.0.pdf), ligado ao que **já está no código**. Para cada ferramenta paga: o que é, por que usar e qual configuração liga no BiKô Aí.

| Fase | Para quê | Onde roda | No projeto |
|---|---|---|---|
| **1 · Validar e vender** | Piloto em BH, demonstrar, vender | Open source em 1 servidor no Brasil | [infra/fase1/](../infra/fase1/) — pronto para subir |
| **2 · Crescer** | Alta disponibilidade, várias cidades | Uma nuvem gerenciada (AWS, Azure ou Google Cloud), região São Paulo | Configuração por variáveis (abaixo) |
| **3 · Escalar** | Nacional, com dados e IA | A mesma nuvem, com réplicas, warehouse e times | Plano nas seções 11 e 12 do PDF |

> **Escolha uma nuvem só.** Misturar nuvens no início dobra trabalho e custo. As três têm região em São Paulo (LGPD e velocidade). Guia rápido: maior ecossistema → **AWS**; clientes grandes que usam Microsoft 365/Power BI → **Azure**; menos operação e BigQuery → **Google Cloud**; WhatsApp e biometria facial dentro da própria nuvem → **AWS ou Azure**. Ganhou créditos de startup (AWS Activate, Microsoft for Startups, Google for Startups) → a nuvem dos créditos.

---

## 1. Como o código se liga a cada serviço

O BiKô Aí foi escrito para não depender de nenhum fornecedor: a API é um contêiner, o banco é PostgreSQL, os arquivos usam o padrão S3 e as integrações são HTTPS. Trocar de serviço é trocar variável em `backend/.env`.

| Necessidade | Fase 1 (open source) | AWS (pago) | Azure (pago) | Google Cloud (pago) | Configuração no código | Situação |
|---|---|---|---|---|---|---|
| API e worker | Docker Compose | ECS Fargate (ou App Runner) | Container Apps | Cloud Run | `backend/Dockerfile`; worker: `python -m scripts.worker --loop` | Pronto |
| Rotinas (prazos 10 min, CBO D-1) | worker em loop | EventBridge Scheduler | Container Apps Jobs | Cloud Scheduler + Run Jobs | `python -m scripts.worker` (uma passada) e `python -m scripts.sync_cbo` | Pronto |
| Banco | PostgreSQL + PostGIS | RDS PostgreSQL Multi-AZ → Aurora | PostgreSQL Flexible Server | Cloud SQL → AlloyDB | `DATABASE_URL=postgresql://...` | Pronto |
| Fotos e documentos privados | MinIO | S3 + KMS | Blob Storage¹ | Cloud Storage (modo interoperável) | `STORAGE=s3`, `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` (vazio `S3_ENDPOINT` = AWS) | Pronto |
| Portal web | Caddy | S3 + CloudFront | Static Web Apps | Firebase Hosting / Cloud CDN | `npm run build` em `empresa-web` | Pronto |
| DNS, CDN e proteção | Cloudflare (grátis) | Route 53, CloudFront, WAF, Shield | Front Door + WAF | Cloud DNS, Cloud Armor | fora do código | — |
| Segredos | `.env` no servidor | Secrets Manager + KMS | Key Vault | Secret Manager | variáveis de ambiente (as três injetam como env) | Pronto |
| E-mail transacional | — | **Amazon SES** | ACS Email² | SendGrid² | `EMAIL_PROVEDOR=ses` (ou `resend` + `RESEND_API_KEY`) | Pronto |
| WhatsApp Business | Meta Cloud API direta | End User Messaging Social | Communication Services | (parceiro) | `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_VERIFY_TOKEN` (Meta direta) | Pronto (Meta direta) |
| IA (assistente, CBO) | — | Bedrock² | AI Foundry² | **Gemini** (API do Google) / Vertex AI² | `GEMINI_API_KEY` (ou `LLM_API_KEY` do Claude) | Pronto (API direta) |
| Biometria / prova de vida | CompreFace (só comparação) | Rekognition + Textract | Azure AI Face (acesso limitado) | parceiro (unico, idwall, BigID, Serpro) | `KYC_MODO=provedor`, `KYC_API_URL`, `KYC_API_KEY` em `services/kyc.py` | Ponto de integração pronto; plugar o provedor |
| Pagamentos (Pix, boleto, cartão, split) | — | — | — | — | `PAGAMENTOS_PROVEDOR=asaas`, `ASAAS_API_KEY` | Cobrança pronta; repasse/split a plugar |
| Erros do app e da API | GlitchTip | Sentry (SaaS) | Sentry / App Insights | Sentry / Error Reporting | `SENTRY_DSN`, `AMBIENTE` (sem dados pessoais) | Pronto |
| Logs e métricas | Grafana + Prometheus + Loki | CloudWatch, X-Ray | Azure Monitor, App Insights | Cloud Logging, Monitoring | logs em stdout (as três coletam sozinhas) | Pronto |
| Painéis de negócio | Metabase | QuickSight | Power BI | Looker Studio | leem o PostgreSQL (réplica de leitura na Fase 2) | Metabase no compose |
| Disponibilidade | Uptime Kuma | CloudWatch Synthetics | App Insights availability | Uptime checks | monitorar `GET /` da API | Uptime Kuma no compose |
| Infra como código | OpenTofu | Terraform / CDK | Bicep / Terraform | Terraform | — | A fazer |

¹ Azure Blob não fala o protocolo S3; para usar Azure, adicione um backend Blob em `services/storage.py` (as funções são só três: `salvar`, `url_assinada`, `ler`). ² Exige um adaptador simples no serviço correspondente (`services/email.py` ou `services/ai.py`); a API direta já funciona em qualquer nuvem.

---

## 2. Ferramentas pagas: o que contratar, quando e como

### Pagamentos (obrigatório antes de lançar)
- **O quê**: provedor com Pix QR dinâmico, boleto, cartão, **custódia e split** (dividir o valor entre colaborador e BiKô Aí). Opções: Asaas (integração escrita), Pagar.me, Mercado Pago, Efí.
- **Por quê**: guardar dinheiro de terceiros na conta da empresa pode exigir autorização do Banco Central; o split do provedor resolve.
- **Como ligar**: `PAGAMENTOS_PROVEDOR=asaas`, `ASAAS_API_KEY`, `WEBHOOK_SECRET`; aponte o webhook do provedor para `https://api.SEU_DOMINIO/webhooks/pagamento`.
- **Falta no código**: a transferência do repasse ao colaborador (hoje registra no log em `services/contratos.py::liberar_repasse`).
- **Custo**: por transação; negocie com volume e incentive o Pix.

### WhatsApp Business (Meta)
Não se compra "a API do WhatsApp": a empresa cria a conta na Meta e paga por mensagem.
1. Meta Business Suite: criar o portfólio e verificar a empresa (CNPJ, site).
2. Número exclusivo (fora do WhatsApp comum) e nome de exibição aprovado.
3. Criar a conta WABA (direto na Meta ou pelo console da nuvem/parceiro).
4. Aprovar templates: oferta de bico e avisos de pagamento (utilidade), código de acesso (autenticação). Marketing custa mais.
5. Webhook para `https://api.SEU_DOMINIO/webhooks/whatsapp` com `WHATSAPP_VERIFY_TOKEN`.
6. Só enviar para quem autorizou (opt-in), como pedem a Meta e a LGPD — o app já guarda a autorização por canal.
- **Onde conectar**: Meta Cloud API direta (mais barato, já no código) · AWS End User Messaging Social · Azure Communication Services · parceiros com painel e suporte em português (Zenvia, Blip, Twilio, Gupshup, 360dialog — cobram taxa extra).
- **Custo**: desde 01/07/2025 a Meta cobra por mensagem entregue, conforme a categoria e o país; confira a tabela oficial. O código já economiza: só avisa quem tem boa compatibilidade.

### Biometria e verificação de identidade
| Opção | Prova de vida | Selfie x documento | Observação |
|---|---|---|---|
| AWS Rekognition | Face Liveness | CompareFaces | Textract lê RG/CNH |
| Azure AI Face | Liveness (SDK mobile) | Verificação | Acesso limitado: pedir aprovação à Microsoft |
| unico, idwall, BigID | Sim | Sim + bases de CPF e antecedentes | Prontos para o Brasil |
| Serpro Datavalid | Não | Compara com a base oficial do governo | Consulta oficial |
| CompreFace (open source) | Não | Comparação self-hosted | Bom para o check-in, não substitui prova de vida |

Tudo passa por `services/kyc.py` (`analisar_cadastro` e `comparar_rosto`): implemente a chamada do provedor e use `KYC_MODO=provedor`. Biometria é **dado sensível** na LGPD: faça o relatório de impacto (RIPD).

### E-mail transacional
- **Amazon SES** (mais barato, já no código): `EMAIL_PROVEDOR=ses`, `SES_REGION=sa-east-1`, `EMAIL_FROM` com domínio verificado no SES; credenciais pelo papel do servidor ou `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`.
- **Resend** (simples): `EMAIL_PROVEDOR=resend`, `RESEND_API_KEY`.
- Configure SPF, DKIM e DMARC do domínio para não cair no spam.

### IA (Gemini)
- `GEMINI_API_KEY` (crie em aistudio.google.com/apikey), modelo `GEMINI_MODELO=gemini-3.5-flash-lite`.
- Cobrança por uso (tokens). O código já economiza: regras e respostas fixas primeiro, IA só quando precisa.
- Na Fase 2 em Google Cloud, a mesma família de modelos está no Vertex AI (contrato e faturamento da nuvem).

### Erros e monitoramento
- **Sentry** (SaaS, pago a partir de certo volume) ou **GlitchTip** (open source, mesmo protocolo): `SENTRY_DSN=...`, `AMBIENTE=producao`. O código não envia CPF, corpo das requisições nem identidade do usuário.

### Lojas e build dos apps
- Google Play Console: US$ 25 uma vez (prefira conta de empresa, com CNPJ). Apple Developer: US$ 99/ano (como organização, precisa do D-U-N-S).
- Expo EAS: build na nuvem (iPhone sem Mac) e atualizações rápidas; plano grátis ou mensal.

---

## 3. Arquitetura da Fase 2 por nuvem (resumo)

**AWS (sa-east-1)**: ECS Fargate (2 tarefas pequenas da API + 1 do worker) · EventBridge Scheduler · SQS · RDS PostgreSQL Multi-AZ (PostGIS) · ElastiCache · S3 privado + KMS · S3 + CloudFront (portal) · Route 53, ALB, WAF, Shield · Secrets Manager · SES · End User Messaging Social · Rekognition + Textract · Bedrock · CloudWatch, X-Ray, CloudTrail, GuardDuty · DMS → S3 → Athena/Redshift → QuickSight · GitHub Actions → ECR → ECS. Ative o **AWS Budgets** com alerta de custo no primeiro dia.

**Azure (Brazil South)**: Container Apps + Jobs · Service Bus, Event Grid · PostgreSQL Flexible Server · Managed Redis · Blob Storage · Static Web Apps · Front Door + WAF · Key Vault, Entra ID · Communication Services (WhatsApp, e-mail) · Notification Hubs · AI Face + Document Intelligence · AI Foundry · Azure Monitor · Fabric → Power BI. Ponto forte para vender a redes de supermercado e hospitais que já usam Microsoft.

**Google Cloud (southamerica-east1)**: Cloud Run + Run Jobs · Cloud Scheduler · Pub/Sub, Cloud Tasks · Cloud SQL (AlloyDB ao crescer) · Memorystore · Cloud Storage · Firebase Hosting · Cloud Armor · Secret Manager · SendGrid + FCM · biometria por parceiro · Vertex AI (Gemini) · Datastream → BigQuery → Looker Studio. Menor esforço de operação; WhatsApp, e-mail e biometria ficam com terceiros.

---

## 4. Custos por fase (ordem de grandeza, R$/mês, sem impostos)

| Item | Fase 1 · piloto BH | Fase 2 · algumas cidades | Fase 3 · nacional |
|---|---|---|---|
| Infraestrutura | R$ 150 a R$ 800 | R$ 2 mil a R$ 8 mil | R$ 20 mil a R$ 80 mil+ |
| Observabilidade e segurança | grátis (open source) | R$ 300 a R$ 2 mil | R$ 3 mil a R$ 15 mil |
| Analytics e BI | grátis (Metabase) | R$ 300 a R$ 2 mil | R$ 5 mil a R$ 30 mil |

Os que mais crescem com o uso: pagamentos, WhatsApp, biometria, IA, seguro e kits. Use as calculadoras oficiais com o volume real antes de decidir.

---

## 5. Migração da Fase 1 para a nuvem, sem parar o serviço
1. Escrever a infraestrutura em Terraform/OpenTofu ainda na Fase 1.
2. Trocar MinIO por S3/Cloud Storage (mesma interface: só muda `S3_ENDPOINT` e credenciais) e copiar os arquivos (`mc mirror`).
3. Criar o banco gerenciado, replicar do servidor atual e trocar de madrugada (`DATABASE_URL`).
4. Subir API e worker como contêineres gerenciados e apontar o DNS.
5. Manter o servidor antigo uma semana como reserva e desligar.

## 6. Checklist para vender o projeto (due diligence técnica)
| Item | Situação |
|---|---|
| Código em repositório, com histórico e testes automáticos | Pronto: 40 testes no backend + checagem de tipos do portal e do app no GitHub Actions |
| Documentação de produto, regras e arquitetura | Pronto: [README](../README.md), este documento e os PDFs em [docs/pdf/](pdf/) |
| Infraestrutura reproduzível | Docker e Fase 1 prontos ([infra/fase1/](../infra/fase1/)); IaC a fazer |
| Segurança e LGPD | Base pronta (links assinados, exclusão de conta, 2FA, sem dados pessoais no Sentry); falta RIPD, DPO e pentest |
| Métricas de negócio | Metabase na Fase 1; montar os painéis durante o piloto |
| Contratos: pagamento, seguro, WhatsApp, biometria | A contratar |
| Marca no INPI e código registrado na empresa | A fazer |
