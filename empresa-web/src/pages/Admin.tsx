import { useState } from "react";
import { api, API_URL, brl, dataHoraBR, sessao } from "../api";
import { Aviso, Cabecalho, Esqueleto, Selo, useDados } from "../ui";

/** Painel da equipe BiKô Aí: aprovar cadastros, enviar kits, ocorrências, pagamentos manuais e disputas. */
export default function Admin() {
  const painel = useDados(() => api("/admin/painel"));
  const cadastros = useDados(() => api<any[]>("/admin/cadastros"));
  const kits = useDados(() => api<any[]>("/admin/kits"));
  const ocorrencias = useDados(() => api<any[]>("/admin/ocorrencias"));
  const pix = useDados(() => api<any[]>("/admin/contratos?status=aguardando_pix"));
  const disputas = useDados(() => api<any[]>("/admin/contratos?status=disputa"));
  const perguntas = useDados(() => api<any[]>("/admin/perguntas"));
  const cboInfo = useDados(() => api("/admin/cbo"));
  const [msg, setMsg] = useState<{ tipo: "erro" | "ok"; texto: string } | null>(null);

  async function enviarCsv(arquivo: File) {
    const form = new FormData();
    form.append("arquivo", arquivo);
    const r = await fetch(`${API_URL}/admin/cbo/importar`, { method: "POST", body: form, headers: { Authorization: `Bearer ${sessao.token()}` } });
    const d = await r.json().catch(() => ({}));
    setMsg(r.ok ? { tipo: "ok", texto: `CSV aplicado: ${d.novas} novas, ${d.alteradas} alteradas, ${d.desativadas} desativadas.` } : { tipo: "erro", texto: d.detail ?? "Falha ao importar." });
    cboInfo.recarregar();
  }

  async function acao(caminho: string, body?: unknown, texto = "Feito!") {
    try {
      const r = await api(caminho, { method: "POST", body });
      setMsg({ tipo: "ok", texto: r?.link_senha ? `${texto} Link de senha: ${r.link_senha}` : texto });
      [painel, cadastros, kits, ocorrencias, pix, disputas, perguntas, cboInfo].forEach((d) => d.recarregar());
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  const p = painel.dados;
  return (
    <>
      <Cabecalho titulo="Operação" subtitulo="Cadastros, kits, ocorrências, pagamentos manuais e disputas." />
      {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
      {!p ? <Esqueleto linhas={1} /> : (
        <div className="grade">
          <div className="numero"><small>Cadastros em análise</small><b>{p.cadastros_em_analise}</b></div>
          <div className="numero"><small>Kits para enviar</small><b>{p.kits_para_enviar}</b></div>
          <div className="numero"><small>Ocorrências abertas</small><b>{p.ocorrencias_abertas}</b></div>
          <div className="numero"><small>Disputas</small><b>{p.disputas}</b></div>
          <div className="numero"><small>Aguardando Pix</small><b>{p.aguardando_pix}</b></div>
          <div className="numero"><small>Colaboradores ativos</small><b>{p.colaboradores_ativos}</b></div>
          <div className="numero"><small>Perguntas sem resposta</small><b>{p.perguntas_sem_resposta}</b></div>
        </div>
      )}

      <section className="secao">
        <div className="titulo-secao"><h2>Cadastros para analisar</h2></div>
        <div className="lista">
          {(cadastros.dados ?? []).length === 0 && <div className="linha"><small>Nenhum cadastro pendente.</small></div>}
          {cadastros.dados?.map((c) => (
            <div className="linha" key={c.id} style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
              <div className="meio">
                <b>{c.nome}</b>
                <small>CPF {c.cpf} · nascimento {c.nascimento} · {c.email} · {c.whatsapp}</small>
                <div className="fotos" style={{ maxWidth: 360 }}>
                  {["selfie", "doc_frente", "doc_verso"].map((t) => (
                    <figure key={t}>{c.documentos[t] ? <a href={c.documentos[t]} target="_blank" rel="noreferrer"><img src={c.documentos[t]} alt={t} /></a> : <div className="semfoto">-</div>}<figcaption>{t}</figcaption></figure>
                  ))}
                </div>
              </div>
              <div style={{ display: "grid", gap: 6 }}>
                <button className="botao pequeno" onClick={() => acao(`/admin/cadastros/${c.id}/aprovar`, undefined, "Aprovado.")}>Aprovar</button>
                <button className="botao perigo pequeno" onClick={() => { const m = prompt("Motivo (o colaborador vai ler):"); if (m) acao(`/admin/cadastros/${c.id}/reprovar`, { motivo: m }, "Reprovado."); }}>Reprovar</button>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="secao">
        <div className="titulo-secao"><h2>Kits</h2></div>
        <div className="lista">
          {(kits.dados ?? []).length === 0 && <div className="linha"><small>Nenhum kit pendente.</small></div>}
          {kits.dados?.map((k) => (
            <div className="linha" key={k.id}>
              <div className="meio"><b>{k.colaborador}</b><small>Camiseta {k.tamanho_camiseta} · bota {k.numero_bota} · {k.endereco}</small></div>
              <Selo cor={k.status === "enviado" ? "azul" : "amarelo"} texto={k.status} />
              {k.status === "pedido" && <button className="botao pequeno" onClick={() => acao(`/admin/kit/${k.id}/enviar`, { rastreio: prompt("Código de rastreio (opcional)") || null }, "Kit marcado como enviado.")}>Enviar</button>}
            </div>
          ))}
        </div>
      </section>

      <section className="secao">
        <div className="titulo-secao"><h2>Pagamentos para conferir (Pix na chave e TED)</h2></div>
        <div className="lista">
          {(pix.dados ?? []).length === 0 && <div className="linha"><small>Nada aguardando.</small></div>}
          {pix.dados?.map((c) => (
            <div className="linha" key={c.id}>
              <div className="meio"><b>Contrato #{c.id} · {c.vaga}</b><small>{brl(c.total_empresa)} · {c.forma_pagamento ?? "sem forma escolhida"} · prazo {dataHoraBR(c.prazo_pix)}</small></div>
              {c.comprovante && <a href={c.comprovante} target="_blank" rel="noreferrer">comprovante</a>}
              <button className="botao pequeno" onClick={() => acao(`/admin/contratos/${c.id}/confirmar-pagamento`, undefined, "Pagamento confirmado.")}>Confirmar</button>
            </div>
          ))}
        </div>
      </section>

      <section className="secao">
        <div className="titulo-secao"><h2>Disputas</h2></div>
        <div className="lista">
          {(disputas.dados ?? []).length === 0 && <div className="linha"><small>Nenhuma disputa.</small></div>}
          {disputas.dados?.map((c) => (
            <div className="linha" key={c.id}>
              <div className="meio"><b>Contrato #{c.id} · {c.vaga}</b><small>{c.motivo_cancelamento}</small></div>
              <button className="botao pequeno" onClick={() => acao(`/admin/contratos/${c.id}/resolver-disputa?liberar=true`, undefined, "Repasse liberado.")}>Liberar repasse</button>
              <button className="botao perigo pequeno" onClick={() => acao(`/admin/contratos/${c.id}/resolver-disputa?liberar=false`, undefined, "Valor devolvido.")}>Devolver</button>
            </div>
          ))}
        </div>
      </section>

      <section className="secao">
        <div className="titulo-secao">
          <h2>Profissões (robô D-1 da CBO)</h2>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="botao secundario pequeno" onClick={() => acao("/admin/cbo/sincronizar", undefined, "Robô executado.")}>Rodar agora</button>
            <label className="botao secundario pequeno" style={{ cursor: "pointer" }}>
              Enviar CSV oficial
              <input type="file" accept=".csv,.zip" hidden onChange={(e) => e.target.files?.[0] && enviarCsv(e.target.files[0])} />
            </label>
          </div>
        </div>
        {cboInfo.dados && (
          <>
            <div className="grade">
              <div className="numero"><small>Profissões ativas</small><b>{cboInfo.dados.ativas}</b></div>
              <div className="numero"><small>Da CBO oficial</small><b>{cboInfo.dados.cbo}</b></div>
              <div className="numero"><small>Cadastradas por pessoas</small><b>{cboInfo.dados.usuarios}</b></div>
            </div>
            <div className="lista" style={{ marginTop: 12 }}>
              {cboInfo.dados.execucoes.slice(0, 3).map((e: any, i: number) => (
                <div className="linha" key={i}>
                  <div className="meio">
                    <b>{e.rotina === "sync_cbo" ? "Execução" : "Falha"} · {dataHoraBR(e.em)}</b>
                    <small>{e.rotina === "sync_cbo" ? `${e.resumo.novas} novas · ${e.resumo.alteradas} alteradas · ${e.resumo.desativadas} desativadas · ${e.resumo.total_fonte} na fonte (${e.resumo.fonte})` : e.resumo.erro}</small>
                  </div>
                </div>
              ))}
              {cboInfo.dados.sugeridas.map((o: any) => (
                <div className="linha" key={o.codigo}>
                  <div className="meio"><b>Sugerida: {o.nome}</b><small>{o.por} · {o.nivel}{o.negociavel ? " · negociável" : ""}{o.registro_exigido ? ` · exige ${o.registro_exigido}` : ""}{o.descricao ? ` · ${o.descricao}` : ""}</small></div>
                  <button className="botao pequeno" onClick={() => acao(`/admin/profissoes/${o.codigo}/aprovar`, undefined, "Profissão aprovada.")}>Aprovar</button>
                  <button className="botao perigo pequeno" onClick={() => { const m = prompt("Motivo:"); if (m) acao(`/admin/profissoes/${o.codigo}/recusar`, { motivo: m }, "Recusada."); }}>Recusar</button>
                </div>
              ))}
            </div>
          </>
        )}
      </section>

      <section className="secao">
        <div className="titulo-secao"><h2>Perguntas que o assistente não soube responder</h2><small>responda e acrescente em data/conhecimento.md</small></div>
        <div className="lista">
          {(perguntas.dados ?? []).length === 0 && <div className="linha"><small>Nenhuma pergunta pendente.</small></div>}
          {perguntas.dados?.map((q) => (
            <div className="linha" key={q.id}>
              <div className="meio">
                <b>"{q.texto}"</b><small>{q.quem} · {q.publico} · {dataHoraBR(q.criada_em)}</small>
                {q.resposta_sugerida && <div className="justificativa" style={{ marginTop: 6 }}>Rascunho do robô: {q.resposta_sugerida}</div>}
              </div>
              <button className="botao pequeno" onClick={() => { const r = prompt("Resposta (vai por app, WhatsApp e e-mail, e a IA aprende):", q.resposta_sugerida ?? ""); if (r) acao(`/admin/perguntas/${q.id}/responder`, { resposta: r }, "Resposta enviada e aprendida."); }}>
                {q.resposta_sugerida ? "Aprovar/editar" : "Responder"}
              </button>
            </div>
          ))}
        </div>
      </section>

      <section className="secao">
        <div className="titulo-secao"><h2>Ocorrências</h2></div>
        <div className="lista">
          {(ocorrencias.dados ?? []).length === 0 && <div className="linha"><small>Nenhuma ocorrência.</small></div>}
          {ocorrencias.dados?.map((o) => (
            <div className="linha" key={o.id}>
              <div className="meio"><b>{o.tipo} · {o.colaborador}</b><small>{o.descricao} · {dataHoraBR(o.criado_em)} · WhatsApp {o.whatsapp}</small></div>
              {o.seguro_acionado && <Selo cor="vermelho" texto="Seguro acionado" />}
              <Selo cor={o.status === "resolvida" ? "verde" : "amarelo"} texto={o.status} />
              {o.status !== "resolvida" && <button className="botao pequeno secundario" onClick={() => acao(`/admin/ocorrencias/${o.id}/resolver`, undefined, "Ocorrência resolvida.")}>Resolver</button>}
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
