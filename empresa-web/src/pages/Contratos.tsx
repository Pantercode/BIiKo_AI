import { Banknote, Check, Copy, CreditCard, FileText, Gift, KeyRound, QrCode, Receipt, Wallet } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { useState } from "react";
import { api, brl, dataBR, dataHoraBR, tempoRestante } from "../api";
import { Aviso, Cabecalho, Esqueleto, Estrelas, LinhaDoTempo, Selo, useDados, vibrar, Vazio } from "../ui";

const FORMAS = [
  { id: "pix", rotulo: "Pix", desc: "Confirma na hora", icone: QrCode },
  { id: "cartao", rotulo: "Cartão de crédito", desc: "Link seguro", icone: CreditCard },
  { id: "boleto", rotulo: "Boleto", desc: "Com 3+ dias úteis de antecedência", icone: Receipt },
  { id: "ted", rotulo: "Transferência", desc: "TED com comprovante", icone: Banknote },
  { id: "pix_chave", rotulo: "Pix na chave", desc: "Copia e cola da BiKô Aí", icone: Wallet },
];

function lerArquivo(f: File): Promise<string> {
  return new Promise((ok, falha) => {
    const r = new FileReader();
    r.onload = () => ok(String(r.result));
    r.onerror = falha;
    r.readAsDataURL(f);
  });
}

function Pagamento({ c, aoMudar }: { c: any; aoMudar: () => void }) {
  const [forma, setForma] = useState(c.forma_pagamento ?? "pix");
  const [cob, setCob] = useState<any>(c.cobranca);
  const [erro, setErro] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [copiado, setCopiado] = useState(false);

  async function gerar() {
    setErro(null);
    try {
      const r = await api(`/contratos/${c.id}/pagar`, { body: { forma } });
      setCob(r.cobranca);
    } catch (e: any) {
      setErro(e.message);
    }
  }
  async function enviarComprovante(f?: File) {
    if (!f) return;
    try {
      const r = await api(`/contratos/${c.id}/comprovante`, { body: { imagem: await lerArquivo(f) } });
      setInfo(r.mensagem);
    } catch (e: any) {
      setErro(e.message);
    }
  }
  async function simular() {
    try {
      await api(`/dev/contratos/${c.id}/simular-pagamento`, { method: "POST" });
      aoMudar();
    } catch (e: any) {
      setErro(e.message);
    }
  }

  return (
    <div style={{ marginTop: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8, flexWrap: "wrap", gap: 6 }}>
        <b>Como você quer pagar?</b>
        <small style={{ color: "var(--texto-2)" }}>Prazo: {dataHoraBR(c.prazo_pix)} · faltam {tempoRestante(c.segundos_para_pix)}</small>
      </div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {info && <Aviso tipo="ok">{info}</Aviso>}
      <div className="opcoes">
        {FORMAS.map(({ id, rotulo, desc, icone: Icone }) => (
          <button key={id} type="button" className={`opcao ${forma === id ? "ativa" : ""}`} onClick={() => { setForma(id); setCob(null); }}>
            <b><Icone size={16} /> {rotulo}</b><small>{desc}</small>
          </button>
        ))}
      </div>
      {!cob || cob.forma !== forma ? (
        <button className="botao cheio" onClick={gerar}>Gerar pagamento de {brl(c.total_empresa)}</button>
      ) : (
        <div className="cartao" style={{ background: "var(--fundo)" }}>
          {cob.pix_copia_cola && (
            <div style={{ display: "grid", gap: 12, justifyItems: "center" }}>
              <QRCodeSVG value={cob.pix_copia_cola} size={180} />
              <div className="copia" style={{ width: "100%" }}>
                <input readOnly value={cob.pix_copia_cola} aria-label="Pix copia e cola" />
                <button className="botao secundario" onClick={() => { navigator.clipboard.writeText(cob.pix_copia_cola); setCopiado(true); vibrar(); }}>
                  {copiado ? <Check size={16} /> : <Copy size={16} />} {copiado ? "Copiado" : "Copiar"}
                </button>
              </div>
            </div>
          )}
          {cob.link && <a className="botao cheio" href={cob.link} target="_blank" rel="noreferrer">Abrir link de pagamento</a>}
          {cob.linha_digitavel && <p style={{ fontFamily: "monospace" }}>{cob.linha_digitavel}</p>}
          {cob.dados_bancarios && (
            <>
              <p><b>Dados para TED:</b> {cob.dados_bancarios}<br />Identificador: {cob.identificador}</p>
              <label className="botao secundario cheio" style={{ cursor: "pointer" }}>
                <FileText size={16} /> Enviar comprovante
                <input type="file" accept="image/*" hidden onChange={(e) => enviarComprovante(e.target.files?.[0])} />
              </label>
            </>
          )}
          {cob.instrucoes && <p style={{ color: "var(--texto-2)", fontSize: 12, marginBottom: 0 }}>{cob.instrucoes}</p>}
          {import.meta.env.DEV && (
            <button className="botao texto cheio" onClick={simular} title="Só em desenvolvimento">Simular pagamento confirmado (teste)</button>
          )}
        </div>
      )}
    </div>
  );
}

