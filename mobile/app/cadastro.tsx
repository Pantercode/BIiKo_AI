import Ionicons from "@expo/vector-icons/Ionicons";
import { router } from "expo-router";
import { useEffect, useState } from "react";
import { Image, Pressable, Text, View } from "react-native";
import { api } from "../src/api";
import { anexar, localizacao, tirarFoto, type Foto } from "../src/fotos";
import { storage } from "../src/storage";
import { cores, fontes } from "../src/tema";
import { Aviso, Botao, Campo, Cartao, Stepper, Tela, toque } from "../src/ui";

const CHAVE = "bikoai_cadastro_token";

function mascaraData(v: string) {
  const d = v.replace(/\D/g, "").slice(0, 8);
  return [d.slice(0, 2), d.slice(2, 4), d.slice(4, 8)].filter(Boolean).join("/");
}

function CaixaFoto({ rotulo, foto, aoTocar, icone }: { rotulo: string; foto: Foto | null; aoTocar: () => void; icone: any }) {
  return (
    <Pressable onPress={aoTocar} accessibilityRole="button" accessibilityLabel={rotulo}
      style={{ flex: 1, aspectRatio: 0.78, borderRadius: 14, backgroundColor: cores.cartao, borderWidth: 1.5, borderStyle: "dashed", borderColor: foto ? cores.verde : "#C4CBE0", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
      {foto ? <Image source={{ uri: foto.uri }} style={{ width: "100%", height: "100%" }} /> : (
        <>
          <Ionicons name={icone} size={28} color={cores.azul} />
          <Text style={{ fontFamily: fontes.semi, fontSize: 12, color: cores.texto2, marginTop: 6, textAlign: "center" }}>{rotulo}</Text>
        </>
      )}
    </Pressable>
  );
}

export default function Cadastro() {
  const [passo, setPasso] = useState<"dados" | "fotos" | "analise">("dados");
  const [token, setToken] = useState<string | null>(null);
  const [f, setF] = useState({ nome: "", cpf: "", nascimento: "", email: "", whatsapp: "", cep: "", numero: "", endereco: "", bairro: "", cidade: "Belo Horizonte" });
  const [raio, setRaio] = useState(10);
  const [fotos, setFotos] = useState<Record<string, Foto | null>>({ selfie: null, doc_frente: null, doc_verso: null });
  const [status, setStatus] = useState<{ status: string; motivo?: string | null } | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(false);
  const set = (k: keyof typeof f) => (v: string) => setF((x) => ({ ...x, [k]: v }));

  // retoma um cadastro em andamento
  useEffect(() => {
    storage.get(CHAVE).then(async (t) => {
      if (!t) return;
      try {
        const s = await api(`/cadastro/${t}/status`);
        setToken(t);
        setStatus(s);
        setPasso(s.status === "pendente_docs" || s.status === "reprovado" ? "fotos" : "analise");
      } catch {
        storage.remove(CHAVE);
      }
    });
  }, []);

  const [cepInfo, setCepInfo] = useState<{ tipo: "buscando" | "ok" | "erro"; texto: string } | null>(null);

  /** Máscara 00000-000; ao completar os 8 dígitos, busca e preenche o endereço na hora. */
  async function digitarCep(valor: string) {
    const d = valor.replace(/\D/g, "").slice(0, 8);
    setF((x) => ({ ...x, cep: d.length > 5 ? `${d.slice(0, 5)}-${d.slice(5)}` : d }));
    if (d.length < 8) return setCepInfo(null);
    setCepInfo({ tipo: "buscando", texto: "Buscando endereço..." });
    try {
      const r = await api(`/cadastro/cep/${d}`);
      setF((x) => ({ ...x, endereco: r.endereco ?? x.endereco, bairro: r.bairro ?? x.bairro, cidade: r.cidade ?? x.cidade }));
      setCepInfo({ tipo: "ok", texto: `Achamos: ${r.cidade}/${r.uf}. Agora é só o número.` });
      toque("sucesso");
    } catch {
      setCepInfo({ tipo: "erro", texto: "Não achamos esse CEP. Confira os números ou escreva o endereço abaixo." });
    }
  }

  async function enviarDados() {
    setErro(null);
    setCarregando(true);
    try {
      const [d, m, a] = f.nascimento.split("/");
      const pos = await localizacao().catch(() => null);
      const r = await api("/cadastro/colaborador", { body: { ...f, nascimento: `${a}-${m}-${d}`, raio_km: raio, lat: pos?.lat ?? null, lng: pos?.lng ?? null } });
      await storage.set(CHAVE, r.token);
      setToken(r.token);
      setPasso("fotos");
      toque("sucesso");
    } catch (e: any) {
      setErro(e.message);
      toque("erro");
    } finally {
      setCarregando(false);
    }
  }

  async function foto(campo: string) {
    try {
      const nova = await tirarFoto(campo === "selfie");
      if (nova) setFotos((x) => ({ ...x, [campo]: nova }));
    } catch (e: any) {
      setErro(e.message);
    }
  }

  async function enviarFotos() {
    setErro(null);
    setCarregando(true);
    try {
      const form = new FormData();
      for (const [campo, ft] of Object.entries(fotos)) if (ft) await anexar(form, campo, ft);
      const r = await api(`/cadastro/${token}/documentos`, { form });
      setStatus(r);
      setPasso("analise");
      toque("sucesso");
    } catch (e: any) {
      setErro(e.message);
    } finally {
      setCarregando(false);
    }
  }

  async function verStatus() {
    try {
      setStatus(await api(`/cadastro/${token}/status`));
    } catch (e: any) {
      setErro(e.message);
    }
  }

  if (passo === "analise") {
    const reprovado = status?.status === "reprovado";
    const aprovado = status?.status === "aprovado" || status?.status === "ativo";
    return (
      <Tela titulo={aprovado ? "Aprovado!" : reprovado ? "Precisamos de fotos novas" : "Cadastro em análise"} voltar={() => router.replace("/login")}
        rodape={reprovado ? <Botao titulo="Tirar fotos novas" aoTocar={() => setPasso("fotos")} /> : <Botao titulo="Atualizar" tipo="secundario" aoTocar={verStatus} />}>
        <Cartao>
          <Ionicons name={aprovado ? "checkmark-circle" : reprovado ? "alert-circle" : "time"} size={48} color={aprovado ? cores.verde : reprovado ? cores.vermelho : cores.azul} />
          <Text style={{ fontFamily: fontes.normal, fontSize: 15, color: cores.texto, marginTop: 12 }}>
            {aprovado ? "Enviamos um link para seu e-mail. Crie sua senha por ele (vale por 48 horas) e depois entre aqui no app."
              : reprovado ? status?.motivo ?? "Não conseguimos confirmar sua identidade."
              : "Nossa equipe está conferindo sua selfie e seu documento. Você recebe o resultado por e-mail e WhatsApp."}
          </Text>
        </Cartao>
        {aprovado && <Botao titulo="Já criei minha senha: entrar" tipo="texto" aoTocar={async () => { await storage.remove(CHAVE); router.replace("/login"); }} estilo={{ marginTop: 16 }} />}
      </Tela>
    );
  }

  if (passo === "fotos") {
    const prontas = fotos.selfie && fotos.doc_frente;
    return (
      <Tela titulo="Fotos" subtitulo="Selfie e documento (RG ou CNH), pela câmera. Boa luz e sem óculos escuros." voltar={() => setPasso("dados")}
        rodape={<Botao titulo="Enviar para análise" aoTocar={enviarFotos} carregando={carregando} desativado={!prontas} />}>
        {erro && <Aviso tipo="erro">{erro}</Aviso>}
        {status?.motivo && <Aviso tipo="atencao">{status.motivo}</Aviso>}
        <View style={{ flexDirection: "row", gap: 10, marginTop: 16 }}>
          <CaixaFoto rotulo="Selfie" icone="happy-outline" foto={fotos.selfie} aoTocar={() => foto("selfie")} />
          <CaixaFoto rotulo="Documento frente" icone="card-outline" foto={fotos.doc_frente} aoTocar={() => foto("doc_frente")} />
          <CaixaFoto rotulo="Documento verso" icone="card-outline" foto={fotos.doc_verso} aoTocar={() => foto("doc_verso")} />
        </View>
        <Aviso>Sua selfie aprovada vira a foto da sua identidade digital. As fotos ficam protegidas e só a equipe de análise vê.</Aviso>
      </Tela>
    );
  }

  return (
    <Tela titulo="Criar conta" subtitulo="Seus dados, depois selfie e documento. A senha você cria após a aprovação." voltar={() => router.back()}
      rodape={<Botao titulo="Continuar" aoTocar={enviarDados} carregando={carregando} desativado={!f.nome || !f.cpf || f.nascimento.length < 10 || !f.email || !f.whatsapp || !f.cep || !f.numero} />}>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <View style={{ marginTop: 16 }}>
        <Campo rotulo="Nome completo" value={f.nome} onChangeText={set("nome")} autoComplete="name" textContentType="name" />
        <Campo rotulo="CPF" value={f.cpf} onChangeText={set("cpf")} keyboardType="number-pad" />
        <Campo rotulo="Data de nascimento" placeholder="dd/mm/aaaa" value={f.nascimento} onChangeText={(v) => set("nascimento")(mascaraData(v))} keyboardType="number-pad" ajuda="Precisa ter 18 anos ou mais." />
        <Campo rotulo="E-mail" value={f.email} onChangeText={set("email")} autoCapitalize="none" keyboardType="email-address" />
        <Campo rotulo="WhatsApp" value={f.whatsapp} onChangeText={set("whatsapp")} keyboardType="phone-pad" />
        <View style={{ flexDirection: "row", gap: 10 }}>
          <View style={{ flex: 1 }}>
            <Campo rotulo="CEP" value={f.cep} onChangeText={digitarCep} keyboardType="number-pad" placeholder="00000-000" maxLength={9} textContentType="postalCode" autoComplete="postal-code" />
          </View>
          <View style={{ width: 110 }}><Campo rotulo="Número" value={f.numero} onChangeText={set("numero")} keyboardType="numbers-and-punctuation" /></View>
        </View>
        {cepInfo && (
          <Text accessibilityLiveRegion="polite" style={{ fontFamily: fontes.media, fontSize: 13, marginTop: -6, marginBottom: 12, color: cepInfo.tipo === "erro" ? cores.vermelho : cepInfo.tipo === "ok" ? cores.verde : cores.texto2 }}>
            {cepInfo.texto}
          </Text>
        )}
        {(cepInfo?.tipo === "ok" || cepInfo?.tipo === "erro" || !!f.endereco) && (
          <>
            <Campo rotulo="Endereço" value={f.endereco} onChangeText={set("endereco")} autoComplete="street-address" />
            <View style={{ flexDirection: "row", gap: 10 }}>
              <View style={{ flex: 1 }}><Campo rotulo="Bairro" value={f.bairro} onChangeText={set("bairro")} /></View>
              <View style={{ flex: 1 }}><Campo rotulo="Cidade" value={f.cidade} onChangeText={set("cidade")} /></View>
            </View>
          </>
        )}
        <Cartao>
          <Text style={{ fontFamily: fontes.semi, color: cores.texto, marginBottom: 10 }}>Até onde você topa ir?</Text>
          <Stepper valor={raio} passo={1} min={1} max={60} aoMudar={setRaio} formato={(v) => `${v} km`} rotulo="Distância máxima de casa" />
        </Cartao>
      </View>
    </Tela>
  );
}
