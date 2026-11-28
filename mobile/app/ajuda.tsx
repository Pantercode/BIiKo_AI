import Ionicons from "@expo/vector-icons/Ionicons";
import { router, useLocalSearchParams } from "expo-router";
import * as Linking from "expo-linking";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { api } from "../src/api";
import { localizacao } from "../src/fotos";
import { cores, fontes } from "../src/tema";
import { Aviso, Botao, Campo, Chips, Secao, Tela, toque } from "../src/ui";

const TIPOS = [
  { valor: "acidente", rotulo: "Acidente" }, { valor: "passei_mal", rotulo: "Passei mal" }, { valor: "assedio", rotulo: "Assédio" },
  { valor: "local_inseguro", rotulo: "Local inseguro" }, { valor: "pagamento", rotulo: "Pagamento" }, { valor: "outro", rotulo: "Outro" },
];

export default function Ajuda() {
  const { contrato } = useLocalSearchParams<{ contrato?: string }>();
  const [tipo, setTipo] = useState("acidente");
  const [grave, setGrave] = useState(false);
  const [desc, setDesc] = useState("");
  const [res, setRes] = useState<any>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar() {
    setEnviando(true);
    setErro(null);
    try {
      const pos = await localizacao().catch(() => null);
      const r = await api("/ocorrencias", { body: { tipo, descricao: desc, gravidade: grave ? "alta" : "media", contrato_id: contrato ? Number(contrato) : null, ...(pos ?? {}) } });
      toque("sucesso");
      setRes(r);
    } catch (e: any) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Tela titulo="Preciso de ajuda" voltar={() => router.back()}
      rodape={!res && <Botao titulo="Enviar para a equipe" aoTocar={enviar} carregando={enviando} desativado={desc.trim().length < 3} />}>
      <Pressable onPress={() => { toque("erro"); Linking.openURL("tel:192"); }} accessibilityRole="button" accessibilityLabel="Ligar 192"
        style={{ backgroundColor: cores.vermelho, borderRadius: 18, padding: 20, marginTop: 16, flexDirection: "row", alignItems: "center", gap: 14 }}>
        <Ionicons name="call" size={32} color="#fff" />
        <Text style={{ fontFamily: fontes.marca, fontSize: 20, color: "#fff", flex: 1 }}>Emergência?{"\n"}Ligue 192</Text>
      </Pressable>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {res ? (
        <Aviso tipo="ok">
          {res.seguro_acionado ? "A equipe do seguro foi acionada e vai falar com você. Você também recebe a confirmação por WhatsApp e e-mail." : "Recebemos. Nossa equipe vai responder em breve."}
        </Aviso>
      ) : (
        <>
          <Secao titulo="O que aconteceu?">
            <Text style={{ padding: 14, paddingBottom: 0, fontFamily: fontes.normal, color: cores.texto2 }}>Escolha o tipo</Text>
            <View style={{ padding: 14 }}><Chips opcoes={TIPOS} valores={[tipo]} multiplo={false} aoMudar={(v) => setTipo(v[0])} /></View>
          </Secao>
          <View style={{ marginVertical: 14 }}>
            <Chips opcoes={[{ valor: "s", rotulo: "É grave (machucado sério, sangramento, desmaio)" }]} valores={grave ? ["s"] : []} aoMudar={(v) => setGrave(v.length > 0)} />
          </View>
          <Campo rotulo="Conte o que aconteceu" value={desc} onChangeText={setDesc} multiline />
          <Aviso>Enviamos sua localização junto, para a equipe saber onde você está.</Aviso>
        </>
      )}
    </Tela>
  );
}
