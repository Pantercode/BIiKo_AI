import { router } from "expo-router";
import * as Linking from "expo-linking";
import { useState } from "react";
import { Image, KeyboardAvoidingView, Platform, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { api, idAparelho, WEB_URL } from "../src/api";
import { useSessao } from "../src/sessao";
import { cores, fontes } from "../src/tema";
import { Aviso, Botao, Campo, toque } from "../src/ui";

export default function Login() {
  const { entrar } = useSessao();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [codigo, setCodigo] = useState("");
  const [pedeCodigo, setPedeCodigo] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(false);

  async function enviar() {
    setErro(null);
    setCarregando(true);
    try {
      const device_id = await idAparelho();
      if (pedeCodigo) {
        const r = await api("/auth/codigo", { body: { email, device_id, codigo } });
        toque("sucesso");
        return entrar(r.token, r.usuario);
      }
      const r = await api("/auth/login", { body: { email, senha, device_id } });
      if (r.requer_codigo) {
        setPedeCodigo(true);
        setInfo(r.mensagem + (r.codigo_dev ? ` (teste: ${r.codigo_dev})` : ""));
      } else if (r.usuario.tipo !== "colaborador") {
        setErro("Esta conta é de empresa. Use o portal das empresas no computador.");
      } else {
        toque("sucesso");
        await entrar(r.token, r.usuario);
      }
    } catch (e: any) {
      toque("erro");
      setErro(e.message);
    } finally {
      setCarregando(false);
    }
  }

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: cores.fundo }}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ padding: 24, flexGrow: 1, justifyContent: "center" }} keyboardShouldPersistTaps="handled">
          <View style={{ alignItems: "center", marginBottom: 28 }}>
            <Image source={require("../assets/icon.png")} style={{ width: 84, height: 84, borderRadius: 20 }} />
            <Text style={{ fontFamily: fontes.marca, fontSize: 28, color: cores.texto, marginTop: 16, textAlign: "center" }}>Tem bico?{"\n"}BiKô Aí.</Text>
            <Text style={{ fontFamily: fontes.normal, color: cores.texto2, textAlign: "center", marginTop: 8 }}>
              Entre uma vez com e-mail e senha. Depois, é só a digital ou o rosto.
            </Text>
          </View>
          {erro && <Aviso tipo="erro">{erro}</Aviso>}
          {info && <Aviso>{info}</Aviso>}
          <View style={{ marginTop: 12 }}>
            {!pedeCodigo ? (
              <>
                <Campo rotulo="E-mail" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" autoComplete="email" textContentType="emailAddress" />
                <Campo rotulo="Senha" value={senha} onChangeText={setSenha} secureTextEntry autoComplete="password" textContentType="password" />
              </>
            ) : (
              <Campo rotulo="Código de 6 dígitos" value={codigo} onChangeText={setCodigo} keyboardType="number-pad" maxLength={6} textContentType="oneTimeCode" />
            )}
          </View>
          <Botao titulo={pedeCodigo ? "Confirmar código" : "Entrar"} aoTocar={enviar} carregando={carregando} desativado={!email || (!pedeCodigo && !senha)} />
          <Text style={{ fontFamily: fontes.normal, color: cores.texto2, textAlign: "center", marginTop: 22 }}>Ainda não tem conta?</Text>
          <Botao titulo="Criar conta grátis" tipo="texto" aoTocar={() => router.push("/cadastro")} />
          <Text style={{ fontFamily: fontes.normal, color: cores.texto2, textAlign: "center", fontSize: 12, marginTop: 8 }}>
            Ao continuar você aceita os Termos de Uso e a Política de Privacidade.
          </Text>
          <Botao titulo="Sou empresa ou família: quero contratar" tipo="texto" aoTocar={() => Linking.openURL(WEB_URL)} estilo={{ marginTop: 18 }} />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
