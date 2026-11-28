"""Dados de demonstração (fictícios) para testar os dois apps localmente.

Uso: python -m scripts.seed
Contas criadas (senha de todas: bikoai123):
  admin@bikoai.dev      equipe BiKô Aí
  empresa@bikoai.dev    Supermercado Bom Preço (empresa)
  ana@bikoai.dev        Ana Souza (colaboradora com checklist completo)
"""
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.db import SessionLocal
from app.main import preparar_banco
from app.models import (
    Assinatura, Avaliacao, Contrato, Dispositivo, Documento, EntregaEpi, FreelancerOcupacao, Ocorrencia, Presenca,
    Responsavel, Treinamento, TreinamentoConcluido, Usuario, Vaga,
)
from app.security import hash_senha
from app.services import contratos, negotiation, storage
from app.utils import agora, token_url

SENHA = "bikoai123"
CENTRO_BH = (-19.9191, -43.9386)


def usuario(db, **kw) -> Usuario:
    u = db.scalar(select(Usuario).where(Usuario.email == kw["email"]))
    if u:
        return u
    u = Usuario(senha_hash=hash_senha(SENHA), status="ativo", **kw)
    db.add(u)
    db.flush()
    db.add(Dispositivo(usuario_id=u.id, device_id="web", confiavel=True))
    return u


def main() -> None:
    preparar_banco()
    try:
        from scripts import sync_cbo

        print("Robô da CBO:", sync_cbo.executar())
    except Exception as e:  # sem internet: fica a amostra
        print(f"Robô da CBO indisponível ({e}); usando a amostra de profissões.")
    with SessionLocal() as db:
        usuario(db, tipo="admin", nome="Equipe BiKô Aí", email="admin@bikoai.dev", whatsapp="31900000000")
        emp = usuario(
            db, tipo="empresa", pessoa="PJ", nome="Carla Mendes", nome_fantasia="Supermercado Bom Preço",
            razao_social="Bom Preço Comércio de Alimentos Ltda", cnpj="11222333000181", email="empresa@bikoai.dev",
            whatsapp="31911111111", cidade="Belo Horizonte", uf="MG", cep="30130000", endereco="Av. Afonso Pena",
            numero="1000", lat=CENTRO_BH[0], lng=CENTRO_BH[1], forma_pagamento_pref="pix",
        )
        ana = usuario(
            db, tipo="colaborador", nome="Ana Souza", email="ana@bikoai.dev", whatsapp="31922222222", cpf="52998224725",
            cidade="Belo Horizonte", lat=-19.9245, lng=-43.9352, raio_km=15, chave_pix="ana@bikoai.dev",
            termo_aceito_em=agora(), kit_saldo=Decimal("40"), tamanho_camiseta="M", numero_bota=37,
            turnos=["manha", "tarde", "noite", "madrugada"],
        )
        db.flush()
        if not ana.ocupacoes:
            ana.ocupacoes.append(FreelancerOcupacao(ocupacao_codigo="521125", experiencia_meses=12))
            ana.ocupacoes.append(FreelancerOcupacao(ocupacao_codigo="513205", experiencia_meses=24, diaria_minima=Decimal("200")))
        for t in db.scalars(select(Treinamento).where(Treinamento.obrigatorio.is_(True))):
            if not db.scalar(select(TreinamentoConcluido).where(TreinamentoConcluido.usuario_id == ana.id, TreinamentoConcluido.treinamento_id == t.id)):
                db.add(TreinamentoConcluido(usuario_id=ana.id, treinamento_id=t.id))
        if not db.scalar(select(EntregaEpi).where(EntregaEpi.usuario_id == ana.id)):
            db.add(EntregaEpi(
                usuario_id=ana.id, itens=["2 camisetas BiKô Aí", "Bota de segurança com CA"], tamanho_camiseta="M",
                numero_bota=37, endereco_entrega="Rua da Bahia, 500 - Centro, BH", status="entregue", recebido_em=agora(),
            ))
        if not db.scalar(select(Responsavel).where(Responsavel.empresa_id == emp.id)):
            db.add(Responsavel(empresa_id=emp.id, nome="Roberto Lima", email="gerente@bikoai.dev", whatsapp="31933333333"))
        if not db.scalar(select(Vaga).where(Vaga.empresa_id == emp.id)):
            hoje = agora().date()
            db.add_all([
                Vaga(empresa_id=emp.id, ocupacao_codigo="421125", titulo="Operador de caixa", tipo_colaborador="ajudante",
                     atividades="Atender clientes no caixa", data_inicio=hoje + timedelta(days=3), dias=3, hora_inicio="08:00",
                     horas_por_dia=8, pessoas=2, diaria=Decimal("140"), modo_preco="fixo", lat=CENTRO_BH[0], lng=CENTRO_BH[1],
                     endereco="Av. Afonso Pena, 1000"),
                Vaga(empresa_id=emp.id, ocupacao_codigo="521125", titulo="Repositor de hortifrúti", tipo_colaborador="ajudante",
                     atividades="Repor hortifrúti e organizar gôndolas", requisitos="Carregar até 20 kg", data_inicio=hoje + timedelta(days=2),
                     dias=2, hora_inicio="07:00", horas_por_dia=8, pessoas=1, diaria=Decimal("150"), modo_preco="fixo",
                     lat=CENTRO_BH[0], lng=CENTRO_BH[1], endereco="Av. Afonso Pena, 1000"),
                Vaga(empresa_id=emp.id, ocupacao_codigo="513205", titulo="Cozinheiro para evento", tipo_colaborador="profissional",
                     experiencia_meses=6, atividades="Preparar refeições para 80 pessoas", epi_extra="Luva térmica fornecida no local",
                     data_inicio=hoje + timedelta(days=4), dias=1, hora_inicio="18:00", horas_por_dia=8, pessoas=1,
                     diaria=Decimal("260"), modo_preco="negociavel", urgente=True, lat=CENTRO_BH[0], lng=CENTRO_BH[1],
                     endereco="Av. Afonso Pena, 1000"),
            ])
        db.commit()
        if not db.scalar(select(Contrato.id)):
            historia(db, emp, ana)
    print(f"Pronto! Contas: admin@bikoai.dev, empresa@bikoai.dev, ana@bikoai.dev, bruno@bikoai.dev (senha {SENHA})")


