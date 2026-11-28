import Ionicons from "@expo/vector-icons/Ionicons";
import { router, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { api } from "../../src/api";
import { useDados } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { Aviso, Botao, Cartao, Esqueleto, Tela, toque } from "../../src/ui";

/** Um tópico por tela e uma pergunta no final, no estilo dos apps de entrega. */
export default function Treinamento() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { dados } = useDados(() => api<any[]>("/seguranca/treinamentos"));
  const [i, setI] = useState(0);
  const [escolha, setEscolha] = useState<number | null>(null);
  const [resultado, setResultado] = useState<{ acertou: boolean; mensagem: string } | null>(null);

  const t = dados?.find((x) => x.id === id);
  if (!t) return <Tela voltar={() => router.back()}><Esqueleto linhas={2} altura={200} /></Tela>;

  const naPergunta = i >= t.cartoes.length;
  const cartao = t.cartoes[i];

  async function responder() {
    const r = await api(`/seguranca/treinamentos/${t.id}/concluir`, { body: { resposta: escolha } });
    toque(r.acertou ? "sucesso" : "erro");
    setResultado(r);
  }

  return (
    <Tela titulo={t.titulo} subtitulo={naPergunta ? "Pergunta final" : `${i + 1} de ${t.cartoes.length}`} voltar={() => router.back()}
      rodape={
        resultado ? (
          resultado.acertou ? <Botao titulo="Concluir" aoTocar={() => router.back()} />
            : <Botao titulo="Rever os cartões" tipo="secundario" aoTocar={() => { setI(0); setEscolha(null); setResultado(null); }} />
        ) : naPergunta ? <Botao titulo="Responder" aoTocar={responder} desativado={escolha === null} />
          : <Botao titulo={i === t.cartoes.length - 1 ? "Ir para a pergunta" : "Próximo"} aoTocar={() => setI(i + 1)} />
      }>
      <View style={{ flexDirection: "row", gap: 4, marginTop: 14 }}>
        {[...t.cartoes, null].map((_: unknown, k: number) => <View key={k} style={{ flex: 1, height: 4, borderRadius: 2, backgroundColor: k <= i ? cores.azul : cores.borda }} />)}
      </View>
      {!naPergunta ? (
        <Cartao estilo={{ minHeight: 260, justifyContent: "center", gap: 12 }}>
          <Ionicons name="bulb" size={34} color={cores.amarelo} />
          <Text style={{ fontFamily: fontes.marca, fontSize: 20, color: cores.texto }}>{cartao.titulo}</Text>
          <Text style={{ fontFamily: fontes.normal, fontSize: 16, color: cores.texto, lineHeight: 24 }}>{cartao.texto}</Text>
        </Cartao>
      ) : (
        <>
          <Cartao><Text style={{ fontFamily: fontes.semi, fontSize: 17, color: cores.texto }}>{t.pergunta}</Text></Cartao>
          <View style={{ gap: 10, marginTop: 12 }}>
            {t.opcoes.map((o: string, k: number) => (
              <Pressable key={k} disabled={!!resultado} onPress={() => { toque(); setEscolha(k); }} accessibilityRole="radio" accessibilityState={{ selected: escolha === k }}
                style={{ backgroundColor: escolha === k ? cores.azulClaro : cores.cartao, borderColor: escolha === k ? cores.azul : cores.borda, borderWidth: 1.5, borderRadius: 14, padding: 16 }}>
                <Text style={{ fontFamily: fontes.media, color: cores.texto, fontSize: 15 }}>{o}</Text>
              </Pressable>
            ))}
          </View>
          {resultado && <Aviso tipo={resultado.acertou ? "ok" : "erro"}>{resultado.mensagem}</Aviso>}
        </>
      )}
    </Tela>
  );
}
