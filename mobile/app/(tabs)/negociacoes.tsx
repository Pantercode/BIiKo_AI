import { useState } from "react";
import { Text, View } from "react-native";
import { api, brl } from "../../src/api";
import { useDados } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { Aviso, Botao, Campo, Cartao, Esqueleto, Selo, Stepper, Tela, toque, Vazio } from "../../src/ui";

const STATUS: Record<string, [string, "azul" | "verde" | "cinza" | "amarelo"]> = {
  aberta: ["Aberta", "azul"], aceita: ["Fechado", "verde"], recusada: ["Recusada", "cinza"], expirada: ["Expirada", "cinza"],
};

function Proposta({ p, aoMudar }: { p: any; aoMudar: () => void }) {
  const [valor, setValor] = useState(Number(p.valor_atual));
  const [just, setJust] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const anunciado = Number(p.diaria_anunciada);

  async function agir(caminho: string, body?: unknown) {
    setErro(null);
    setOcupado(true);
    try {
      await api(`/propostas/${p.id}/${caminho}`, { method: "POST", body });
      toque("sucesso");
      aoMudar();
    } catch (e: any) {
      toque("erro");
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }

  const [rotulo, cor] = STATUS[p.status] ?? [p.status, "cinza"];
  return (
    <Cartao>
      <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
        <View style={{ flex: 1 }}>
          <Selo texto={p.status === "aberta" && p.sua_vez ? "Sua vez" : rotulo} cor={p.status === "aberta" && p.sua_vez ? "amarelo" : cor} />
          <Text style={{ fontFamily: fontes.semi, fontSize: 15, color: cores.texto, marginTop: 6 }}>{p.vaga}</Text>
          <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.texto2 }}>Anunciado: {brl(anunciado)}</Text>
        </View>
        <View style={{ alignItems: "flex-end" }}>
          <Text style={{ fontFamily: fontes.marca, fontSize: 18, color: cores.texto }}>{brl(p.valor_atual)}</Text>
          <Text style={{ fontFamily: fontes.normal, fontSize: 11, color: cores.texto2 }}>por dia</Text>
        </View>
      </View>
      {p.lances.length > 1 && (
        <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.texto2, marginTop: 8 }}>
          {p.lances.map((l: any) => `${l.autor === "colaborador" ? "Você" : "Empresa"} ${brl(l.valor)}`).join("  →  ")}
        </Text>
      )}
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {p.status === "aberta" && p.sua_vez && (
        <View style={{ gap: 10, marginTop: 14 }}>
          <Botao titulo={`Aceitar ${brl(p.valor_atual)}`} aoTocar={() => agir("aceitar")} carregando={ocupado} />
          {p.rodadas_restantes > 0 && (
            <>
              <Stepper valor={valor} aoMudar={setValor} min={anunciado * 0.7} max={anunciado * 2.5} rotulo={`${p.rodadas_restantes} contraproposta(s) restante(s)`} />
              {valor > anunciado && <Campo rotulo="Por que você pede mais?" value={just} onChangeText={setJust} multiline placeholder="Ex.: levo minhas facas, tenho curso de confeitaria" />}
              <Botao titulo={`Contrapropor ${brl(valor)}`} tipo="secundario" desativado={valor === Number(p.valor_atual)} aoTocar={() => agir("contraproposta", { valor, justificativa: just || null })} />
            </>
          )}
          <Botao titulo="Recusar" tipo="perigo" aoTocar={() => agir("recusar")} />
        </View>
      )}
      {p.status === "aberta" && !p.sua_vez && <Aviso>Aguardando a empresa responder (até 24 horas).</Aviso>}
    </Cartao>
  );
}

export default function Negociacoes() {
  const { dados, erro, recarregar, puxar, atualizando } = useDados(() => api<any[]>("/propostas/minhas"));
  return (
    <Tela titulo="Negociações" subtitulo="Acompanhe suas propostas." aoAtualizar={puxar} atualizando={atualizando}>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!dados ? <Esqueleto linhas={3} altura={100} /> : dados.length === 0 ? (
        <Vazio icone="swap-horizontal" titulo="Nenhuma negociação" texto="Nas vagas negociáveis você ajusta a diária com + e − e a empresa responde aqui." />
      ) : dados.map((p) => <Proposta key={p.id} p={p} aoMudar={recarregar} />)}
    </Tela>
  );
}
