import { AlertCircle, CheckCircle2, Info, Minus, Plus, Star, type LucideIcon } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { brl, STATUS } from "./api";

export function Cabecalho({ titulo, subtitulo, acao }: { titulo: string; subtitulo?: string; acao?: ReactNode }) {
  return (
    <div className="cabecalho">
      <div>
        <h1>{titulo}</h1>
        {subtitulo && <p>{subtitulo}</p>}
      </div>
      {acao}
    </div>
  );
}

export function Aviso({ tipo = "info", children }: { tipo?: "erro" | "ok" | "info" | "atencao"; children: ReactNode }) {
  const Icone = tipo === "erro" ? AlertCircle : tipo === "ok" ? CheckCircle2 : Info;
  return (
    <div className={`aviso ${tipo}`} role={tipo === "erro" ? "alert" : "status"}>
      <Icone size={18} style={{ flexShrink: 0, marginTop: 1 }} />
      <div>{children}</div>
    </div>
  );
}

export function Selo({ status, texto, cor }: { status?: string; texto?: string; cor?: string }) {
  const s = status ? STATUS[status] : undefined;
  return <span className={`selo ${cor ?? s?.cor ?? "cinza"}`}>{texto ?? s?.rotulo ?? status}</span>;
}

export function Esqueleto({ linhas = 3, altura = 64 }: { linhas?: number; altura?: number }) {
  return (
    <div style={{ display: "grid", gap: 10 }}>
      {Array.from({ length: linhas }).map((_, i) => (
        <div key={i} className="esqueleto" style={{ height: altura }} />
      ))}
    </div>
  );
}

export function Vazio({ icone: Icone, titulo, texto, acao }: { icone: LucideIcon; titulo: string; texto: string; acao?: ReactNode }) {
  return (
    <div className="vazio">
      <div className="icone-vazio">
        <Icone size={24} />
      </div>
      <b>{titulo}</b>
      <p>{texto}</p>
      {acao}
    </div>
  );
}

export function Stepper({ valor, onChange, passo = 10, min, max, formato = brl }: {
  valor: number; onChange: (v: number) => void; passo?: number; min?: number; max?: number; formato?: (v: number) => string;
}) {
  return (
    <div className="stepper">
      <button type="button" aria-label="Diminuir" disabled={min !== undefined && valor - passo < min} onClick={() => onChange(valor - passo)}>
        <Minus size={18} />
      </button>
      <b>{formato(valor)}</b>
      <button type="button" aria-label="Aumentar" disabled={max !== undefined && valor + passo > max} onClick={() => onChange(valor + passo)}>
        <Plus size={18} />
      </button>
    </div>
  );
}

const NOMES_ETAPAS: Record<string, string> = {
  contratado: "Contratado", pago: "Pago", no_local: "No local", concluido: "Concluído", repassado: "Repassado",
};

export function LinhaDoTempo({ etapas, atual }: { etapas: string[]; atual: number }) {
  return (
    <div className="tempo">
      {etapas.map((e, i) => (
        <div key={e} className={`passo ${i < atual ? "feito" : i === atual ? "atual" : ""}`}>
          <div className="bola">{i < atual ? <CheckCircle2 size={14} /> : null}</div>
          {NOMES_ETAPAS[e] ?? e}
        </div>
      ))}
    </div>
  );
}

export function Estrelas({ onEscolher }: { onEscolher: (n: number) => void }) {
  const [n, setN] = useState(0);
  return (
    <div className="estrelas" role="radiogroup" aria-label="Nota">
      {[1, 2, 3, 4, 5].map((i) => (
        <button key={i} type="button" className={i <= n ? "on" : ""} aria-label={`${i} estrela(s)`} onClick={() => { setN(i); onEscolher(i); }}>
          <Star size={26} fill={i <= n ? "currentColor" : "none"} />
        </button>
      ))}
    </div>
  );
}

/** Carrega dados da API com estados de carregando, erro e recarregar. */
export function useDados<T>(carregar: () => Promise<T>, deps: unknown[] = []) {
  const [dados, setDados] = useState<T | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [versao, setVersao] = useState(0);
  useEffect(() => {
    let vivo = true;
    setErro(null);
    carregar()
      .then((d) => vivo && setDados(d))
      .catch((e) => vivo && setErro(e.message));
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, versao]);
  return { dados, erro, recarregar: () => setVersao((v) => v + 1), setDados };
}

export function vibrar() {
  if ("vibrate" in navigator) navigator.vibrate?.(10);
}
