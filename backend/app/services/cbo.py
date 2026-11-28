"""Regras de classificação das profissões da CBO (seção 18)."""
from ..utils import normalizar

GRANDES_GRUPOS = {
    0: "Membros das forças armadas, policiais e bombeiros militares",
    1: "Membros superiores do poder público, dirigentes de organizações de interesse público e de empresas, gerentes",
    2: "Profissionais das ciências e das artes",
    3: "Técnicos de nível médio",
    4: "Trabalhadores de serviços administrativos",
    5: "Trabalhadores dos serviços, vendedores do comércio em lojas e mercados",
    6: "Trabalhadores agropecuários, florestais e da pesca",
    7: "Trabalhadores da produção de bens e serviços industriais",
    8: "Trabalhadores da produção de bens e serviços industriais",
    9: "Trabalhadores em serviços de reparação e manutenção",
}

# Palavras que liberam negociação em grupos de preço fixo
EXCECOES_NEGOCIAVEIS = [
    "cuidador", "cozinheiro", "chefe de cozinha", "eletricista", "encanador", "pedreiro", "carpinteiro",
    "pintor", "confeiteiro", "padeiro", "soldador", "mecanico", "marceneiro", "bombeiro civil", "churrasqueiro",
    "bartender", "barman", "sushiman", "pizzaiolo", "motorista", "seguranca", "vigilante",
]

# Registro profissional exigido por palavra-chave
REGISTROS = [
    ("tecnico de enfermagem", "COREN"), ("auxiliar de enfermagem", "COREN"), ("enfermeiro", "COREN"),
    ("medico", "CRM"), ("farmaceutico", "CRF"), ("fisioterapeuta", "CREFITO"), ("nutricionista", "CRN"),
    ("contador", "CRC"), ("assistente social", "CRESS"), ("administrador", "CRA"), ("engenheiro", "CREA"),
    ("psicologo", "CRP"), ("radiologia", "CRTR"), ("dentista", "CRO"), ("cirurgiao-dentista", "CRO"),
    ("vigilante", "CNV"), ("advogado", "OAB"),
]


def registro_para(nome: str) -> str | None:
    n = normalizar(nome)
    for chave, reg in REGISTROS:
        if chave in n:
            return reg
    return None


def texto_busca(nome: str, familia: str | None = None) -> str:
    """Nome + família ('Cozinheiro geral' + 'Cozinheiros') para a busca achar plurais e sinônimos."""
    return normalizar(f"{nome} {familia or ''}")[:600]


def classificar_por_nome(nome: str) -> dict:
    """Profissão cadastrada por usuário (sem código CBO): classifica pelo nome."""
    n = normalizar(nome)
    registro = registro_para(nome)
    if registro:
        return {"grande_grupo": 2, "nivel": "especialista", "negociavel": True, "registro_exigido": registro, "ativo": True}
    if any(p in n for p in ("tecnico", "tecnologo")):
        return {"grande_grupo": 3, "nivel": "profissional", "negociavel": True, "registro_exigido": None, "ativo": True}
    negociavel = any(p in n for p in EXCECOES_NEGOCIAVEIS)
    return {"grande_grupo": 9, "nivel": "profissional" if negociavel else "ajudante", "negociavel": negociavel, "registro_exigido": None, "ativo": True}


def classificar(codigo: str, nome: str) -> dict:
    if not str(codigo)[0].isdigit():
        return classificar_por_nome(nome)
    grupo = int(str(codigo)[0])
    n = normalizar(nome)
    registro = registro_para(nome)
    if grupo == 0:
        return {"grande_grupo": 0, "nivel": "profissional", "negociavel": False, "registro_exigido": None, "ativo": False}
    if grupo == 2:
        return {"grande_grupo": 2, "nivel": "especialista", "negociavel": True, "registro_exigido": registro, "ativo": True}
    if grupo == 3:
        return {"grande_grupo": 3, "nivel": "profissional", "negociavel": True, "registro_exigido": registro, "ativo": True}
    negociavel = any(p in n for p in EXCECOES_NEGOCIAVEIS)
    return {
        "grande_grupo": grupo,
        "nivel": "profissional" if negociavel else "ajudante",
        "negociavel": negociavel,
        "registro_exigido": registro,
        "ativo": True,
    }
