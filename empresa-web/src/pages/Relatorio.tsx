import { Download } from "lucide-react";
import { useState } from "react";
import { api, baixar, brl, dataBR } from "../api";
import { Aviso, Cabecalho, Esqueleto, Selo, useDados } from "../ui";

export default function Relatorio() {
  const [mes, setMes] = useState(new Date().toISOString().slice(0, 7));
  const { dados: r, erro } = useDados(() => api(`/empresa/relatorio?mes=${mes}`), [mes]);
  const [erroCsv, setErroCsv] = useState<string | null>(null);
  const nomeMes = new Date(mes + "-15").toLocaleDateString("pt-BR", { month: "long", year: "numeric" });

  return (
    <>
      <Cabecalho
        titulo="Relatório"
        subtitulo={`Resumo de ${nomeMes}`}
        acao={
          <div style={{ display: "flex", gap: 8 }}>
            <input type="month" value={mes} onChange={(e) => setMes(e.target.value)} className="botao secundario" style={{ padding: "8px 10px" }} aria-label="Mês" />
            <button className="botao secundario" onClick={() => baixar(`/empresa/relatorio.csv?mes=${mes}`, `bikoai-${mes}.csv`).catch((e) => setErroCsv(e.message))}>
              <Download size={16} /> Planilha
            </button>
          </div>
        }
      />
      {(erro || erroCsv) && <Aviso tipo="erro">{erro || erroCsv}</Aviso>}
      {!r ? <Esqueleto linhas={3} altura={90} /> : (
        <>
          <div className="destaque">
            <div>
              <small>Total contratado no mês</small>
              <div className="grande">{brl(r.totais.total)}</div>
              <small>Diárias {brl(r.totais.diarias)} · adicionais {brl(r.totais.adicionais)} · transporte {brl(r.totais.transporte)} · bônus {brl(r.totais.bonus)}</small>
            </div>
          </div>
          <div className="grade" style={{ marginTop: 14 }}>
            <div className="numero"><small>Vagas publicadas</small><b>{r.vagas_publicadas}</b></div>
            <div className="numero"><small>Atividades oferecidas</small><b>{r.atividades_oferecidas}</b></div>
            <div className="numero"><small>Contratações</small><b>{r.contratacoes}</b></div>
            <div className="numero"><small>Cancelamentos</small><b>{r.cancelamentos}</b></div>
            <div className="numero"><small>Profissionais diferentes</small><b>{r.profissionais_diferentes}</b></div>
            <div className="numero"><small>Dias trabalhados</small><b>{r.dias_trabalhados}</b></div>
            <div className="numero"><small>Horas validadas</small><b>{r.horas_validadas}</b></div>
          </div>
          <section className="secao">
            <div className="titulo-secao"><h2>Contratações</h2></div>
            {r.contratos.length === 0 ? <p style={{ color: "var(--texto-2)" }}>Nenhum contrato neste mês.</p> : (
              <div className="rolagem">
                <table className="tabela">
                  <thead><tr><th>Data</th><th>Vaga</th><th>Profissional</th><th>Dias</th><th>Horas</th><th>Total</th><th>Pagamento</th><th>Situação</th></tr></thead>
                  <tbody>
                    {r.contratos.map((l: any) => (
                      <tr key={l.contrato}>
                        <td>{dataBR(l.data)}</td><td>{l.vaga}</td><td>{l.profissional}</td><td>{l.dias}</td><td>{l.horas_validadas || "-"}</td>
                        <td><b>{brl(l.total)}</b></td><td>{l.pagamento}</td><td><Selo status={l.situacao} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}
