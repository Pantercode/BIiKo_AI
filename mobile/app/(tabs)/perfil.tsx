import { router } from "expo-router";
import { useEffect, useState } from "react";
import { Alert, Platform, Pressable, Switch, Text, TextInput, View } from "react-native";
import { api } from "../../src/api";
import { useSessao } from "../../src/sessao";
import { LinearGradient } from "expo-linear-gradient";
import { cores, degradeK, fontes } from "../../src/tema";
import { Aviso, Botao, Campo, Cartao, Chips, Linha, s, Secao, Stepper, Tela, toque } from "../../src/ui";

const TURNOS = [{ valor: "manha", rotulo: "Manhã" }, { valor: "tarde", rotulo: "Tarde" }, { valor: "noite", rotulo: "Noite" }, { valor: "madrugada", rotulo: "Madrugada" }];
const DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"].map((r, i) => ({ valor: i, rotulo: r }));

function confirmar(titulo: string, msg: string): Promise<boolean> {
  if (Platform.OS === "web") return Promise.resolve(globalThis.confirm?.(`${titulo}\n\n${msg}`) ?? false);
  return new Promise((ok) => Alert.alert(titulo, msg, [{ text: "Cancelar", style: "cancel", onPress: () => ok(false) }, { text: "Confirmar", style: "destructive", onPress: () => ok(true) }]));
}

