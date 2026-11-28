import { GraduationCap, Search, Sparkles, User, UserCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, brl } from "../api";
import { Aviso, Cabecalho, Stepper } from "../ui";

type Ocupacao = { codigo: string; nome: string; nivel: string; negociavel: boolean; registro_exigido: string | null };

const TIPOS = [
  { id: "ajudante", rotulo: "Ajudante", desc: "Sem experiência exigida", icone: User },
  { id: "profissional", rotulo: "Profissional", desc: "Já trabalhou na função", icone: UserCheck },
  { id: "especialista", rotulo: "Especialista", desc: "Técnico ou superior, com registro", icone: GraduationCap },
];

function amanha() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

export default function NovaVaga() {
  const navegar = useNavigate();
  const [passo, setPasso] = useState(0);
  const [erro, setErro] = useState<string | null>(null);
  const [busca, setBusca] = useState("");
  const [resultados, setResultados] = useState<Ocupacao[]>([]);
  const [ocup, setOcup] = useState<Ocupacao | null>(null);
  const [sugestao, setSugestao] = useState<any>(null);
  const [sim, setSim] = useState<any>(null);
  const [enviando, setEnviando] = useState(false);
  const [v, setV] = useState({
    tipo_colaborador: "ajudante", experiencia_meses: 0, atividades: "", requisitos: "", epi_extra: "", titulo: "",
    data_inicio: amanha(), hora_inicio: "08:00", horas_por_dia: 8, dias: 1, pessoas: 1, endereco: "",
    urgente: false, atendimento_em_casa: false, diaria: 150,
  });
  const set = (k: keyof typeof v, valor: unknown) => setV((x) => ({ ...x, [k]: valor }));

  useEffect(() => {
    if (ocup && busca === ocup.nome) return;
    const t = setTimeout(() => {
      if (busca.trim().length < 2) return setResultados([]);
      api<Ocupacao[]>(`/ocupacoes?q=${encodeURIComponent(busca)}&limite=8`).then(setResultados).catch(() => {});
    }, 250);
    return () => clearTimeout(t);
  }, [busca, ocup]);

  useEffect(() => {
    if (!ocup) return;
    api(`/ocupacoes/${ocup.codigo}/preco-sugerido?urgente=${v.urgente}`).then((s) => {
      setSugestao(s);
      setV((x) => ({ ...x, diaria: Number(s.sugerido) }));
    });
  }, [ocup, v.urgente]);

  useEffect(() => {
    if (passo !== 2) return;
    const q = new URLSearchParams({ diaria: String(v.diaria), data_inicio: v.data_inicio, dias: String(v.dias), hora_inicio: v.hora_inicio, horas_por_dia: String(v.horas_por_dia) });
    api(`/vagas/simular?${q}`).then(setSim).catch(() => setSim(null));
  }, [passo, v.diaria, v.data_inicio, v.dias, v.hora_inicio, v.horas_por_dia]);

  const [infoProf, setInfoProf] = useState<string | null>(null);

  async function cadastrarProfissao() {
    setErro(null);
    try {
      let r = await api("/ocupacoes/sugerir", { body: { nome: busca } });
      if (r.status === "ja_existe") return escolher(r.ocupacao);
      if (r.status === "parecidas") {
        setResultados(r.parecidas);
        if (!confirm(`Achamos profissões parecidas (${r.parecidas.map((p: Ocupacao) => p.nome).slice(0, 3).join(", ")}). Cadastrar "${busca}" mesmo assim?`)) return;
        r = await api("/ocupacoes/sugerir", { body: { nome: busca, confirmar: true } });
      }
      setInfoProf(r.mensagem ?? `"${busca}" já foi enviada para aprovação.`);
    } catch (e: any) {
      setErro(e.message);
    }
  }

  function escolher(o: Ocupacao) {
    setOcup(o);
    setBusca(o.nome);
    setResultados([]);
    set("tipo_colaborador", o.nivel);
  }

  function avancar() {
    setErro(null);
    if (passo === 0 && !ocup) return setErro("Escolha a profissão na lista.");
    if (passo === 0 && !v.atividades.trim()) return setErro("Conte o que a pessoa vai fazer.");
    setPasso(passo + 1);
  }

  async function publicar() {
    setErro(null);
    setEnviando(true);
    try {
      const r = await api("/vagas", { body: { ...v, ocupacao_codigo: ocup!.codigo, titulo: v.titulo || ocup!.nome, endereco: v.endereco || null } });
      navegar(`/vagas/${r.id}`, { state: { avisados: r.avisados } });
    } catch (e: any) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  const totalEstimado = sim ? Number(sim.total_diarias) * v.pessoas : 0;
  const nomesPassos = ["Quem você precisa", "Quando e onde", "Quanto paga"];

  return (
    <div style={{ maxWidth: 680 }}>
      <Cabecalho titulo="Publicar vaga" subtitulo={nomesPassos[passo]} />
      <div className="passos">{nomesPassos.map((n, i) => <div key={n} className={i <= passo ? "feito" : ""}>{n}</div>)}</div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}

      {passo === 0 && (
        <div className="cartao">
          <div className="campo">
            <label htmlFor="prof">Profissão</label>
            <div style={{ position: "relative" }}>
              <Search size={16} style={{ position: "absolute", left: 12, top: 14, color: "var(--texto-2)" }} />
              <input id="prof" style={{ paddingLeft: 36, width: "100%" }} placeholder="Ex.: cozinheiro, repositor, enfermeiro" value={busca} onChange={(e) => { setBusca(e.target.value); setOcup(null); }} />
            </div>
          </div>
          {resultados.length > 0 && (
            <div className="sugestoes">
              {resultados.map((o) => (
                <button key={o.codigo} type="button" onClick={() => escolher(o)}>
                  <span>{o.nome}</span><small style={{ color: "var(--texto-2)" }}>CBO {o.codigo}</small>
                </button>
              ))}
            </div>
          )}
          {!ocup && busca.trim().length >= 3 && (
            <div style={{ marginTop: -6, marginBottom: 14 }}>
              <button type="button" className="botao texto pequeno" onClick={cadastrarProfissao}>Não encontrou "{busca}"? Cadastrar essa profissão</button>
            </div>
          )}
          {infoProf && <Aviso tipo="ok">{infoProf}</Aviso>}
          {ocup && (
            <Aviso>
              {ocup.negociavel ? "O profissional poderá propor outro valor, sempre com justificativa." : "Preço fixo: quem aceitar primeiro fica com o bico."}
              {ocup.registro_exigido && ` Só profissionais com ${ocup.registro_exigido} recebem a oferta.`}
            </Aviso>
          )}
          <label style={{ fontWeight: 600, fontSize: 12, color: "var(--texto-2)" }}>Perfil do profissional</label>
          <div className="opcoes" style={{ marginTop: 6 }}>
            {TIPOS.map(({ id, rotulo, desc, icone: Icone }) => (
              <button key={id} type="button" className={`opcao ${v.tipo_colaborador === id ? "ativa" : ""}`} onClick={() => set("tipo_colaborador", id)}>
                <b><Icone size={16} /> {rotulo}</b><small>{desc}</small>
              </button>
            ))}
          </div>
          <div className="dupla">
            <div className="campo"><label>Experiência mínima (meses)</label><input type="number" min={0} value={v.experiencia_meses} onChange={(e) => set("experiencia_meses", Number(e.target.value))} /></div>
            <div className="campo"><label>Título da vaga (opcional)</label><input placeholder={ocup?.nome} value={v.titulo} onChange={(e) => set("titulo", e.target.value)} /></div>
          </div>
          <div className="campo"><label>O que a pessoa vai fazer</label><textarea rows={3} placeholder="Ex.: repor hortifrúti e organizar gôndolas" value={v.atividades} onChange={(e) => set("atividades", e.target.value)} /></div>
          <div className="campo"><label>Precisa saber (opcional)</label><input placeholder="Ex.: saber usar fatiador, carregar até 20 kg" value={v.requisitos} onChange={(e) => set("requisitos", e.target.value)} /></div>
          <div className="campo"><label>Equipamento extra fornecido no local (opcional)</label><input placeholder="Ex.: luva térmica, touca" value={v.epi_extra} onChange={(e) => set("epi_extra", e.target.value)} /></div>
          <button className="botao cheio" onClick={avancar}>Continuar</button>
        </div>
      )}

      {passo === 1 && (
        <div className="cartao">
          <div className="dupla">
            <div className="campo"><label>Data do primeiro dia</label><input type="date" min={new Date().toISOString().slice(0, 10)} value={v.data_inicio} onChange={(e) => set("data_inicio", e.target.value)} /></div>
            <div className="campo"><label>Horário de entrada</label><input type="time" value={v.hora_inicio} onChange={(e) => set("hora_inicio", e.target.value)} /></div>
          </div>
          <div className="tripla">
            <div className="campo"><label>Horas por dia</label><select value={v.horas_por_dia} onChange={(e) => set("horas_por_dia", Number(e.target.value))}>{Array.from({ length: 11 }, (_, i) => i + 2).map((h) => <option key={h}>{h}</option>)}</select></div>
            <div className="campo"><label>Quantos dias</label><input type="number" min={1} max={30} value={v.dias} onChange={(e) => set("dias", Number(e.target.value))} /></div>
            <div className="campo"><label>Quantas pessoas</label><input type="number" min={1} max={100} value={v.pessoas} onChange={(e) => set("pessoas", Number(e.target.value))} /></div>
          </div>
          <div className="campo"><label>Endereço do serviço</label><input placeholder="Em branco = endereço do cadastro" value={v.endereco} onChange={(e) => set("endereco", e.target.value)} /></div>
          <label className="check"><input type="checkbox" checked={v.urgente} onChange={(e) => set("urgente", e.target.checked)} /> Urgente (aparece primeiro, com selo amarelo)</label>
          <label className="check"><input type="checkbox" checked={v.atendimento_em_casa} onChange={(e) => set("atendimento_em_casa", e.target.checked)} /> Atendimento em casa (você confere a identidade e passa um código de 4 dígitos)</label>
          <div className="dupla" style={{ marginTop: 10 }}>
            <button className="botao secundario" onClick={() => setPasso(0)}>Voltar</button>
            <button className="botao" onClick={avancar}>Continuar</button>
          </div>
        </div>
      )}

      {passo === 2 && (
        <div className="cartao">
          <label style={{ fontWeight: 600, fontSize: 12, color: "var(--texto-2)" }}>Diária ({v.horas_por_dia}h)</label>
          <div style={{ margin: "12px 0" }}><Stepper valor={v.diaria} min={50} onChange={(n) => set("diaria", n)} /></div>
          {sugestao && (
            <Aviso>
              <Sparkles size={14} style={{ verticalAlign: -2 }} /> Sugestão: <b>{brl(sugestao.sugerido)}</b> (faixa {brl(sugestao.minimo)} a {brl(sugestao.maximo)}, base: {sugestao.fonte}).
            </Aviso>
          )}
          {sim && (
            <div className="lista" style={{ marginBottom: 14 }}>
              {sim.dias.map((d: any) => (
                <div className="linha" key={d.data}>
                  <div className="meio"><b>{new Date(d.data + "T12:00").toLocaleDateString("pt-BR", { weekday: "short", day: "2-digit", month: "2-digit" })}</b><small>{d.descricao || "sem adicionais"}</small></div>
                  <div className="valor">{brl(d.valor)}</div>
                </div>
              ))}
              <div className="linha">
                <div className="meio"><b>Total estimado</b><small>{v.pessoas} pessoa(s) · sem transporte (calculado por distância ao contratar)</small></div>
                <div className="valor" style={{ fontSize: 18 }}>{brl(totalEstimado)}</div>
              </div>
            </div>
          )}
          <div className="dupla">
            <button className="botao secundario" onClick={() => setPasso(1)}>Voltar</button>
            <button className="botao" disabled={enviando} onClick={publicar}>{enviando ? "Publicando..." : "Publicar vaga"}</button>
          </div>
        </div>
      )}
    </div>
  );
}
