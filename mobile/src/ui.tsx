import Ionicons from "@expo/vector-icons/Ionicons";
import * as Haptics from "expo-haptics";
import { useEffect, useRef, type ComponentProps, type ReactNode } from "react";
import {
  ActivityIndicator, Animated, Platform, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View,
  type TextInputProps, type ViewStyle,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { LinearGradient } from "expo-linear-gradient";
import { brl } from "./api";
import { cores, degradeK, degradeSol, fontes } from "./tema";

export type NomeIcone = ComponentProps<typeof Ionicons>["name"];

export function toque(tipo: "leve" | "sucesso" | "erro" = "leve") {
  if (Platform.OS === "web") return;
  if (tipo === "leve") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
  else Haptics.notificationAsync(tipo === "sucesso" ? Haptics.NotificationFeedbackType.Success : Haptics.NotificationFeedbackType.Error);
}

/** Tela com título grande, subtítulo e rodapé fixo para a ação principal. */
export function Tela({ titulo, subtitulo, children, rodape, aoAtualizar, atualizando = false, rolar = true, voltar }: {
  titulo?: string; subtitulo?: string; children: ReactNode; rodape?: ReactNode; aoAtualizar?: () => void; atualizando?: boolean; rolar?: boolean; voltar?: () => void;
}) {
  const topo = (
    <>
      {voltar && (
        <Pressable onPress={voltar} hitSlop={12} style={{ paddingVertical: 8, flexDirection: "row", alignItems: "center", minHeight: 44 }} accessibilityRole="button" accessibilityLabel="Voltar">
          <Ionicons name="chevron-back" size={24} color={cores.azul} />
          <Text style={{ color: cores.azul, fontFamily: fontes.media, fontSize: 16 }}>Voltar</Text>
        </Pressable>
      )}
      {titulo && <Text style={s.titulo} accessibilityRole="header">{titulo}</Text>}
      {subtitulo && <Text style={s.subtitulo}>{subtitulo}</Text>}
    </>
  );
  return (
    <SafeAreaView style={s.tela} edges={["top"]}>
      {rolar ? (
        <ScrollView
          contentContainerStyle={s.conteudo}
          keyboardShouldPersistTaps="handled"
          refreshControl={aoAtualizar ? <RefreshControl refreshing={atualizando} onRefresh={aoAtualizar} /> : undefined}
        >
          {topo}
          {children}
        </ScrollView>
      ) : (
        <View style={[s.conteudo, { flex: 1 }]}>
          {topo}
          {children}
        </View>
      )}
      {rodape && <View style={s.rodape}>{rodape}</View>}
    </SafeAreaView>
  );
}

export function Secao({ titulo, children, rodape }: { titulo?: string; children: ReactNode; rodape?: string }) {
  return (
    <View style={{ marginTop: 22 }}>
      {titulo && <Text style={s.tituloSecao}>{titulo.toUpperCase()}</Text>}
      <View style={s.grupo}>{children}</View>
      {rodape && <Text style={s.rodapeSecao}>{rodape}</Text>}
    </View>
  );
}

export function Linha({ icone, cor = cores.azul, titulo, subtitulo, valor, aoTocar, ultimo, direita }: {
  icone?: NomeIcone; cor?: string; titulo: string; subtitulo?: string; valor?: string; aoTocar?: () => void; ultimo?: boolean; direita?: ReactNode;
}) {
  const corpo = (
    <View style={[s.linha, !ultimo && s.linhaBorda]}>
      {icone && (
        <View style={[s.iconeLinha, { backgroundColor: cor }]}>
          <Ionicons name={icone} size={17} color="#fff" />
        </View>
      )}
      <View style={{ flex: 1 }}>
        <Text style={s.linhaTitulo}>{titulo}</Text>
        {subtitulo ? <Text style={s.linhaSub}>{subtitulo}</Text> : null}
      </View>
      {valor ? <Text style={s.linhaValor}>{valor}</Text> : null}
      {direita}
      {aoTocar && <Ionicons name="chevron-forward" size={18} color="#B7BDCC" />}
    </View>
  );
  if (!aoTocar) return corpo;
  return (
    <Pressable onPress={() => { toque(); aoTocar(); }} style={({ pressed }) => pressed && { backgroundColor: "#F4F6FB" }} accessibilityRole="button" accessibilityLabel={titulo}>
      {corpo}
    </Pressable>
  );
}

type TipoBotao = "principal" | "secundario" | "texto" | "perigo";

export function Botao({ titulo, aoTocar, tipo = "principal", icone, carregando, desativado, estilo }: {
  titulo: string; aoTocar: () => void; tipo?: TipoBotao; icone?: NomeIcone; carregando?: boolean; desativado?: boolean; estilo?: ViewStyle;
}) {
  const fundo = { principal: cores.azul, secundario: cores.azulClaro, texto: "transparent", perigo: "transparent" }[tipo];
  const cor = { principal: "#fff", secundario: cores.azul, texto: cores.azul, perigo: cores.vermelho }[tipo];
  const inativo = desativado || carregando;
  return (
    <Pressable
      onPress={() => { toque(); aoTocar(); }}
      disabled={inativo}
      accessibilityRole="button"
      accessibilityState={{ disabled: inativo }}
      style={({ pressed }) => [s.botao, { backgroundColor: fundo, opacity: inativo ? 0.45 : pressed ? 0.8 : 1 }, estilo]}
    >
      {carregando ? <ActivityIndicator color={cor} /> : (
        <>
          {icone && <Ionicons name={icone} size={18} color={cor} />}
          <Text style={[s.botaoTexto, { color: cor }]}>{titulo}</Text>
        </>
      )}
    </Pressable>
  );
}

export function Esqueleto({ linhas = 3, altura = 72 }: { linhas?: number; altura?: number }) {
  const op = useRef(new Animated.Value(0.5)).current;
  useEffect(() => {
    const a = Animated.loop(Animated.sequence([
      Animated.timing(op, { toValue: 1, duration: 700, useNativeDriver: Platform.OS !== "web" }),
      Animated.timing(op, { toValue: 0.5, duration: 700, useNativeDriver: Platform.OS !== "web" }),
    ]));
    a.start();
    return () => a.stop();
  }, [op]);
  return (
    <View style={{ gap: 10, marginTop: 16 }} accessibilityLabel="Carregando">
      {Array.from({ length: linhas }).map((_, i) => (
        <Animated.View key={i} style={{ height: altura, borderRadius: 14, backgroundColor: "#E3E7F1", opacity: op }} />
      ))}
    </View>
  );
}

export function Vazio({ icone, titulo, texto, acao }: { icone: NomeIcone; titulo: string; texto: string; acao?: ReactNode }) {
  return (
    <View style={{ alignItems: "center", paddingVertical: 40, paddingHorizontal: 20, gap: 8 }}>
      <View style={{ width: 56, height: 56, borderRadius: 18, backgroundColor: cores.azulClaro, alignItems: "center", justifyContent: "center" }}>
        <Ionicons name={icone} size={26} color={cores.azul} />
      </View>
      <Text style={[s.linhaTitulo, { fontSize: 16 }]}>{titulo}</Text>
      <Text style={[s.linhaSub, { textAlign: "center" }]}>{texto}</Text>
      {acao && <View style={{ marginTop: 8, alignSelf: "stretch" }}>{acao}</View>}
    </View>
  );
}

export function Aviso({ tipo = "info", children }: { tipo?: "erro" | "ok" | "info" | "atencao"; children: ReactNode }) {
  const c = {
    erro: [cores.vermelhoClaro, "#9B1C1F", "alert-circle"],
    ok: [cores.verdeClaro, "#0B6B47", "checkmark-circle"],
    info: [cores.azulClaro, "#1F47B0", "information-circle"],
    atencao: [cores.amareloClaro, "#7A5300", "warning"],
  }[tipo] as [string, string, NomeIcone];
  return (
    <View style={[s.aviso, { backgroundColor: c[0] }]} accessibilityRole="alert">
      <Ionicons name={c[2]} size={18} color={c[1]} />
      <Text style={{ color: c[1], flex: 1, fontFamily: fontes.normal, fontSize: 14 }}>{children}</Text>
    </View>
  );
}

export function Selo({ texto, cor = "azul" }: { texto: string; cor?: "azul" | "verde" | "amarelo" | "vermelho" | "cinza" }) {
  const [fundo, frente] = {
    azul: [cores.azulClaro, cores.azul], verde: [cores.verdeClaro, cores.verde], amarelo: [cores.amareloClaro, "#9A6B00"],
    vermelho: [cores.vermelhoClaro, cores.vermelho], cinza: ["#EEF0F5", "#6B7280"],
  }[cor];
  return (
    <View style={{ backgroundColor: fundo, borderRadius: 99, paddingHorizontal: 9, paddingVertical: 3, flexDirection: "row", alignItems: "center", gap: 5, alignSelf: "flex-start" }}>
      <View style={{ width: 6, height: 6, borderRadius: 3, backgroundColor: frente }} />
      <Text style={{ color: frente, fontSize: 11, fontFamily: fontes.semi }}>{texto}</Text>
    </View>
  );
}

export function Stepper({ valor, aoMudar, passo = 10, min, max, formato = brl, rotulo }: {
  valor: number; aoMudar: (v: number) => void; passo?: number; min?: number; max?: number; formato?: (v: number) => string; rotulo?: string;
}) {
  const podeMenos = min === undefined || valor - passo >= min;
  const podeMais = max === undefined || valor + passo <= max;
  const B = ({ icone, ativo, fn, nome }: { icone: NomeIcone; ativo: boolean; fn: () => void; nome: string }) => (
    <Pressable onPress={() => { toque(); fn(); }} disabled={!ativo} accessibilityLabel={nome} accessibilityRole="button"
      style={({ pressed }) => [s.stepperBotao, { opacity: !ativo ? 0.35 : pressed ? 0.7 : 1 }]}>
      <Ionicons name={icone} size={24} color={cores.azul} />
    </Pressable>
  );
  return (
    <View style={{ alignItems: "center", gap: 4 }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 18 }}>
        <B icone="remove" ativo={podeMenos} fn={() => aoMudar(valor - passo)} nome="Diminuir" />
        <Text style={s.stepperValor} accessibilityLiveRegion="polite">{formato(valor)}</Text>
        <B icone="add" ativo={podeMais} fn={() => aoMudar(valor + passo)} nome="Aumentar" />
      </View>
      {rotulo && <Text style={s.linhaSub}>{rotulo}</Text>}
    </View>
  );
}

