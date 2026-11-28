import Ionicons from "@expo/vector-icons/Ionicons";
import { Text, View } from "react-native";
import { cores, fontes } from "./tema";

export const STATUS_BICO: Record<string, [string, "azul" | "verde" | "amarelo" | "vermelho" | "cinza"]> = {
  aguardando_pix: ["Aguardando Pix", "amarelo"],
  confirmado: ["Confirmado: pode ir", "azul"],
  em_andamento: ["Em andamento", "verde"],
  concluido: ["Concluído", "azul"],
  repassado: ["Pago", "verde"],
  disputa: ["Em análise", "vermelho"],
  cancelado: ["Cancelado", "cinza"],
  falta: ["Falta", "vermelho"],
};

export function Detalhe({ icone, texto }: { icone: any; texto: string }) {
  return (
    <View style={{ flexDirection: "row", gap: 8, alignItems: "flex-start", marginTop: 6 }}>
      <Ionicons name={icone} size={15} color={cores.texto2} style={{ marginTop: 1 }} />
      <Text style={{ fontFamily: fontes.normal, fontSize: 13, color: cores.texto2, flex: 1 }}>{texto}</Text>
    </View>
  );
}
