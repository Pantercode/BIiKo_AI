import { CheckCircle2, MapPin, ShieldCheck } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api, dataHoraBR } from "../api";
import { Aviso, Esqueleto, useDados } from "../ui";

/** Quadro para assinar com o dedo (ou mouse). */
function QuadroAssinatura({ onChange }: { onChange: (dataUrl: string | null) => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const desenhando = useRef(false);
  const vazio = useRef(true);

  useEffect(() => {
    const c = ref.current!;
    const escala = window.devicePixelRatio || 1;
    c.width = c.offsetWidth * escala;
    c.height = c.offsetHeight * escala;
    const ctx = c.getContext("2d")!;
    ctx.scale(escala, escala);
    ctx.lineWidth = 2.4;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#06102E";
  }, []);

  const ponto = (e: React.PointerEvent) => {
    const r = ref.current!.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };

  return (
    <div>
      <canvas
        ref={ref}
        className="assinatura"
        aria-label="Área para assinar"
        onPointerDown={(e) => {
          desenhando.current = true;
          const [x, y] = ponto(e);
          const ctx = ref.current!.getContext("2d")!;
          ctx.beginPath();
          ctx.moveTo(x, y);
          ref.current!.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => {
          if (!desenhando.current) return;
          const [x, y] = ponto(e);
          const ctx = ref.current!.getContext("2d")!;
          ctx.lineTo(x, y);
          ctx.stroke();
          vazio.current = false;
        }}
        onPointerUp={() => {
          desenhando.current = false;
          onChange(vazio.current ? null : ref.current!.toDataURL("image/png"));
        }}
      />
      <button
        type="button"
        className="botao texto pequeno"
        onClick={() => {
          const c = ref.current!;
          c.getContext("2d")!.clearRect(0, 0, c.width, c.height);
          vazio.current = true;
          onChange(null);
        }}
      >
        Limpar
      </button>
    </div>
  );
}

function Foto({ src, rotulo }: { src?: string | null; rotulo: string }) {
  return (
    <figure>
      {src ? <img src={src} alt={rotulo} /> : <div className="semfoto">sem foto</div>}
      <figcaption>{rotulo}</figcaption>
    </figure>
  );
}

export default function Validar() {
  const { token } = useParams();
  const { dados: d, erro, recarregar } = useDados(() => api(`/validar/${token}`), [token]);
  const [nome, setNome] = useState("");
  const [assinatura, setAssinatura] = useState<string | null>(null);
  const [horas, setHoras] = useState<string>("");
  const [res, setRes] = useState<any>(null);
  const [erroEnvio, setErroEnvio] = useState<string | null>(null);

  async function enviar(confirmar: boolean) {
    setErroEnvio(null);
    let motivo: string | null = null;
    if (!confirmar) {
      motivo = prompt("O que está errado? (ex.: não é a pessoa, não está no local)");
      if (!motivo) return;
    }
    try {
      const r = await api(`/validar/${token}`, { body: { nome, assinatura, confirmar, motivo, horas: horas ? Number(horas) : null } });
      setRes(r);
      recarregar();
    } catch (e: any) {
      setErroEnvio(e.message);
    }
  }

  return (
    <div className="publica">
      <div className="marca" style={{ padding: "0 0 16px" }}><img src="/icone.svg" alt="" /><b>BiKô Aí</b></div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {!d && !erro && <Esqueleto linhas={3} altura={120} />}
      {d && (
        <>
          <h1>{d.colaborador.split(" ")[0]} {d.momento === "chegada" ? "chegou" : "está saindo"}</h1>
          <p style={{ color: "var(--texto-2)", margin: "6px 0" }}>
            {d.vaga} · {d.momento === "chegada" ? `entrada em ${dataHoraBR(d.checkin_em)}` : `saída em ${dataHoraBR(d.checkout_em)} · ${d.horas ?? "-"} h`}
          </p>
          {d.distancia_m !== null && d.distancia_m !== undefined && (
            <p style={{ color: "var(--texto-2)", fontSize: 12, display: "flex", gap: 4, alignItems: "center" }}><MapPin size={14} /> {Math.round(d.distancia_m)} m do endereço da vaga</p>
          )}
          <div className="fotos">
            <Foto src={d.foto_cadastro} rotulo="Cadastro verificado" />
            <Foto src={d.momento === "chegada" ? d.selfie : d.foto_saida} rotulo={d.momento === "chegada" ? "Selfie agora" : "Foto da saída"} />
            <Foto src={d.fachada} rotulo="Fachada" />
          </div>

          {d.status !== "pendente" || res ? (
            <Aviso tipo={d.status === "recusada" ? "atencao" : "ok"}>
              <b>{d.status === "recusada" ? "Validação recusada." : "Validação registrada."}</b><br />
              Por {d.responsavel_nome} em {dataHoraBR(d.assinada_em)}.<br />
              <small style={{ wordBreak: "break-all" }}>Código de autenticidade: {d.hash}</small>
            </Aviso>
          ) : (
            <div className="cartao">
              <h2 style={{ marginBottom: 12 }}>{d.momento === "chegada" ? "É essa pessoa e ela está no local?" : "Confirma a saída e as horas?"}</h2>
              {erroEnvio && <Aviso tipo="erro">{erroEnvio}</Aviso>}
              <div className="campo"><label htmlFor="nome">Seu nome completo</label><input id="nome" value={nome} onChange={(e) => setNome(e.target.value)} /></div>
              {d.momento === "saida" && (
                <div className="campo"><label htmlFor="horas">Horas trabalhadas</label><input id="horas" type="number" step="0.5" placeholder={String(d.horas ?? "")} value={horas} onChange={(e) => setHoras(e.target.value)} /></div>
              )}
              <div className="campo"><label>Assinatura</label><QuadroAssinatura onChange={setAssinatura} /></div>
              <button className="botao cheio" disabled={nome.trim().length < 3 || !assinatura} onClick={() => enviar(true)}>
                <CheckCircle2 size={18} /> {d.momento === "chegada" ? "Confirmar chegada" : "Confirmar saída"}
              </button>
              <button className="botao perigo cheio" style={{ marginTop: 8 }} onClick={() => enviar(false)}>Algo está errado</button>
            </div>
          )}
          <p style={{ color: "var(--texto-2)", fontSize: 12, display: "flex", gap: 6, marginTop: 16 }}>
            <ShieldCheck size={16} style={{ flexShrink: 0 }} /> Assinatura eletrônica com data, hora e IP, protegida por código de autenticação (Lei 14.063/2020).
          </p>
        </>
      )}
    </div>
  );
}
