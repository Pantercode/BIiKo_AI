import Ionicons from "@expo/vector-icons/Ionicons";
import { router } from "expo-router";
import { useState } from "react";
import { Text, View } from "react-native";
import { api, brl } from "../src/api";
import { useDados, useSessao } from "../src/sessao";
import { cores, fontes } from "../src/tema";
import { Aviso, Botao, Campo, Cartao, Chips, Esqueleto, Linha, Secao, Stepper, Tela, toque } from "../src/ui";

const TAMANHOS = ["PP", "P", "M", "G", "GG", "XG"].map((t) => ({ valor: t, rotulo: t }));

function Item({ feito, titulo, sub }: { feito: boolean; titulo: string; sub?: string }) {
  return (
    <View style={{ flexDirection: "row", gap: 12, alignItems: "center", paddingVertical: 10 }}>
      <Ionicons name={feito ? "checkmark-circle" : "ellipse-outline"} size={24} color={feito ? cores.verde : "#B7BDCC"} />
      <View style={{ flex: 1 }}>
        <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>{titulo}</Text>
        {sub && <Text style={{ fontFamily: fontes.normal, color: cores.texto2, fontSize: 12 }}>{sub}</Text>}
      </View>
    </View>
  );
}

export default function Seguranca() {
  const { usuario, atualizar } = useSessao();
  const st = useDados(() => api("/seguranca/status"));
  const tr = useDados(() => api<any[]>("/seguranca/treinamentos"));
  const kit = useDados(() => api("/seguranca/kit"));
  const [tam, setTam] = useState("M");
  const [bota, setBota] = useState(39);
  const [end, setEnd] = useState("");
  const [pix, setPix] = useState(usuario?.chave_pix ?? "");
  const [msg, setMsg] = useState<{ tipo: "erro" | "ok"; texto: string } | null>(null);

  async function fazer(fn: () => Promise<unknown>, ok: string) {
    setMsg(null);
    try {
      await fn();
      toque("sucesso");
      setMsg({ tipo: "ok", texto: ok });
      st.recarregar();
      kit.recarregar();
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  const s = st.dados;
  return (
    <Tela titulo="Antes do 1º bico" subtitulo="Uns 6 minutos e você já pode pegar bicos." voltar={() => router.back()}>
      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
      {!s ? <Esqueleto /> : (
        <Cartao>
          <Item feito={s.termo} titulo="Termo de segurança e conduta" />
          <Item feito={s.treinamentos} titulo="3 treinamentos curtos" sub={`${s.treinamentos_feitos.length} feito(s)`} />
          <Item feito={s.kit_pedido} titulo="Pedido do kit" sub="2 camisetas + bota de segurança" />
          <Item feito={s.chave_pix} titulo="Chave Pix" />
          <Item feito={s.kit_recebido} titulo="Recebi meu kit" sub="Libera o check-in" />
          {s.pode_candidatar && <Aviso tipo="ok">Tudo certo para pegar bicos!</Aviso>}
        </Cartao>
      )}

      {s && !s.termo && (
        <Secao titulo="Termo">
          <View style={{ padding: 14, gap: 10 }}>
            <Text style={{ fontFamily: fontes.normal, color: cores.texto, lineHeight: 21 }}>
              Eu me comprometo a: usar o kit em todo bico; chegar no horário; não usar máquinas sem treinamento; respeitar as pessoas do local; não combinar trabalho por fora do app; avisar em "Preciso de ajuda" qualquer acidente ou situação insegura.
            </Text>
            <Botao titulo="Li e aceito" aoTocar={() => fazer(() => api("/seguranca/termo", { method: "POST" }), "Termo aceito.")} />
          </View>
        </Secao>
      )}

      <Secao titulo="Treinamentos">
        {(tr.dados ?? []).map((t, i, arr) => (
          <Linha key={t.id} icone={t.concluido ? "checkmark" : "school"} cor={t.concluido ? cores.verde : cores.azul} titulo={t.titulo}
            subtitulo={`${t.duracao_min} min${t.obrigatorio ? "" : " · opcional"}`} aoTocar={() => router.push(`/treinamento/${t.id}`)} ultimo={i === arr.length - 1} />
        ))}
      </Secao>

      <Secao titulo="Kit" rodape={`O kit custa ${brl(40)}, descontados só do seu primeiro bico.`}>
        {kit.dados ? (
          <View style={{ padding: 14, gap: 8 }}>
            <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>
              {{ pedido: "Pedido recebido: estamos separando.", enviado: "A caminho!", entregue: "Kit entregue." }[kit.dados.status as string]}
            </Text>
            <Text style={{ fontFamily: fontes.normal, color: cores.texto2 }}>Camiseta {kit.dados.tamanho_camiseta} · bota {kit.dados.numero_bota}{kit.dados.rastreio ? ` · rastreio ${kit.dados.rastreio}` : ""}</Text>
            {kit.dados.status !== "entregue" && (
              <Botao titulo="Recebi meu kit" icone="cube" aoTocar={() => fazer(() => api(`/seguranca/kit/${kit.dados.id}/confirmar-recebimento`, { method: "POST" }), "Recebimento registrado (vale como ficha de entrega de EPI).")} />
            )}
          </View>
        ) : (
          <View style={{ padding: 14, gap: 12 }}>
            <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Tamanho da camiseta</Text>
            <Chips opcoes={TAMANHOS} valores={[tam]} multiplo={false} aoMudar={(v) => setTam(v[0])} />
            <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Número da bota</Text>
            <Stepper valor={bota} passo={1} min={33} max={48} formato={(v) => String(v)} aoMudar={setBota} />
            <Campo rotulo="Endereço de entrega" value={end} onChangeText={setEnd} placeholder="Rua, número, bairro, cidade" />
            <Botao titulo="Pedir meu kit" aoTocar={() => fazer(() => api("/seguranca/kit", { body: { tamanho_camiseta: tam, numero_bota: bota, endereco_entrega: end } }), "Kit pedido! Te avisamos quando for enviado.")} desativado={end.length < 8} />
          </View>
        )}
      </Secao>

      <Secao titulo="Chave Pix">
        <View style={{ padding: 14 }}>
          <Campo rotulo="Onde você recebe" value={pix} onChangeText={setPix} autoCapitalize="none" />
          <Botao titulo="Salvar" tipo="secundario" desativado={!pix} aoTocar={() => fazer(async () => { await api("/auth/eu", { method: "PATCH", body: { chave_pix: pix } }); await atualizar(); }, "Chave Pix salva.")} />
        </View>
      </Secao>
    </Tela>
  );
}
