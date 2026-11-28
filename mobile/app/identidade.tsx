import Ionicons from "@expo/vector-icons/Ionicons";
import { router } from "expo-router";
import { useEffect, useState } from "react";
import { Image, Text, View } from "react-native";
import QRCode from "react-native-qrcode-svg";
import { api, WEB_URL } from "../src/api";
import { LinearGradient } from "expo-linear-gradient";
import { cores, degradeK, fontes } from "../src/tema";
import { Aviso, Esqueleto, Tela } from "../src/ui";

/** Cartão com foto verificada e QR Code que muda a cada 5 minutos. */
export default function Identidade() {
  const [d, setD] = useState<any>(null);
  const [resta, setResta] = useState(0);
  const [erro, setErro] = useState<string | null>(null);

  async function carregar() {
    try {
      const r = await api("/identidade/qr");
      setD(r);
      setResta(r.expira_em_s);
    } catch (e: any) {
      setErro(e.message);
    }
  }

  useEffect(() => { carregar(); }, []);
  useEffect(() => {
    const t = setInterval(() => setResta((s) => {
      if (s <= 1) { carregar(); return 0; }
      return s - 1;
    }), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <Tela titulo="Minha identidade" voltar={() => router.back()}>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!d ? <Esqueleto linhas={1} altura={420} /> : (
        <View style={{ borderRadius: 22, overflow: "hidden", marginTop: 16, backgroundColor: cores.cartao }}>
          <LinearGradient colors={[...degradeK]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ alignItems: "center", padding: 24, gap: 10 }}>
            {d.foto_url ? <Image source={{ uri: d.foto_url }} style={{ width: 110, height: 110, borderRadius: 55, borderWidth: 4, borderColor: "#fff" }} /> : (
              <View style={{ width: 110, height: 110, borderRadius: 55, backgroundColor: cores.azulClaro, alignItems: "center", justifyContent: "center" }}>
                <Text style={{ fontFamily: fontes.marca, fontSize: 40, color: cores.azul }}>{d.nome[0]}</Text>
              </View>
            )}
            <Text style={{ fontFamily: fontes.marca, color: "#fff", fontSize: 20 }}>{d.nome}</Text>
            {d.verificado && (
              <View style={{ flexDirection: "row", gap: 6, alignItems: "center", backgroundColor: "#fff", paddingHorizontal: 10, paddingVertical: 4, borderRadius: 99 }}>
                <Ionicons name="checkmark-circle" size={14} color={cores.verde} />
                <Text style={{ color: cores.verde, fontFamily: fontes.semi, fontSize: 12 }}>Identidade verificada</Text>
              </View>
            )}
          </LinearGradient>
          <View style={{ flexDirection: "row", paddingVertical: 14 }}>
            {[[d.nivel, "nível"], [d.bicos, "bicos"], [Math.round(d.reputacao), "reputação"]].map(([v, r]) => (
              <View key={r} style={{ flex: 1, alignItems: "center" }}>
                <Text style={{ fontFamily: fontes.semi, fontSize: 16, color: cores.texto }}>{v}</Text>
                <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.texto2 }}>{r}</Text>
              </View>
            ))}
          </View>
          <View style={{ alignItems: "center", padding: 20, gap: 10 }}>
            <QRCode value={`${WEB_URL}/identidade/${d.token}`} size={200} />
            <Text style={{ fontFamily: fontes.normal, fontSize: 12, color: cores.texto2 }}>Novo código em {resta}s</Text>
          </View>
        </View>
      )}
      <Text style={{ fontFamily: fontes.normal, fontSize: 13, color: cores.texto2, textAlign: "center", marginTop: 16 }}>
        Mostre para quem vai te receber. A pessoa aponta a câmera do celular e confere sua foto.
      </Text>
    </Tela>
  );
}
