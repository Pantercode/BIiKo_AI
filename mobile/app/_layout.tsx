import { Sora_400Regular, Sora_500Medium, Sora_600SemiBold, Sora_700Bold } from "@expo-google-fonts/sora";
import { Unbounded_600SemiBold } from "@expo-google-fonts/unbounded";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useFonts } from "expo-font";
import * as LocalAuthentication from "expo-local-authentication";
import { Redirect, Stack, useSegments } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useEffect, useRef, useState } from "react";
import { LinearGradient } from "expo-linear-gradient";
import { ActivityIndicator, AppState, Image, Platform, Pressable, Text, View } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { SessaoProvider, useSessao } from "../src/sessao";
import { cores, degradeK, fontes } from "../src/tema";

/** Pede a digital ou o rosto do celular toda vez que o app abre (seção 11). */
function useBloqueio(ativo: boolean) {
  const [liberado, setLiberado] = useState(Platform.OS === "web");
  const [disponivel, setDisponivel] = useState(false);
  const estado = useRef(AppState.currentState);

  async function pedir() {
    const r = await LocalAuthentication.authenticateAsync({ promptMessage: "Desbloquear o BiKô Aí", cancelLabel: "Cancelar" });
    if (r.success) setLiberado(true);
  }

  useEffect(() => {
    if (Platform.OS === "web" || !ativo) return;
    (async () => {
      const ok = (await LocalAuthentication.hasHardwareAsync()) && (await LocalAuthentication.isEnrolledAsync());
      setDisponivel(ok);
      if (!ok) setLiberado(true);
      else pedir();
    })();
    const sub = AppState.addEventListener("change", (novo) => {
      if (estado.current === "background" && novo === "active") setLiberado(false);
      estado.current = novo;
    });
    return () => sub.remove();
  }, [ativo]);

  useEffect(() => {
    if (!liberado && disponivel && AppState.currentState === "active") pedir();
  }, [liberado, disponivel]);

  return { liberado: liberado || !ativo, pedir };
}

function Navegacao() {
  const { usuario, pronto } = useSessao();
  const segmentos = useSegments();
  const { liberado, pedir } = useBloqueio(!!usuario);
  const publica = segmentos[0] === "login" || segmentos[0] === "cadastro";

  if (!pronto) {
    return <View style={{ flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: cores.fundo }}><ActivityIndicator color={cores.azul} /></View>;
  }
  if (!usuario && !publica) return <Redirect href="/login" />;
  if (usuario && publica) return <Redirect href="/" />;
  if (usuario && !liberado) {
    return (
      <LinearGradient colors={[...degradeK]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ flex: 1, alignItems: "center", justifyContent: "center", padding: 32, gap: 18 }}>
        <Image source={require("../assets/icon.png")} style={{ width: 88, height: 88, borderRadius: 22 }} />
        <Text style={{ color: "#fff", fontFamily: fontes.marca, fontSize: 24, textAlign: "center" }}>Bora pro próximo bico?</Text>
        <Text style={{ color: "rgba(255,255,255,0.9)", fontFamily: fontes.normal, textAlign: "center", fontSize: 15 }}>Use a digital ou o rosto do seu celular para entrar.</Text>
        <Pressable onPress={pedir} accessibilityRole="button" style={{ alignSelf: "stretch", backgroundColor: "#fff", borderRadius: 14, minHeight: 52, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8 }}>
          <Ionicons name="finger-print" size={22} color={cores.azul} />
          <Text style={{ color: cores.azul, fontFamily: fontes.semi, fontSize: 16 }}>Desbloquear</Text>
        </Pressable>
      </LinearGradient>
    );
  }
  return (
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: cores.fundo } }}>
      <Stack.Screen name="(tabs)" />
      <Stack.Screen name="login" />
      <Stack.Screen name="cadastro" />
      <Stack.Screen name="ajuda" options={{ presentation: "modal" }} />
      <Stack.Screen name="identidade" options={{ presentation: "modal" }} />
    </Stack>
  );
}

export default function Raiz() {
  const [fontesProntas] = useFonts({ Sora_400Regular, Sora_500Medium, Sora_600SemiBold, Sora_700Bold, Unbounded_600SemiBold, ...Ionicons.font });
  if (!fontesProntas) return null;
  return (
    <SafeAreaProvider>
      <SessaoProvider>
        <StatusBar style="dark" />
        <Navegacao />
      </SessaoProvider>
    </SafeAreaProvider>
  );
}