export default function Perfil() {
  const { usuario: u, atualizar, sair } = useSessao();
  const [msg, setMsg] = useState<{ tipo: "ok" | "erro"; texto: string } | null>(null);
  const [pix, setPix] = useState(u?.chave_pix ?? "");
  const [busca, setBusca] = useState("");
  const [achadas, setAchadas] = useState<any[]>([]);
  const [registro, setRegistro] = useState("");

  useEffect(() => {
    const t = setTimeout(() => {
      if (busca.length < 2) return setAchadas([]);
      api<any[]>(`/ocupacoes?q=${encodeURIComponent(busca)}&limite=5`).then(setAchadas).catch(() => {});
    }, 250);
    return () => clearTimeout(t);
  }, [busca]);

  if (!u) return null;

  async function salvar(campos: Record<string, unknown>, texto = "Salvo!") {
    try {
      await api("/auth/eu", { method: "PATCH", body: campos });
      await atualizar();
      toque("sucesso");
      setMsg({ tipo: "ok", texto });
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  async function addProfissao(o: any) {
    try {
      await api("/auth/eu/profissoes", { body: { ocupacao_codigo: o.codigo, registro_profissional: registro || null } });
      await atualizar();
      setBusca("");
      setRegistro("");
      setMsg({ tipo: "ok", texto: `${o.nome} adicionada.` });
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  async function cadastrarProfissao() {
    try {
      const r = await api("/ocupacoes/sugerir", { body: { nome: busca.trim(), confirmar: achadas.length > 0 } });
      if (r.status === "ja_existe") return addProfissao(r.ocupacao);
      if (r.status === "parecidas") {
        setAchadas(r.parecidas);
        setMsg({ tipo: "ok", texto: "Achamos parecidas: toque em uma delas ou toque de novo em Cadastrar." });
        return;
      }
      setBusca("");
      setMsg({ tipo: "ok", texto: r.mensagem ?? "Profissão enviada para aprovação." });
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  async function excluir() {
    if (!(await confirmar("Excluir conta", "Seus dados pessoais serão apagados e você sairá do app. Contratos ficam guardados para auditoria, sem seus dados."))) return;
    await api("/auth/eu", { method: "DELETE" });
    await sair();
  }

  const fidelidade = 100 - u.faltam_para_fidelidade;
  return (
    <Tela titulo="Perfil">
      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
      <Cartao>
        <View style={{ flexDirection: "row", gap: 14, alignItems: "center" }}>
          <LinearGradient colors={[...degradeK]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ width: 56, height: 56, borderRadius: 28, alignItems: "center", justifyContent: "center" }}>
            <Text style={{ fontFamily: fontes.marca, fontSize: 22, color: "#fff" }}>{u.nome[0]}</Text>
          </LinearGradient>
          <View>
            <Text style={s.linhaTitulo}>{u.nome}</Text>
            <Text style={s.linhaSub}>Nível {u.nivel}</Text>
          </View>
        </View>
        <View style={{ flexDirection: "row", marginTop: 16 }}>
          {[[u.bicos_concluidos, "bicos"], [u.nota_media ?? "-", "nota"], [Math.round(u.reputacao), "reputação"]].map(([v, r]) => (
            <View key={String(r)} style={{ flex: 1, alignItems: "center" }}>
              <Text style={{ fontFamily: fontes.marca, fontSize: 20, color: cores.texto }}>{String(v)}</Text>
              <Text style={s.linhaSub}>{r}</Text>
            </View>
          ))}
        </View>
        <View style={{ height: 6, backgroundColor: cores.borda, borderRadius: 3, marginTop: 14 }}>
          <View style={{ height: 6, width: `${Math.max(2, fidelidade)}%`, backgroundColor: cores.verde, borderRadius: 3 }} />
        </View>
        <Text style={[s.linhaSub, { fontSize: 12 }]}>
          Faltam {u.faltam_para_fidelidade} bicos para ganhar 4 bicos sem taxa.{u.bicos_sem_taxa > 0 ? ` Você tem ${u.bicos_sem_taxa} sem taxa!` : ""}
        </Text>
      </Cartao>

      <Secao>
        <Linha icone="qr-code" titulo="Identidade digital" subtitulo="QR para mostrar na chegada" aoTocar={() => router.push("/identidade")} />
        <Linha icone="shield-checkmark" cor={cores.verde} titulo="Segurança, treinamentos e kit" aoTocar={() => router.push("/seguranca")} />
        <Linha icone="medkit" cor={cores.vermelho} titulo="Preciso de ajuda" aoTocar={() => router.push("/ajuda")} ultimo />
      </Secao>

      <Secao titulo="Onde e quando você trabalha">
        <View style={{ padding: 14, gap: 14 }}>
          <Text style={s.linhaTitulo}>Distância máxima de casa</Text>
          <Stepper valor={u.raio_km} passo={1} min={1} max={60} formato={(v) => `${v} km`} aoMudar={(v) => salvar({ raio_km: v }, "Raio atualizado.")} />
          <Text style={s.linhaTitulo}>Turnos</Text>
          <Chips opcoes={TURNOS} valores={u.turnos} aoMudar={(v) => salvar({ turnos: v })} />
          <Text style={s.linhaTitulo}>Dias da semana</Text>
          <Chips opcoes={DIAS} valores={u.dias} aoMudar={(v) => salvar({ dias: v })} />
          <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
            <Text style={s.linhaTitulo}>Aceito trabalhar em feriados</Text>
            <Switch value={u.aceita_feriados} onValueChange={(v) => salvar({ aceita_feriados: v })} />
          </View>
        </View>
      </Secao>

      <Secao titulo="Minhas profissões" rodape="Profissões com registro (COREN, CRM...) pedem o número do registro.">
        {u.profissoes.map((p, i) => (
          <Linha key={p.ocupacao_codigo} icone="briefcase" titulo={p.nome} subtitulo={p.registro_profissional ?? undefined} ultimo={i === u.profissoes.length - 1 && false}
            direita={<Pressable onPress={() => api(`/auth/eu/profissoes/${p.ocupacao_codigo}`, { method: "DELETE" }).then(atualizar)} hitSlop={10}><Text style={{ color: cores.vermelho, fontFamily: fontes.semi }}>Remover</Text></Pressable>} />
        ))}
        <View style={{ padding: 14 }}>
          <TextInput value={busca} onChangeText={setBusca} placeholder="Adicionar profissão (ex.: cozinheiro)" placeholderTextColor="#9AA2B8" style={s.input} accessibilityLabel="Buscar profissão" />
          {achadas.length > 0 && <TextInput value={registro} onChangeText={setRegistro} placeholder="Registro profissional (se tiver)" placeholderTextColor="#9AA2B8" style={[s.input, { marginTop: 8 }]} />}
          {achadas.map((o) => (
            <Pressable key={o.codigo} onPress={() => addProfissao(o)} style={{ paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: cores.borda }}>
              <Text style={s.txt}>{o.nome}{o.registro_exigido ? ` · exige ${o.registro_exigido}` : ""}</Text>
            </Pressable>
          ))}
          {busca.trim().length >= 3 && (
            <Botao titulo={`Não achou? Cadastrar "${busca.trim()}"`} tipo="texto" aoTocar={cadastrarProfissao} />
          )}
        </View>
      </Secao>

      <Secao titulo="Pagamento e avisos">
        <View style={{ padding: 14 }}>
          <Campo rotulo="Chave Pix" value={pix} onChangeText={setPix} autoCapitalize="none" ajuda="CPF, e-mail, celular ou chave aleatória." />
          <Botao titulo="Salvar chave Pix" tipo="secundario" aoTocar={() => salvar({ chave_pix: pix }, "Chave Pix salva.")} desativado={!pix || pix === u.chave_pix} />
          {(["whatsapp", "email"] as const).map((c) => (
            <View key={c} style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 14 }}>
              <Text style={s.linhaTitulo}>Avisos de bicos por {c === "whatsapp" ? "WhatsApp" : "e-mail"}</Text>
              <Switch value={u.canais?.[c] !== false} onValueChange={(v) => salvar({ canais: { ...u.canais, [c]: v } })} />
            </View>
          ))}
        </View>
      </Secao>

      <Secao>
        <Linha icone="log-out" cor="#8A93AB" titulo="Sair" aoTocar={sair} />
        <Linha icone="trash" cor={cores.vermelho} titulo="Excluir conta" aoTocar={excluir} ultimo />
      </Secao>
    </Tela>
  );
}
