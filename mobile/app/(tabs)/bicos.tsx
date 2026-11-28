import Ionicons from "@expo/vector-icons/Ionicons";
import { router } from "expo-router";
import { Pressable, Text, View } from "react-native";
import { api, brl, diaSemana } from "../../src/api";
import { useDados, useSessao } from "../../src/sessao";
import { cores, fontes } from "../../src/tema";
import { Aviso, Botao, Destaque, Esqueleto, Selo, Tela, toque, Vazio } from "../../src/ui";

const TIPOS: Record<string, string> = { ajudante: "Ajudante (sem experiência)", profissional: "Profissional", especialista: "Especialista com registro" };

export default function Bicos() {
  const { usuario } = useSessao();
  const vagas = useDados(() => api<any[]>("/vagas"));
  const status = useDados(() => api("/seguranca/status"));
  const n = vagas.dados?.length;
  const cidade = usuario?.cidade ?? "sua cidade";
  const subtitulo = n === undefined ? `Perto de você em ${cidade}` : `${n} perto de você em ${cidade}, até ${usuario?.raio_km ?? 10} km de casa`;

  return (
    <Tela titulo="Bicos" subtitulo={subtitulo} aoAtualizar={vagas.puxar} atualizando={vagas.atualizando}>
      {status.dados && !status.dados.pode_candidatar && (
        <Pressable onPress={() => router.push("/seguranca")} accessibilityRole="button">
          <Destaque tipo="sol">
            <Text style={{ fontFamily: fontes.marca, fontSize: 19, color: cores.tinta }}>Falta pouco pro seu 1º bico</Text>
            <Text style={{ fontFamily: fontes.normal, fontSize: 14, color: cores.tinta, marginTop: 6 }}>Termo, 3 treinamentos rapidinhos, kit e chave Pix. Uns 6 minutos.</Text>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 6, marginTop: 12 }}>
              <Text style={{ fontFamily: fontes.semi, fontSize: 15, color: cores.tinta }}>Terminar agora</Text>
              <Ionicons name="chevron-forward" size={18} color={cores.tinta} />
            </View>
          </Destaque>
        </Pressable>
      )}
      {vagas.erro && <Aviso tipo="erro">{vagas.erro}</Aviso>}
      {!vagas.dados ? <Esqueleto linhas={4} altura={110} /> : vagas.dados.length === 0 ? (
        <Vazio icone="search" titulo="Nenhum bico por perto agora" texto="Te avisamos por WhatsApp e e-mail quando aparecer. Aumentar o raio no Perfil mostra mais vagas."
          acao={<Botao titulo="Ajustar raio e turnos" tipo="secundario" aoTocar={() => router.push("/perfil")} />} />
      ) : (
        <View style={{ gap: 12, marginTop: 16 }}>
          {vagas.dados.map((v) => (
            <Pressable key={v.id} onPress={() => { toque(); router.push(`/vaga/${v.id}`); }} accessibilityRole="button"
              style={({ pressed }) => ({ backgroundColor: cores.cartao, borderRadius: 16, padding: 16, opacity: pressed ? 0.85 : 1 })}>
              <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 10 }}>
                <View style={{ flex: 1 }}>
                  <Text style={{ fontFamily: fontes.semi, fontSize: 16, color: cores.texto }}>{v.titulo}</Text>
                  <Text style={{ fontFamily: fontes.normal, fontSize: 13, color: cores.texto2 }}>{TIPOS[v.tipo_colaborador]}</Text>
                </View>
                <View style={{ alignItems: "flex-end" }}>
                  <Text style={{ fontFamily: fontes.marca, fontSize: 17, color: cores.verde }}>{brl(v.diaria)}</Text>
                  <Text style={{ fontFamily: fontes.normal, fontSize: 11, color: cores.texto2 }}>por dia</Text>
                </View>
              </View>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 6, marginTop: 10 }}>
                <Ionicons name="calendar-outline" size={14} color={cores.texto2} />
                <Text style={{ fontFamily: fontes.normal, fontSize: 13, color: cores.texto2 }}>{diaSemana(v.data_inicio)} · {v.dias} dia(s) · {v.horas_por_dia}h/dia · {v.hora_inicio}</Text>
              </View>
              {v.distancia_km !== null && (
                <View style={{ flexDirection: "row", alignItems: "center", gap: 6, marginTop: 4 }}>
                  <Ionicons name="location-outline" size={14} color={cores.texto2} />
                  <Text style={{ fontFamily: fontes.normal, fontSize: 13, color: cores.texto2 }}>{String(v.distancia_km).replace(".", ",")} km de casa</Text>
                </View>
              )}
              <View style={{ flexDirection: "row", gap: 6, marginTop: 10, flexWrap: "wrap" }}>
                {v.urgente && <Selo texto="Urgente" cor="amarelo" />}
                <Selo texto={v.negociavel ? "Negociável" : "Preço fixo"} cor={v.negociavel ? "azul" : "cinza"} />
                {v.ja_candidatou && <Selo texto="Você já pediu" cor="verde" />}
              </View>
            </Pressable>
          ))}
        </View>
      )}
    </Tela>
  );
}
