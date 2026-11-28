import { router } from "expo-router";
import { Pressable, Text, View } from "react-native";
import { api, brl, dataBR } from "../../src/api";
import { Detalhe, STATUS_BICO } from "../../src/bico";
import { useDados } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { Aviso, Botao, Destaque, Esqueleto, LinhaDoTempo, Selo, Tela, toque, Vazio } from "../../src/ui";

const A_RECEBER = ["aguardando_pix", "confirmado", "em_andamento", "concluido", "disputa"];

function ResumoRecebimentos({ contratos }: { contratos: any[] }) {
  const abertos = contratos.filter((c) => A_RECEBER.includes(c.status));
  const recebido = contratos.filter((c) => c.status === "repassado").reduce((t, c) => t + Number(c.liquido_colaborador), 0);
  const total = abertos.reduce((t, c) => t + Number(c.liquido_colaborador), 0);
  const proximo = abertos.map((c) => c.repasse_previsto).filter(Boolean).sort()[0];
  if (!abertos.length && !recebido) return null;
  return (
    <Destaque>
      <Text style={{ fontFamily: fontes.semi, color: "rgba(255,255,255,0.92)", fontSize: 14 }}>Você tem a receber</Text>
      <Text style={{ fontFamily: fontes.marca, color: "#fff", fontSize: 34, marginTop: 4 }}>{brl(total)}</Text>
      <Text style={{ fontFamily: fontes.normal, color: "#fff", fontSize: 13, marginTop: 6 }}>
        {proximo ? `Próximo Pix até ${dataBR(proximo)}` : abertos.length ? "O prazo aparece quando a empresa pagar" : "Tudo recebido"}
        {recebido ? ` · ${brl(recebido)} já recebidos` : ""}
      </Text>
    </Destaque>
  );
}

export default function MeusBicos() {
  const { dados, erro, puxar, atualizando } = useDados(() => api<any[]>("/contratos"));
  return (
    <Tela titulo="Meus bicos" subtitulo="Do Pix da empresa até o dinheiro na sua conta." aoAtualizar={puxar} atualizando={atualizando}>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {dados && <ResumoRecebimentos contratos={dados} />}
      {!dados ? <Esqueleto linhas={3} altura={150} /> : dados.length === 0 ? (
        <Vazio icone="briefcase" titulo="Nenhum bico ainda" texto="Quando você for contratado, acompanha tudo aqui: Pix, check-in, trabalho e recebimento."
          acao={<Botao titulo="Ver bicos" aoTocar={() => router.push("/bicos")} />} />
      ) : (
        <View style={{ gap: 12, marginTop: 16 }}>
          {dados.map((c) => {
            const [rotulo, cor] = STATUS_BICO[c.status] ?? [c.status, "cinza"];
            return (
              <Pressable key={c.id} onPress={() => { toque(); router.push(`/bico/${c.id}`); }} accessibilityRole="button"
                style={({ pressed }) => ({ backgroundColor: cores.cartao, borderRadius: 16, padding: 16, opacity: pressed ? 0.85 : 1 })}>
                <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
                  <View style={{ flex: 1 }}>
                    <Selo texto={rotulo} cor={cor} />
                    <Text style={{ fontFamily: fontes.semi, fontSize: 16, color: cores.texto, marginTop: 6 }}>{c.vaga}</Text>
                    <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.texto2 }}>{c.empresa} · {c.dias} dia(s) de {c.horas_por_dia}h</Text>
                  </View>
                  <View style={{ alignItems: "flex-end" }}>
                    <Text style={{ fontFamily: fontes.marca, fontSize: 18, color: c.status === "cancelado" || c.status === "falta" ? cores.texto2 : cores.verde }}>{brl(c.liquido_colaborador)}</Text>
                    <Text style={{ fontFamily: fontes.normal, fontSize: 11, color: cores.texto2 }}>com transporte</Text>
                  </View>
                </View>
                {c.etapa >= 0 && <LinhaDoTempo etapas={c.etapas} atual={c.etapa} />}
                {Number(c.adicionais) > 0 && <Detalhe icone="moon-outline" texto={`Inclui ${brl(c.adicionais)} de adicionais`} />}
                <Detalhe icone="bus-outline" texto={`Transporte de ${brl(c.transporte)} pago pela empresa`} />
                {c.status === "aguardando_pix" && <Detalhe icone="time-outline" texto={`A empresa paga até ${dataBR(c.prazo_pix)}. Só vá depois da confirmação.`} />}
                {c.repasse_previsto && c.status !== "repassado" && <Detalhe icone="wallet-outline" texto={`Você recebe até ${dataBR(c.repasse_previsto)}`} />}
                {c.repasse_feito_em && <Detalhe icone="checkmark-circle-outline" texto={`Pix enviado em ${dataBR(c.repasse_feito_em)}`} />}
              </Pressable>
            );
          })}
        </View>
      )}
    </Tela>
  );
}