const NOMES_ETAPAS: Record<string, [string, NomeIcone]> = {
  contratado: ["Contratado", "document-text"],
  pago: ["Pix da empresa", "card"],
  no_local: ["Check-in", "location"],
  concluido: ["Trabalho", "construct"],
  repassado: ["Você recebe", "wallet"],
};

export function LinhaDoTempo({ etapas, atual }: { etapas: string[]; atual: number }) {
  return (
    <View style={{ flexDirection: "row", marginVertical: 12 }}>
      {etapas.slice(1).map((e, i) => {
        const idx = i + 1;
        const feito = idx < atual || (idx === etapas.length - 1 && atual === idx);
        const corrente = idx === atual && !feito;
        const [nome, icone] = NOMES_ETAPAS[e] ?? [e, "ellipse"];
        return (
          <View key={e} style={{ flex: 1, alignItems: "center", gap: 6 }}>
            {i > 0 && <View style={{ position: "absolute", top: 13, right: "50%", width: "100%", height: 2, backgroundColor: idx <= atual ? cores.verde : cores.borda }} />}
            <View style={{ width: 28, height: 28, borderRadius: 14, alignItems: "center", justifyContent: "center", backgroundColor: feito ? cores.verde : corrente ? cores.azul : cores.borda }}>
              <Ionicons name={feito ? "checkmark" : icone} size={15} color={feito || corrente ? "#fff" : "#9AA2B8"} />
            </View>
            <Text style={{ fontSize: 10, fontFamily: corrente ? fontes.semi : fontes.normal, color: corrente ? cores.texto : cores.texto2, textAlign: "center" }}>{nome}</Text>
          </View>
        );
      })}
    </View>
  );
}

