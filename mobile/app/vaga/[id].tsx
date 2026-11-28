import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { Text, View } from "react-native";
import { api, brl, diaSemana } from "../../src/api";
import { useDados } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { Aviso, Botao, Campo, Cartao, Esqueleto, Linha, Secao, Selo, Stepper, Tela, toque } from "../../src/ui";

const TIPOS: Record<string, string> = { ajudante: "Ajudante (sem experiência)", profissional: "Já trabalhou na função", especialista: "Especialista com registro" };

export default function Vaga() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { dados: v, erro, recarregar } = useDados(() => api(`/vagas/${id}`), [id]);
  const checklist = useDados(() => api("/seguranca/status"));
  const liberado = checklist.dados?.pode_candidatar !== false;
  const [valor, setValor] = useState(0);
  const [just, setJust] = useState("");
  const [msg, setMsg] = useState<{ tipo: "erro" | "ok"; texto: string } | null>(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => { if (v) setValor(Number(v.diaria)); }, [v?.id]);

  if (erro) return <Tela voltar={() => router.back()}><Aviso tipo="erro">{erro}</Aviso></Tela>;
  if (!v) return <Tela voltar={() => router.back()}><Esqueleto linhas={4} /></Tela>;

  const anunciado = Number(v.diaria);
  const pedeMais = valor > anunciado;
  const total = valor * v.dias;
  const minha = v.minha_proposta;

  async function quero() {
    setMsg(null);
    setEnviando(true);
    try {
      const r = await api("/propostas", { body: { vaga_id: v.id, valor: v.negociavel ? valor : undefined, justificativa: pedeMais ? just : null } });
      toque("sucesso");
      if (r.contrato) {
        setMsg({ tipo: "ok", texto: "Bico garantido! Assim que a empresa pagar o Pix, você recebe a confirmação." });
        setTimeout(() => router.replace(`/bico/${r.contrato.id}`), 1200);
      } else {
        setMsg({ tipo: "ok", texto: "Proposta enviada! A empresa tem até 24 horas para responder." });
        recarregar();
      }
    } catch (e: any) {
      toque("erro");
      setMsg({ tipo: "erro", texto: e.message });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Tela
      titulo={v.titulo}
      subtitulo={TIPOS[v.tipo_colaborador]}
      voltar={() => router.back()}
      rodape={
        minha ? <Botao titulo="Ver minhas negociações" tipo="secundario" aoTocar={() => router.push("/negociacoes")} /> : !liberado ? (
          <View style={{ gap: 6 }}>
            <Text style={{ fontFamily: fontes.normal, color: cores.texto2, textAlign: "center", fontSize: 13 }}>
              Para pegar bicos, faça antes os treinamentos de segurança e boas práticas (uns 6 minutos).
            </Text>
            <Botao titulo="Fazer treinamentos para liberar" icone="school" aoTocar={() => router.push("/seguranca")} />
          </View>
        ) : (
          <View style={{ gap: 6 }}>
            <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
              <Text style={{ fontFamily: fontes.normal, color: cores.texto2 }}>Total por {v.dias} dia(s)</Text>
              <Text style={{ fontFamily: fontes.marca, color: cores.texto, fontSize: 16 }}>{brl(total)}</Text>
            </View>
            <Botao titulo={v.negociavel && valor !== anunciado ? `Propor ${brl(valor)} por dia` : "Quero esse bico"} aoTocar={quero} carregando={enviando}
              desativado={pedeMais && just.trim().length < 15} />
          </View>
        )
      }
    >
      <View style={{ flexDirection: "row", gap: 6, marginTop: 10 }}>
        {v.urgente && <Selo texto="Urgente" cor="amarelo" />}
        <Selo texto={v.negociavel ? "Negociável" : "Preço fixo"} cor={v.negociavel ? "azul" : "cinza"} />
      </View>
      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
      <Secao>
        <Linha icone="location" titulo={v.cidade} subtitulo={v.distancia_km !== null ? `${String(v.distancia_km).replace(".", ",")} km de casa` : v.endereco ?? undefined} />
        <Linha icone="calendar" cor="#7C5CFF" titulo={diaSemana(v.data_inicio)} subtitulo={`${v.dias} dia(s) · ${v.hora_inicio} · ${v.horas_por_dia}h por dia`} />
        <Linha icone="person" cor={cores.verde} titulo="Experiência" valor={v.experiencia_meses ? `${v.experiencia_meses} meses` : "Não precisa"} ultimo={!v.registro_exigido} />
        {v.registro_exigido && <Linha icone="ribbon" cor={cores.laranja} titulo="Registro exigido" valor={v.registro_exigido} ultimo />}
      </Secao>
      {(v.atividades || v.requisitos || v.epi_extra) && (
        <Secao titulo="O que você vai fazer">
          <View style={{ padding: 14, gap: 8 }}>
            {v.atividades && <Text style={{ fontFamily: fontes.normal, color: cores.texto }}>{v.atividades}</Text>}
            {v.requisitos && <Text style={{ fontFamily: fontes.normal, color: cores.texto2 }}>Precisa saber: {v.requisitos}</Text>}
            {v.epi_extra && <Text style={{ fontFamily: fontes.normal, color: cores.texto2 }}>Fornecido no local: {v.epi_extra}</Text>}
          </View>
        </Secao>
      )}
      <Secao titulo="Sua diária">
        <View style={{ padding: 16 }}>
          {v.negociavel && !minha ? (
            <>
              <Stepper valor={valor} aoMudar={setValor} min={anunciado * 0.7} max={anunciado * 2.5} rotulo={valor === anunciado ? "Valor anunciado" : `${valor > anunciado ? "+" : ""}${brl(valor - anunciado)} do anunciado`} />
              <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.texto2, textAlign: "center", marginTop: 8 }}>Toque em − ou + para ajustar de R$ 10 em R$ 10.</Text>
              {pedeMais && <View style={{ marginTop: 14 }}><Campo rotulo="Por que você pede mais?" value={just} onChangeText={setJust} multiline placeholder="Ex.: tenho especialização em UTI e 8 anos de plantão" ajuda={`${just.trim().length}/15 caracteres no mínimo. Não coloque telefone nem links.`} /></View>}
            </>
          ) : (
            <Text style={{ fontFamily: fontes.marca, fontSize: 24, color: cores.texto, textAlign: "center" }}>{brl(minha ? minha.valor_atual : anunciado)}</Text>
          )}
        </View>
      </Secao>
      {v.simulacao && (
        <Secao titulo="Quanto você recebe (estimativa)" rodape={v.simulacao.resumo || undefined}>
          <Linha titulo="Diárias com adicionais" valor={brl(v.simulacao.total_diarias)} />
          <Linha titulo="Transporte (pago pela empresa)" valor={brl(v.simulacao.transporte)} />
          <Linha titulo="Taxa BiKô Aí" valor={`− ${brl(v.simulacao.comissao)}`} />
          {Number(v.simulacao.desconto_kit) > 0 && <Linha titulo="Kit (só no 1º bico)" valor={`− ${brl(v.simulacao.desconto_kit)}`} />}
          <Linha titulo="Você recebe" valor={brl(v.simulacao.liquido_colaborador)} ultimo />
        </Secao>
      )}
      <Cartao estilo={{ gap: 4 }}>
        <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Pagamento garantido</Text>
        <Text style={{ fontFamily: fontes.normal, color: cores.texto2, fontSize: 13 }}>A empresa paga o Pix antes. Você recebe em até 2 dias úteis.</Text>
        <Text style={{ fontFamily: fontes.semi, color: cores.texto, marginTop: 8 }}>Você está segurado</Text>
        <Text style={{ fontFamily: fontes.normal, color: cores.texto2, fontSize: 13 }}>Do check-in ao check-out.</Text>
      </Cartao>
    </Tela>
  );
}
