import Ionicons from "@expo/vector-icons/Ionicons";
import { router } from "expo-router";
import * as Linking from "expo-linking";
import { useRef, useState } from "react";
import { FlatList, Image, KeyboardAvoidingView, Platform, Pressable, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { api } from "../../src/api";
import { useSessao } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { toque } from "../../src/ui";

type BotaoMsg = { rotulo: string; acao: "enviar" | "abrir" | "ligar"; valor: string };
type Msg = { id: number; de: "eu" | "bot"; texto: string; botoes?: BotaoMsg[] };

export default function Inicio() {
  const { usuario } = useSessao();
  const primeiro = usuario?.nome.split(" ")[0] ?? "";
  const [msgs, setMsgs] = useState<Msg[]>([
    {
      id: 0, de: "bot",
      texto: `Oi, ${primeiro}! Posso te mostrar bicos, pagamentos ou te ajudar com segurança.`,
      botoes: [
        { rotulo: "Ver bicos perto de mim", acao: "enviar", valor: "tem bico pra amanhã?" },
        { rotulo: "Quando eu recebo?", acao: "enviar", valor: "quando eu recebo?" },
        { rotulo: "Preciso de ajuda", acao: "abrir", valor: "/ajuda" },
      ],
    },
  ]);
  const [texto, setTexto] = useState("");
  const [pensando, setPensando] = useState(false);
  const lista = useRef<FlatList<Msg>>(null);

  async function enviar(t: string) {
    if (!t.trim() || pensando) return;
    toque();
    setTexto("");
    setMsgs((m) => [...m, { id: Date.now(), de: "eu", texto: t }]);
    setPensando(true);
    try {
      const r = await api("/assistente", { body: { texto: t } });
      setMsgs((m) => [...m, { id: Date.now() + 1, de: "bot", texto: r.texto, botoes: r.botoes }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { id: Date.now() + 1, de: "bot", texto: e.message }]);
    } finally {
      setPensando(false);
      setTimeout(() => lista.current?.scrollToEnd({ animated: true }), 50);
    }
  }

  function tocar(b: BotaoMsg) {
    toque();
    if (b.acao === "enviar") enviar(b.valor);
    else if (b.acao === "ligar") Linking.openURL(`tel:${b.valor}`);
    else router.push(b.valor as any);
  }

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: cores.fundo }} edges={["top"]}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 10, paddingHorizontal: 18, paddingVertical: 10 }}>
        <Image source={require("../../assets/icon.png")} style={{ width: 34, height: 34, borderRadius: 9 }} />
        <View>
          <Text style={{ fontFamily: fontes.marca, fontSize: 18, color: cores.tinta }}>BiKô Aí</Text>
          <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.verde }}>● online para te ajudar</Text>
        </View>
      </View>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={90}>
        <FlatList
          ref={lista}
          data={msgs}
          keyExtractor={(m) => String(m.id)}
          contentContainerStyle={{ padding: 16, gap: 12 }}
          onContentSizeChange={() => lista.current?.scrollToEnd({ animated: true })}
          renderItem={({ item }) => (
            <View style={{ alignItems: item.de === "eu" ? "flex-end" : "flex-start" }}>
              {item.de === "bot" && <Text style={{ fontFamily: fontes.semi, fontSize: 11, color: cores.texto2, marginBottom: 4 }}>BiKô Aí</Text>}
              <View style={{ maxWidth: "85%", backgroundColor: item.de === "eu" ? cores.azul : cores.cartao, borderRadius: 18, borderBottomRightRadius: item.de === "eu" ? 4 : 18, borderBottomLeftRadius: item.de === "bot" ? 4 : 18, paddingHorizontal: 14, paddingVertical: 10 }}>
                <Text style={{ fontFamily: fontes.normal, fontSize: 15, color: item.de === "eu" ? "#fff" : cores.texto }}>{item.texto}</Text>
              </View>
              {item.botoes && item.botoes.length > 0 && (
                <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 8 }}>
                  {item.botoes.map((b) => (
                    <Pressable key={b.rotulo} onPress={() => tocar(b)} accessibilityRole="button"
                      style={({ pressed }) => ({ borderWidth: 1, borderColor: cores.azul, borderRadius: 99, paddingHorizontal: 14, minHeight: 36, justifyContent: "center", backgroundColor: pressed ? cores.azulClaro : cores.cartao })}>
                      <Text style={{ color: cores.azul, fontFamily: fontes.semi, fontSize: 13 }}>{b.rotulo}</Text>
                    </Pressable>
                  ))}
                </View>
              )}
            </View>
          )}
          ListFooterComponent={pensando ? <Text style={{ fontFamily: fontes.normal, color: cores.texto2 }}>BiKô Aí está digitando...</Text> : undefined}
        />
        <View style={{ flexDirection: "row", gap: 8, padding: 12, borderTopWidth: 1, borderTopColor: cores.borda, backgroundColor: cores.cartao }}>
          <TextInput
            value={texto}
            onChangeText={setTexto}
            placeholder="Mensagem"
            placeholderTextColor="#9AA2B8"
            onSubmitEditing={() => enviar(texto)}
            returnKeyType="send"
            accessibilityLabel="Mensagem"
            style={{ flex: 1, backgroundColor: cores.fundo, borderRadius: 22, paddingHorizontal: 16, minHeight: 44, fontFamily: fontes.normal, fontSize: 16, color: cores.texto }}
          />
          <Pressable onPress={() => enviar(texto)} accessibilityLabel="Enviar" accessibilityRole="button"
            style={{ width: 44, height: 44, borderRadius: 22, backgroundColor: texto.trim() ? cores.azul : "#C4CBE0", alignItems: "center", justifyContent: "center" }}>
            <Ionicons name="arrow-up" size={22} color="#fff" />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
