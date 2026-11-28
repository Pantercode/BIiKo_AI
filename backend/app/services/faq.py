"""Respostas de especialista para as dúvidas mais comuns, sem depender de IA (vêm da documentação do negócio)."""
import re

from ..utils import normalizar

# (palavras que precisam aparecer todas, público, resposta). Público: "colaborador", "empresa" ou "ambos".
FAQ: list[tuple[list[str], str, str]] = [
    (["seguro"], "ambos",
     "Todo bico pago tem seguro de acidentes pessoais, do check-in ao check-out, sem custo para o colaborador. "
     "Em emergência, ligue 192 primeiro e depois registre em 'Preciso de ajuda': acidentes acionam a equipe do seguro na hora."),
    (["taxa"], "colaborador",
     "A taxa do BiKô Aí é de 12% sobre as diárias. Transporte e bônus vão 100% para você, sem taxa. "
     "A cada 100 bicos concluídos você ganha 4 bicos sem taxa."),
    (["comiss"], "ambos",
     "A comissão do BiKô Aí é de 12% sobre as diárias (com adicionais). Transporte e bônus vão 100% para o colaborador, sem taxa."),
    (["nivel"], "colaborador",
     "Seu nível vem da reputação: 40% nota das empresas, 25% comparecimento, 15% pontualidade, 10% não cancelar e "
     "10% experiência. Bronze abaixo de 60, Prata de 60 a 74, Ouro de 75 a 89 e Diamante com 90+ e 20 bicos. "
     "Quanto maior o nível, antes você recebe as ofertas."),
    (["diamante"], "colaborador",
     "Para virar Diamante: reputação 90+ e pelo menos 20 bicos. Chegue no horário, não falte, não cancele e capriche "
     "para ganhar boas notas."),
    (["reputac"], "colaborador",
     "A reputação soma: 40% nota das empresas, 25% comparecimento, 15% pontualidade (check-in até 15 min após o início), "
     "10% não cancelar bicos aceitos e 10% experiência."),
    (["falt"], "colaborador",
     "Se você não fizer check-in até 2 horas depois do início, conta como falta: a empresa é reembolsada e sua "
     "reputação cai. 3 faltas suspendem a conta por 15 dias."),
    (["cancel"], "colaborador",
     "Você pode cancelar, mas cancelar bico aceito pesa 10% na sua reputação. Se não puder ir, avise o quanto antes pelo app."),
    (["mei"], "ambos",
     "O colaborador atua como autônomo. Ser MEI é possível e ajuda na formalização. Para dúvidas trabalhistas ou fiscais, "
     "o ideal é falar com um contador."),
    (["chave", "pix"], "colaborador",
     "Para mudar sua chave Pix: Perfil > Pagamento e avisos > Chave Pix > Salvar. Ela é usada nos próximos repasses."),
    (["que horas"], "colaborador",
     "Chegue 15 minutos antes do horário de entrada, faça o check-in no local (foto da fachada e selfie) e procure o responsável."),
    (["uniforme", "proprio"], "colaborador",
     "Use sempre o kit BiKô Aí (camiseta e bota de segurança): ele faz parte da sua segurança e do seguro."),
    (["filho"], "colaborador",
     "Por segurança, não leve acompanhantes ao local do bico. Se tiver algum imprevisto, fale com a equipe pelo app."),
    (["mais horas"], "colaborador",
     "As horas são as combinadas na vaga. Horas a mais precisam ser registradas no check-out e confirmadas pelo responsável."),
    (["boleto"], "empresa",
     "Boleto só vale para serviços daqui a 3 dias úteis ou mais, por causa da compensação. Para datas próximas, use Pix "
     "(confirma na hora) ou cartão."),
    (["adiciona"], "empresa",
     "Adicionais sobre a diária: noturno (22h às 5h) +20% proporcional às horas, sábado +10%, domingo +25% e feriado +50% "
     "(vale o maior entre os três). O portal mostra o valor de cada dia ao publicar."),
    (["transporte"], "ambos",
     "O transporte é pago pela empresa e vai 100% para o colaborador: até 15 km, duas passagens de ônibus por dia; "
     "acima disso, uma estimativa de corrida por app com teto diário."),
    (["cancel"], "empresa",
     "Você pode cancelar a vaga em Início > vaga > Cancelar vaga enquanto ninguém começou a trabalhar. Os contratados são "
     "avisados para não ir; se o Pix já foi pago, o valor é estornado."),
    (["negoci"], "empresa",
     "Nas vagas negociáveis o profissional ajusta a diária de R$ 10 em R$ 10 (de 70% a 250% do anunciado) e precisa "
     "justificar quando pede mais. Você pode contratar, contrapropor (até 3 vezes) ou recusar; cada proposta vale 24 horas."),
    (["equipe"], "empresa",
     "Em Equipe você cadastra os responsáveis que recebem o link para conferir as fotos e assinar a chegada e a saída, "
     "e quem recebe as cobranças."),
    (["vinculo"], "empresa",
     "O BiKô Aí funciona como intermediação de autônomos por diária. Para evitar risco de vínculo, evite habitualidade com "
     "a mesma pessoa e consulte um advogado trabalhista para o seu caso."),
]


def responder(texto: str, publico: str) -> str | None:
    t = " " + re.sub(r"[^a-z0-9 ]", " ", normalizar(texto)) + " "
    for palavras, quem, resposta in FAQ:
        if quem not in (publico, "ambos"):
            continue
        if all((f" {p} " in t) if len(p) <= 3 else (p in t) for p in palavras):
            return resposta
    return None
