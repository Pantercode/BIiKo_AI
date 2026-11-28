import { MessageSquareQuote, Star, Users } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, brl, dataBR } from "../api";
import { Aviso, Cabecalho, Esqueleto, Selo, Stepper, useDados, vibrar, Vazio } from "../ui";

function Candidato({ p, anunciado, aoMudar }: { p: any; anunciado: number; aoMudar: () => void }) {
  const [valor, setValor] = useState(Number(p.valor_atual));
  const [erro, setErro] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const dif = Number(p.diferenca);

  async function agir(caminho: string, body?: unknown) {
    setErro(null);
    setOcupado(true);
    try {
      await api(`/propostas/${p.id}/${caminho}`, { method: "POST", body });
      vibrar();
      aoMudar();
    } catch (e: any) {
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div className="cartao">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
        <div>
          <b>{p.colaborador?.nome}</b>
          <div style={{ color: "var(--texto-2)", fontSize: 12, display: "flex", gap: 6, alignItems: "center" }}>
            <Star size={12} /> {p.colaborador?.nivel} · {p.colaborador?.bicos_concluidos} {p.colaborador?.bicos_concluidos === 1 ? "bico" : "bicos"}
          </div>
        </div>
        {p.status === "aberta" ? <Selo cor={p.sua_vez ? "amarelo" : "azul"} texto={p.sua_vez ? "Aguardando você" : "Aguardando profissional"} /> : <Selo cor={p.status === "aceita" ? "verde" : "cinza"} texto={p.status} />}
      </div>
      <div style={{ marginTop: 12 }}>
        <span style={{ fontFamily: "Unbounded", fontSize: 20 }}>{brl(p.valor_atual)}</span> / dia
        {dif !== 0 && <div style={{ fontSize: 12, color: dif > 0 ? "#9a6b00" : "var(--verde)" }}>{brl(Math.abs(dif))} {dif > 0 ? "acima" : "abaixo"} do anunciado</div>}
      </div>
      {p.justificativa && <div className="justificativa"><MessageSquareQuote size={16} style={{ flexShrink: 0 }} /> {p.justificativa}</div>}
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {p.status === "aberta" && p.sua_vez && (
        <div style={{ display: "grid", gap: 10, marginTop: 10 }}>
          <button className="botao" disabled={ocupado} onClick={() => agir("aceitar")}>Contratar por {brl(p.valor_atual)}</button>
          {p.rodadas_restantes > 0 && (
            <>
              <Stepper valor={valor} min={anunciado * 0.7} max={anunciado * 2.5} onChange={setValor} />
              <button className="botao secundario" disabled={ocupado || valor === Number(p.valor_atual)} onClick={() => agir("contraproposta", { valor })}>
                Propor {brl(valor)} ({p.rodadas_restantes} rodada(s))
              </button>
            </>
          )}
          <button className="botao perigo" disabled={ocupado} onClick={() => agir("recusar")}>Recusar</button>
        </div>
      )}
    </div>
  );
}

export default function VagaDetalhe() {
  const { id } = useParams();
  const navegar = useNavigate();
  const estado = useLocation().state as { avisados?: number } | null;
  const { dados: v, erro, recarregar } = useDados(() => api(`/vagas/${id}`), [id]);
  const [erroAcao, setErroAcao] = useState<string | null>(null);

  async function cancelar() {
    if (!confirm("Cancelar esta vaga? Os candidatos e contratados serão avisados.")) return;
    try {
      await api(`/vagas/${id}/cancelar`, { method: "POST" });
      recarregar();
    } catch (e: any) {
      setErroAcao(e.message);
    }
  }

  if (erro) return <Aviso tipo="erro">{erro}</Aviso>;
  if (!v) return <Esqueleto linhas={3} altura={90} />;
  const abertos = v.candidatos.filter((p: any) => p.status === "aberta");
  const outros = v.candidatos.filter((p: any) => p.status !== "aberta");

  return (
    <>
      <Cabecalho
        titulo={v.titulo}
        subtitulo={`${v.ocupacao} · ${dataBR(v.data_inicio)} · ${v.dias} dia(s) de ${v.horas_por_dia}h (a partir das ${v.hora_inicio})`}
        acao={v.status === "aberta" || v.status === "preenchida" ? <button className="botao perigo" onClick={cancelar}>Cancelar vaga</button> : <Selo status={v.status} />}
      />
      {estado?.avisados !== undefined && <Aviso tipo="ok">Vaga publicada! {estado.avisados} profissional(is) compatível(is) foram avisados por WhatsApp e e-mail.</Aviso>}
      {erroAcao && <Aviso tipo="erro">{erroAcao}</Aviso>}
      <div className="grade">
        <div className="numero"><small>Diária</small><b>{brl(v.diaria)}</b></div>
        <div className="numero"><small>Vagas</small><b>{v.contratos.filter((c: any) => c.status !== "cancelado").length}/{v.pessoas}</b></div>
        <div className="numero"><small>Preço</small><b style={{ fontSize: 16 }}>{v.negociavel ? "Negociável" : "Fixo"}</b></div>
        <div className="numero"><small>Candidatos</small><b>{abertos.length}</b></div>
      </div>

      <section className="secao">
        <div className="titulo-secao"><h2>Candidatos</h2></div>
        {abertos.length === 0 ? (
          <div className="lista"><Vazio icone={Users} titulo="Nenhum candidato aguardando" texto={v.negociavel ? "Quando alguém pedir esta vaga, você vê o valor e a justificativa aqui." : "Em vagas de preço fixo, quem aceita primeiro já é contratado."} /></div>
        ) : (
          <div className="candidatos">{abertos.map((p: any) => <Candidato key={p.id} p={p} anunciado={Number(v.diaria)} aoMudar={recarregar} />)}</div>
        )}
      </section>

      {v.contratos.length > 0 && (
        <section className="secao">
          <div className="titulo-secao"><h2>Contratados</h2><Link to="/contratos">Ver pagamentos</Link></div>
          <div className="lista">
            {v.contratos.map((c: any) => (
              <button key={c.id} className="linha" style={{ width: "100%", border: 0, background: "#fff", cursor: "pointer", textAlign: "left" }} onClick={() => navegar("/contratos")}>
                <div className="meio"><b>{c.colaborador.nome} · contrato #{c.id}</b><small>{brl(c.diaria)}/dia · total {brl(c.total_empresa)}</small></div>
                <Selo status={c.status} />
              </button>
            ))}
          </div>
        </section>
      )}

      {outros.length > 0 && (
        <section className="secao">
          <div className="titulo-secao"><h2>Histórico de propostas</h2></div>
          <div className="lista">
            {outros.map((p: any) => (
              <div className="linha" key={p.id}>
                <div className="meio"><b>{p.colaborador?.nome}</b><small>{p.lances.map((l: any) => `${l.autor === "empresa" ? "Você" : "Profissional"}: ${brl(l.valor)}`).join(" → ")}</small></div>
                <Selo cor={p.status === "aceita" ? "verde" : "cinza"} texto={p.status} />
              </div>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
