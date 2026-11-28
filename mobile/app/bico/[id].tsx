import Ionicons from "@expo/vector-icons/Ionicons";
import { router, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { Image, Pressable, Text, View } from "react-native";
import { api, brl, dataBR, horaBR } from "../../src/api";
import { Detalhe, STATUS_BICO } from "../../src/bico";
import { dataUrl, localizacao, tirarFoto, type Foto } from "../../src/fotos";
import { useDados } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { Aviso, Botao, Campo, Cartao, Esqueleto, Linha, LinhaDoTempo, Secao, Selo, Tela, toque } from "../../src/ui";

function Miniatura({ rotulo, foto, aoTocar, icone }: { rotulo: string; foto: Foto | null; aoTocar: () => void; icone: any }) {
  return (
    <Pressable onPress={aoTocar} accessibilityRole="button" accessibilityLabel={rotulo}
      style={{ flex: 1, height: 120, borderRadius: 12, backgroundColor: cores.fundo, borderWidth: 1.5, borderStyle: "dashed", borderColor: foto ? cores.verde : "#C4CBE0", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
      {foto ? <Image source={{ uri: foto.uri }} style={{ width: "100%", height: "100%" }} /> : (
        <>
          <Ionicons name={icone} size={26} color={cores.azul} />
          <Text style={{ fontFamily: fontes.semi, fontSize: 12, color: cores.texto2, marginTop: 4 }}>{rotulo}</Text>
        </>
      )}
    </Pressable>
  );
}

export default function Bico() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { dados: c, erro, recarregar } = useDados(() => api(`/contratos/${id}`), [id]);
  const [fachada, setFachada] = useState<Foto | null>(null);
  const [selfie, setSelfie] = useState<Foto | null>(null);
  const [codigo, setCodigo] = useState("");
  const [msg, setMsg] = useState<{ tipo: "erro" | "ok"; texto: string } | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [nota, setNota] = useState(0);

  async function executar(fn: () => Promise<unknown>, ok: string) {
    setMsg(null);
    setOcupado(true);
    try {
      await fn();
      toque("sucesso");
      setMsg({ tipo: "ok", texto: ok });
      recarregar();
    } catch (e: any) {
      toque("erro");
      setMsg({ tipo: "erro", texto: e.message });
    } finally {
      setOcupado(false);
    }
  }

  async function foto(frontal: boolean) {
    try {
      const f = await tirarFoto(frontal);
      if (f) (frontal ? setSelfie : setFachada)(f);
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  if (erro) return <Tela voltar={() => router.back()}><Aviso tipo="erro">{erro}</Aviso></Tela>;
  if (!c) return <Tela voltar={() => router.back()}><Esqueleto linhas={4} /></Tela>;

  const [rotulo, cor] = STATUS_BICO[c.status] ?? [c.status, "cinza"];
  const presencaAberta = c.presenca && !c.presenca.checkout_em;
  const podeCheckin = ["confirmado", "em_andamento"].includes(c.status) && !presencaAberta && c.presencas < c.dias;
  const precisaCodigo = c.atendimento_em_casa && c.status === "confirmado";

  const checkin = () => executar(async () => {
    const pos = await localizacao();
    if (!pos) throw new Error("Ative a localização para fazer o check-in.");
    await api(`/contratos/${c.id}/checkin`, { body: { ...pos, selfie: dataUrl(selfie), fachada: dataUrl(fachada) } });
    setSelfie(null);
    setFachada(null);
  }, "Check-in feito! O responsável recebeu um link para confirmar sua chegada. Bom trabalho!");

  const checkout = () => executar(async () => {
    const pos = await localizacao().catch(() => null);
    await api(`/contratos/${c.id}/checkout`, { body: { ...(pos ?? {}), foto: dataUrl(fachada) } });
  }, "Check-out feito! Assim que o responsável confirmar, seu pagamento é liberado.");

  return (
    <Tela titulo={c.vaga} subtitulo={`${c.empresa} · contrato #${c.id}`} voltar={() => router.back()}
      rodape={
        presencaAberta ? <Botao titulo="Fazer check-out" icone="exit-outline" aoTocar={checkout} carregando={ocupado} /> :
        podeCheckin ? <Botao titulo="Fazer check-in" icone="location" aoTocar={checkin} carregando={ocupado} desativado={!selfie || !fachada} /> :
        <Botao titulo="Preciso de ajuda" icone="medkit" tipo="secundario" aoTocar={() => router.push({ pathname: "/ajuda", params: { contrato: c.id } })} />
      }>
      <View style={{ marginTop: 10 }}><Selo texto={rotulo} cor={cor} /></View>
      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
      {c.etapa >= 0 && <Cartao><LinhaDoTempo etapas={c.etapas} atual={c.etapa} /></Cartao>}

      {c.status === "aguardando_pix" && <Aviso tipo="atencao">A empresa tem até {dataBR(c.prazo_pix)} às {horaBR(c.prazo_pix)} para pagar. Não vá antes da confirmação: você recebe um aviso.</Aviso>}

      {precisaCodigo && (
        <Cartao>
          <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Atendimento em casa</Text>
          <Text style={{ fontFamily: fontes.normal, color: cores.texto2, fontSize: 13, marginVertical: 8 }}>Mostre sua identidade digital. Depois de conferir, o contratante te passa um código de 4 dígitos.</Text>
          <Botao titulo="Mostrar minha identidade" tipo="secundario" icone="qr-code" aoTocar={() => router.push("/identidade")} />
          <View style={{ marginTop: 12 }}><Campo rotulo="Código de início" value={codigo} onChangeText={setCodigo} keyboardType="number-pad" maxLength={4} /></View>
          <Botao titulo="Confirmar código" aoTocar={() => executar(() => api(`/contratos/${c.id}/iniciar`, { body: { codigo } }), "Código confirmado. Agora faça o check-in.")} desativado={codigo.length !== 4} />
        </Cartao>
      )}

      {podeCheckin && (
        <Cartao>
          <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Check-in {c.dias > 1 ? `do dia ${c.presencas + 1} de ${c.dias}` : ""}</Text>
          <Text style={{ fontFamily: fontes.normal, color: cores.texto2, fontSize: 13, marginVertical: 8 }}>Ao chegar, tire uma foto da fachada e uma selfie. Precisa estar a até 300 m do local.</Text>
          <View style={{ flexDirection: "row", gap: 10 }}>
            <Miniatura rotulo="Foto do local" icone="storefront-outline" foto={fachada} aoTocar={() => foto(false)} />
            <Miniatura rotulo="Selfie" icone="happy-outline" foto={selfie} aoTocar={() => foto(true)} />
          </View>
        </Cartao>
      )}
      {presencaAberta && (
        <Cartao>
          <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Você está trabalhando</Text>
          <Text style={{ fontFamily: fontes.normal, color: cores.texto2, fontSize: 13, marginTop: 4 }}>Check-in às {horaBR(c.presenca.checkin_em)}. Seguro ativo até o check-out.</Text>
          <View style={{ marginTop: 10 }}><Miniatura rotulo="Foto da saída (opcional)" icone="camera-outline" foto={fachada} aoTocar={() => foto(false)} /></View>
        </Cartao>
      )}

      {c.status === "confirmado" && __DEV__ && (
        <Botao titulo="Trazer o bico para agora (teste)" tipo="texto" aoTocar={() => executar(() => api(`/dev/contratos/${c.id}/comecar-agora`, { method: "POST" }), "Pronto: o bico começa agora.")} estilo={{ marginTop: 8 }} />
      )}

      <Secao titulo="Valores">
        {c.detalhe_dias.map((d: any) => <Linha key={d.data} titulo={dataBR(d.data)} subtitulo={d.descricao || "sem adicionais"} valor={brl(d.valor)} />)}
        <Linha titulo="Transporte" valor={brl(c.transporte)} />
        {Number(c.bonus_total) > 0 && <Linha titulo="Bônus da empresa" valor={brl(c.bonus_total)} />}
        <Linha titulo={`Taxa BiKô Aí${c.sem_taxa ? " (bico de fidelidade)" : ""}`} valor={`− ${brl(c.comissao)}`} />
        {Number(c.desconto_kit) > 0 && <Linha titulo="Kit (1º bico)" valor={`− ${brl(c.desconto_kit)}`} />}
        <Linha titulo="Você recebe" valor={brl(c.liquido_colaborador)} ultimo />
      </Secao>
      <View style={{ marginTop: 8 }}>
        {c.repasse_previsto && c.status !== "repassado" && <Detalhe icone="wallet-outline" texto={`Previsão de recebimento: até ${dataBR(c.repasse_previsto)}, sempre depois do check-out confirmado.`} />}
        {c.epi_extra && <Detalhe icone="construct-outline" texto={`Fornecido no local: ${c.epi_extra}`} />}
        {c.seguro_apolice && <Detalhe icone="shield-checkmark-outline" texto={`Seguro de acidentes pessoais · apólice ${c.seguro_apolice}`} />}
        {c.motivo_cancelamento && <Detalhe icone="alert-circle-outline" texto={c.motivo_cancelamento} />}
      </View>

      {["concluido", "repassado"].includes(c.status) && (
        <Cartao>
          <Text style={{ fontFamily: fontes.semi, color: cores.texto }}>Como foi trabalhar aqui?</Text>
          <View style={{ flexDirection: "row", gap: 6, marginVertical: 10 }}>
            {[1, 2, 3, 4, 5].map((n) => (
              <Pressable key={n} onPress={() => setNota(n)} hitSlop={6} accessibilityLabel={`${n} estrelas`}>
                <Ionicons name={n <= nota ? "star" : "star-outline"} size={32} color={n <= nota ? cores.amarelo : "#C4CBE0"} />
              </Pressable>
            ))}
          </View>
          <Botao titulo="Enviar avaliação" tipo="secundario" desativado={!nota} aoTocar={() => executar(() => api(`/contratos/${c.id}/avaliar`, { body: { nota } }), "Obrigado pela avaliação!")} />
        </Cartao>
      )}
    </Tela>
  );
}
