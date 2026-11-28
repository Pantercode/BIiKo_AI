# Fase 1 · Validar e vender (open source)

Coloca o BiKô Aí no ar em **um servidor no Brasil**, com custo fixo baixo e sem prender o projeto a nenhum fornecedor. É a versão para o piloto em BH, para demonstrar a investidores e para entregar a quem comprar: roda em qualquer nuvem depois. Detalhes e justificativas: seção 3 de [docs/pdf/BikoAi_Infraestrutura_Nuvem_v1.0.pdf](../../docs/pdf/BikoAi_Infraestrutura_Nuvem_v1.0.pdf).

## O que sobe

| Serviço | Ferramenta (licença) | Endereço |
|---|---|---|
| Portal das empresas + links públicos | React compilado, servido pelo Caddy (Apache 2.0) | `https://SEU_DOMINIO` |
| API | FastAPI (este repositório) | `https://api.SEU_DOMINIO` |
| Worker: prazos a cada 10 min, robô D-1 da CBO e robô de conhecimento | este repositório | interno |
| Banco | PostgreSQL 16 + PostGIS | interno |
| Fotos e documentos (privados, links assinados) | MinIO (AGPL), compatível com S3 | `https://arquivos.SEU_DOMINIO` |
| Painéis de negócio | Metabase (AGPL) | `https://painel.SEU_DOMINIO` |
| Aviso de queda | Uptime Kuma (MIT) | `https://status.SEU_DOMINIO` |
| HTTPS automático | Caddy (Let's Encrypt) | — |
| Backup diário do banco (guarda 14 dias) | `pg_dump` | volume `backups` |

## Passo a passo

1. **Servidor**: uma VPS no Brasil (ex.: 4 GB de RAM, 2 vCPU, 80 GB) com Ubuntu e Docker instalado. Libere só as portas 80 e 443 no firewall; acesso SSH só por chave.
2. **Domínio e DNS**: registre o domínio no Registro.br e use o Cloudflare (plano grátis) como DNS. Crie registros A para `@`, `www`, `api`, `arquivos`, `painel` e `status` apontando para o IP do servidor.
3. **Configuração**:
   ```bash
   git clone <seu repositório> bikoai && cd bikoai
   cp backend/.env.example backend/.env        # Gemini, Asaas, WhatsApp, e-mail, SECRET_KEY...
   cp infra/fase1/.env.exemplo infra/fase1/.env # domínio e senhas
   ```
4. **Subir**: `cd infra/fase1 && docker compose up -d --build`
5. **Dados iniciais** (uma vez): `docker compose exec api python -m scripts.sync_cbo` (baixa as ~2.600 profissões). Crie o primeiro usuário admin com `docker compose exec api python -c "..."` ou pelo seed em homologação.
6. **Metabase**: abra `painel.SEU_DOMINIO`, crie o login e conecte ao banco (host `banco`, base `bikoai`, usuário `bikoai`). Monte os painéis do piloto: empresas ativas, diárias por semana, valor movimentado, taxa de falta e de recontratação (é o que investidores pedem, seção 28 da documentação).
7. **Uptime Kuma**: abra `status.SEU_DOMINIO` e cadastre o monitor de `https://api.SEU_DOMINIO/` com aviso por e-mail ou Telegram.
8. **App**: em `mobile/eas.json`, troque `EXPO_PUBLIC_API_URL` para `https://api.SEU_DOMINIO` e gere os apps com `npx eas-cli@latest build`.

## Boas práticas que valem desde já
- **Backup fora do servidor**: o backup diário fica num volume do próprio servidor; copie para fora (ex.: `rclone` para outro provedor) e **teste a restauração** uma vez por mês: `pg_restore -d bikoai arquivo.dump`.
- Atualizações automáticas de segurança do Ubuntu (`unattended-upgrades`).
- Senhas e chaves só nos `.env` (nunca no Git).
- Erros: crie uma conta gratuita no GlitchTip (open source, também pode rodar no servidor) ou no Sentry e coloque o endereço em `SENTRY_DSN`; dados pessoais não são enviados.

## Continua pago mesmo na Fase 1
Servidor, provedor de pagamento (por transação), WhatsApp Business (por mensagem), e-mail transacional, biometria (por verificação), contas das lojas e Gemini (por uso). Veja [docs/infraestrutura.md](../../docs/infraestrutura.md).

## Quando migrar para a Fase 2 (nuvem gerenciada)
Quando precisar de alta disponibilidade (mais de uma cidade, clientes grandes). A troca não exige reescrever nada: MinIO vira S3/Cloud Storage (mesma interface), o banco vai para um PostgreSQL gerenciado e a API/worker viram contêineres gerenciados. Roteiro na seção 15 do PDF e em [docs/infraestrutura.md](../../docs/infraestrutura.md).