def historia(db, emp: Usuario, ana: Usuario) -> None:
    """Contratos em todas as etapas, para cada tela ter o que mostrar."""
    hoje = agora().date()
    vagas = {v.titulo: v for v in db.scalars(select(Vaga).where(Vaga.empresa_id == emp.id))}

    bruno = usuario(
        db, tipo="colaborador", nome="Bruno Lima", email="bruno@bikoai.dev", whatsapp="31944444444", cpf="39053344705",
        cidade="Belo Horizonte", lat=-19.9300, lng=-43.9400, raio_km=20, chave_pix="bruno@bikoai.dev",
        termo_aceito_em=agora(), kit_saldo=Decimal("40"),
    )
    db.flush()
    db.add(EntregaEpi(usuario_id=bruno.id, itens=["2 camisetas BiKô Aí", "Bota de segurança com CA"], tamanho_camiseta="G",
                      numero_bota=42, endereco_entrega="Rua Padre Eustáquio, 1200 - BH", status="pedido"))

    # 1) Contrato já pago e repassado (bico da semana passada), com avaliação 5
    passado = Vaga(empresa_id=emp.id, ocupacao_codigo="521125", titulo="Repositor (inventário)", data_inicio=hoje + timedelta(days=6),
                   dias=1, hora_inicio="08:00", horas_por_dia=8, pessoas=1, diaria=Decimal("150"), lat=CENTRO_BH[0], lng=CENTRO_BH[1],
                   endereco="Av. Afonso Pena, 1000")
    db.add(passado)
    db.flush()
    c1 = contratos.criar(db, passado, ana, Decimal("150"))
    contratos.confirmar_pagamento(db, c1)
    inicio = datetime.combine(hoje - timedelta(days=6), datetime.min.time()).replace(hour=8)
    c1.inicio_servico, c1.fim_servico = inicio, inicio + timedelta(hours=8)
    c1.detalhe_dias = [{**c1.detalhe_dias[0], "data": inicio.date().isoformat(), "inicio": inicio.isoformat(), "fim": c1.fim_servico.isoformat()}]
    c1.pix_pago_em = inicio - timedelta(days=1)
    p1 = Presenca(contrato_id=c1.id, checkin_em=inicio - timedelta(minutes=10), checkin_lat=CENTRO_BH[0], checkin_lng=CENTRO_BH[1],
                  checkin_distancia_m=12, checkout_em=c1.fim_servico, horas_validadas=8.0)
    db.add(p1)
    db.flush()
    for momento in ("chegada", "saida"):
        db.add(Assinatura(contrato_id=c1.id, presenca_id=p1.id, momento=momento, token=token_url(), status="confirmada",
                          responsavel_nome="Roberto Lima", assinada_em=inicio, hash="0" * 64))
    c1.status = "concluido"
    passado.status = "encerrada"
    contratos.liberar_repasse(db, c1)
    c1.repasse_feito_em = inicio + timedelta(days=1)
    db.add(Avaliacao(contrato_id=c1.id, autor_id=emp.id, avaliado_id=ana.id, nota=5, comentario="Pontual e caprichosa."))

    # 2) Em andamento agora: Ana fez check-in no hortifrúti; o responsável tem um link para assinar a chegada
    horti = vagas["Repositor de hortifrúti"]
    c2 = contratos.criar(db, horti, ana, horti.diaria)
    contratos.confirmar_pagamento(db, c2)
    agora_ = agora()
    c2.inicio_servico = agora_ - timedelta(hours=1)
    c2.detalhe_dias = [
        {**d, "inicio": (agora_ - timedelta(hours=1) + timedelta(days=i)).isoformat(),
         "fim": (agora_ + timedelta(hours=7) + timedelta(days=i)).isoformat()}
        for i, d in enumerate(c2.detalhe_dias)
    ]
    p2 = Presenca(contrato_id=c2.id, checkin_em=agora_ - timedelta(minutes=55), checkin_lat=CENTRO_BH[0], checkin_lng=CENTRO_BH[1], checkin_distancia_m=18)
    db.add(p2)
    db.flush()
    db.add(Assinatura(contrato_id=c2.id, presenca_id=p2.id, momento="chegada", token="demo-chegada-ana"))
    c2.status = "em_andamento"

    # 3) Aguardando Pix: Bruno no caixa (a empresa vê a contagem regressiva)
    caixa = vagas["Operador de caixa"]
    contratos.criar(db, caixa, bruno, caixa.diaria)

    # 4) Negociação esperando a empresa: Ana pede R$ 290 no cozinheiro (anunciado R$ 260), com justificativa
    cozinha = vagas["Cozinheiro para evento"]
    prop = negotiation.nova_proposta(cozinha, ana.id, Decimal("290"), "Levo minhas facas e tenho curso de cozinha industrial", agora())
    db.add(prop)

    # 5) Cadastro esperando aprovação no painel admin
    novo = Usuario(tipo="colaborador", nome="Carla Ramos", email="carla@bikoai.dev", whatsapp="31955555555", cpf="11144477735",
                   status="em_analise", cidade="Belo Horizonte", kit_saldo=Decimal("40"), nascimento=hoje.replace(year=hoje.year - 30))
    db.add(novo)
    db.flush()
    for tipo in ("selfie", "doc_frente"):
        db.add(Documento(usuario_id=novo.id, tipo=tipo, caminho=storage.salvar(PNG_DEMO, f"{tipo}-demo")))

    # 6) Uma ocorrência leve
    db.add(Ocorrencia(usuario_id=ana.id, contrato_id=c2.id, tipo="local_inseguro", gravidade="baixa",
                      descricao="Piso molhado perto da câmara fria, sem placa.", status="aberta"))
    db.commit()


# 1x1 pixel PNG (cinza), só para o painel ter imagens de exemplo
PNG_DEMO = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c63f8cfc0f01f0005000201b3a0e3e60000000049454e44ae426082"
)


if __name__ == "__main__":
    main()