function Acompanhamento({ c, aoMudar }: { c: any; aoMudar: () => void }) {
  const [erro, setErro] = useState<string | null>(null);
  const [bonus, setBonus] = useState<number | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [avaliado, setAvaliado] = useState(false);

  async function chamar(caminho: string, body?: unknown, msg?: string) {
    setErro(null);
    try {
      await api(`/contratos/${c.id}/${caminho}`, { method: "POST", body });
      vibrar();
      if (msg) setInfo(msg);
      aoMudar();
    } catch (e: any) {
      setErro(e.message);
    }
  }

  return (
    <div style={{ marginTop: 14, display: "grid", gap: 12 }}>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {info && <Aviso tipo="ok">{info}</Aviso>}
      {c.codigo_inicio && ["confirmado", "em_andamento"].includes(c.status) && (
        <Aviso tipo="atencao"><KeyRound size={14} style={{ verticalAlign: -2 }} /> Código de início: <b style={{ fontSize: 18, letterSpacing: 4 }}>{c.codigo_inicio}</b>. Confira o rosto e o QR Code da identidade antes de passar o código.</Aviso>
      )}
      {c.status === "confirmado" && import.meta.env.DEV && (
        <button className="botao texto" onClick={() => api(`/dev/contratos/${c.id}/comecar-agora`, { method: "POST" }).then(aoMudar).catch((e) => setErro(e.message))}>
          Trazer o serviço para agora (teste)
        </button>
      )}
      {["em_andamento", "concluido"].includes(c.status) && (
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button className="botao" onClick={() => chamar("concluir", undefined, "Pagamento liberado ao profissional.")}><Check size={16} /> Serviço feito · liberar pagamento</button>
          <button className="botao perigo" onClick={() => { const m = prompt("O que aconteceu?"); if (m) chamar("disputa", { motivo: m }); }}>Relatar problema</button>
        </div>
      )}
      {["em_andamento", "concluido", "repassado"].includes(c.status) && (
        <div>
          <b><Gift size={16} style={{ verticalAlign: -3 }} /> Gostou? Mande um bônus</b>
          <p style={{ margin: "4px 0 8px", color: "var(--texto-2)", fontSize: 12 }}>Vai 100% para o profissional, sem taxa.</p>
          <div className="chips">
            {[10, 20, 50].map((v) => <button key={v} className={`chip ${bonus === v ? "ativo" : ""}`} onClick={() => setBonus(v)}>{brl(v)}</button>)}
            <button className="botao secundario pequeno" disabled={!bonus} onClick={() => chamar("bonus", { valor: bonus }, `Bônus de ${brl(bonus)} enviado!`)}>Enviar bônus</button>
          </div>
        </div>
      )}
      {["concluido", "repassado"].includes(c.status) && !avaliado && (
        <div>
          <b>Avalie {c.colaborador.nome.split(" ")[0]}</b>
          <Estrelas onEscolher={(n) => chamar("avaliar", { nota: n }, "Obrigado pela avaliação!").then(() => setAvaliado(true))} />
        </div>
      )}
    </div>
  );
}

export default function Contratos() {
  const { dados, erro, recarregar } = useDados(() => api<any[]>("/contratos"));
  return (
    <>
      <Cabecalho titulo="Contratos e pagamentos" subtitulo="Pague para confirmar, acompanhe o trabalho e libere o pagamento do profissional." />
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!dados ? <Esqueleto linhas={2} altura={200} /> : dados.length === 0 ? (
        <div className="lista"><Vazio icone={Receipt} titulo="Nenhum contrato ainda" texto="Quando você contratar alguém, o pagamento e o acompanhamento aparecem aqui." /></div>
      ) : (
        <div style={{ display: "grid", gap: 14 }}>
          {dados.map((c) => (
            <div key={c.id} className="cartao" style={c.status === "aguardando_pix" ? { borderColor: "var(--azul)" } : undefined}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
                <div>
                  <h2>Contrato #{c.id} · {c.vaga}</h2>
                  <small style={{ color: "var(--texto-2)" }}>{c.colaborador.nome} · {c.dias} dia(s) de {c.horas_por_dia}h · {brl(c.diaria)} por dia · início {dataHoraBR(c.inicio_servico)}</small>
                </div>
                <Selo status={c.status} />
              </div>
              {c.etapa >= 0 && <LinhaDoTempo etapas={c.etapas} atual={c.etapa} />}
              <div className="lista" style={{ marginTop: 12 }}>
                <div className="linha"><div className="meio"><b>Diárias</b><small>{c.detalhe_dias.map((d: any) => `${dataBR(d.data).slice(0, 5)}${d.descricao ? ": " + d.descricao : ""}`).join(" · ")}</small></div><div className="valor">{brl(c.valor_diarias)}</div></div>
                <div className="linha"><div className="meio"><b>Transporte</b><small>100% para o profissional</small></div><div className="valor">{brl(c.transporte)}</div></div>
                {c.comissao && <div className="linha"><div className="meio"><b>Taxa BiKô Aí</b></div><div className="valor">{brl(c.comissao)}</div></div>}
                {Number(c.bonus_total) > 0 && <div className="linha"><div className="meio"><b>Bônus</b><small>100% para o profissional</small></div><div className="valor">{brl(c.bonus_total)}</div></div>}
                <div className="linha"><div className="meio"><b>Total</b></div><div className="valor" style={{ fontFamily: "Unbounded", fontSize: 18 }}>{brl(Number(c.total_empresa) + Number(c.bonus_total))}</div></div>
              </div>
              {c.motivo_cancelamento && <div style={{ marginTop: 12 }}><Aviso tipo="atencao">{c.motivo_cancelamento}</Aviso></div>}
              {c.status === "aguardando_pix" ? <Pagamento c={c} aoMudar={recarregar} /> : <Acompanhamento c={c} aoMudar={recarregar} />}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