export function Campo({ rotulo, ajuda, ...props }: TextInputProps & { rotulo: string; ajuda?: string }) {
  return (
    <View style={{ marginBottom: 14 }}>
      <Text style={s.rotulo}>{rotulo}</Text>
      <TextInput placeholderTextColor="#9AA2B8" style={[s.input, props.multiline && { minHeight: 90, textAlignVertical: "top" }]} accessibilityLabel={rotulo} {...props} />
      {ajuda && <Text style={[s.linhaSub, { marginTop: 4 }]}>{ajuda}</Text>}
    </View>
  );
}

export function Chips<T extends string | number>({ opcoes, valores, aoMudar, multiplo = true }: {
  opcoes: { valor: T; rotulo: string }[]; valores: T[]; aoMudar: (v: T[]) => void; multiplo?: boolean;
}) {
  return (
    <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
      {opcoes.map((o) => {
        const ativo = valores.includes(o.valor);
        return (
          <Pressable key={String(o.valor)} accessibilityRole="checkbox" accessibilityState={{ checked: ativo }}
            onPress={() => { toque(); aoMudar(multiplo ? (ativo ? valores.filter((v) => v !== o.valor) : [...valores, o.valor]) : [o.valor]); }}
            style={[s.chip, ativo && { backgroundColor: cores.azul, borderColor: cores.azul }]}>
            <Text style={{ color: ativo ? "#fff" : cores.texto, fontFamily: fontes.semi, fontSize: 13 }}>{o.rotulo}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export function Cartao({ children, estilo }: { children: ReactNode; estilo?: ViewStyle }) {
  return <View style={[s.cartao, estilo]}>{children}</View>;
}

/** O destaque da tela, com o degradê do K (marca) ou do sol (alerta). Usar um por tela. */
export function Destaque({ children, tipo = "marca", estilo }: { children: ReactNode; tipo?: "marca" | "sol"; estilo?: ViewStyle }) {
  return (
    <LinearGradient
      colors={tipo === "sol" ? [...degradeSol] : [...degradeK]}
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={[{ borderRadius: 22, padding: 20, marginTop: 14, overflow: "hidden" }, estilo]}
    >
      {/* a seta do ícone, como marca d'água alegre no canto */}
      <View pointerEvents="none" style={{ position: "absolute", right: -18, top: -26, width: 120, height: 120, borderRadius: 60, backgroundColor: "rgba(255,255,255,0.16)" }} />
      {children}
    </LinearGradient>
  );
}

export const T = ({ children, estilo, tipo = "normal" }: { children: ReactNode; estilo?: object; tipo?: "normal" | "sub" | "forte" | "grande" }) => (
  <Text style={[{ normal: s.txt, sub: s.linhaSub, forte: s.linhaTitulo, grande: s.grande }[tipo], estilo]}>{children}</Text>
);

export const s = StyleSheet.create({
  tela: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { padding: 18, paddingBottom: 40 },
  titulo: { fontFamily: fontes.marca, fontSize: 28, color: cores.tinta, marginTop: 6, letterSpacing: -0.3 },
  subtitulo: { fontFamily: fontes.normal, fontSize: 14, color: cores.texto2, marginTop: 4 },
  rodape: { padding: 16, paddingBottom: 20, backgroundColor: "rgba(255,255,255,0.96)", borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: cores.borda },
  tituloSecao: { fontFamily: fontes.semi, fontSize: 12, color: cores.texto2, marginBottom: 6, marginLeft: 14, letterSpacing: 0.3 },
  rodapeSecao: { fontFamily: fontes.normal, fontSize: 12, color: cores.texto2, marginTop: 6, marginHorizontal: 14 },
  grupo: { backgroundColor: cores.cartao, borderRadius: 18, overflow: "hidden", borderWidth: 1, borderColor: cores.borda },
  linha: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 14, paddingVertical: 12, minHeight: 52 },
  linhaBorda: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: cores.borda },
  iconeLinha: { width: 30, height: 30, borderRadius: 8, alignItems: "center", justifyContent: "center" },
  linhaTitulo: { fontFamily: fontes.semi, fontSize: 15, color: cores.texto },
  linhaSub: { fontFamily: fontes.normal, fontSize: 13, color: cores.texto2, marginTop: 2 },
  linhaValor: { fontFamily: fontes.normal, fontSize: 14, color: cores.texto2 },
  botao: { minHeight: 50, borderRadius: 13, paddingHorizontal: 18, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8 },
  botaoTexto: { fontFamily: fontes.semi, fontSize: 16 },
  aviso: { flexDirection: "row", gap: 10, padding: 12, borderRadius: 12, marginTop: 12, alignItems: "flex-start" },
  stepperBotao: { width: 52, height: 52, borderRadius: 26, backgroundColor: cores.azulClaro, alignItems: "center", justifyContent: "center" },
  stepperValor: { fontFamily: fontes.marca, fontSize: 26, color: cores.texto, minWidth: 150, textAlign: "center" },
  rotulo: { fontFamily: fontes.semi, fontSize: 13, color: cores.texto2, marginBottom: 6 },
  input: { backgroundColor: cores.cartao, borderRadius: 12, paddingHorizontal: 14, paddingVertical: 12, minHeight: 48, fontFamily: fontes.normal, fontSize: 16, color: cores.texto, borderWidth: 1, borderColor: cores.borda },
  chip: { borderWidth: 1, borderColor: cores.borda, backgroundColor: cores.cartao, borderRadius: 99, paddingHorizontal: 14, minHeight: 38, justifyContent: "center" },
  cartao: { backgroundColor: cores.cartao, borderRadius: 20, padding: 16, marginTop: 12, borderWidth: 1, borderColor: cores.borda },
  txt: { fontFamily: fontes.normal, fontSize: 15, color: cores.texto },
  grande: { fontFamily: fontes.marca, fontSize: 22, color: cores.texto },
});
