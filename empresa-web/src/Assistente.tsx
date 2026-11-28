import { ArrowUp, MessageCircle, Sparkles, X } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api";
import { nomeEmpresa, useSessao } from "./sessao";

type Botao = { rotulo: string; acao: "enviar" | "abrir"; valor: string };
type Msg = { de: "eu" | "bot"; texto: string; botoes?: Botao[] };

const INICIAIS: Botao[] = [
  { rotulo: "O que preciso pagar?", acao: "enviar", valor: "tenho pagamento pendente?" },
  { rotulo: "Candidatos esperando", acao: "enviar", valor: "tem candidato esperando resposta?" },
  { rotulo: "Quem está trabalhando?", acao: "enviar", valor: "quem está trabalhando agora?" },
  { rotulo: "Quanto gastei no mês", acao: "enviar", valor: "quanto gastei esse mês?" },
  { rotulo: "Preço de um cozinheiro", acao: "enviar", valor: "quanto pagar a diária de um cozinheiro?" },
];

/** Consultor especialista do BiKô Aí para a empresa: responde com os dados reais da conta. */
export default function Assistente() {
  const { usuario } = useSessao();
  const navegar = useNavigate();
  const [aberto, setAberto] = useState(false);
  const [texto, setTexto] = useState("");
  const [pensando, setPensando] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([
    { de: "bot", texto: `Olá, ${nomeEmpresa(usuario)}! Sou o consultor do BiKô Aí. Pergunte qualquer coisa sobre suas vagas, pagamentos, regras ou preços.`, botoes: INICIAIS },
  ]);
  const fim = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fim.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs, aberto]);

  async function enviar(t: string) {
    if (!t.trim() || pensando) return;
    setTexto("");
    setMsgs((m) => [...m, { de: "eu", texto: t }]);
    setPensando(true);
    try {
      const r = await api("/assistente/empresa", { body: { texto: t } });
      setMsgs((m) => [...m, { de: "bot", texto: r.texto, botoes: r.botoes }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { de: "bot", texto: e.message }]);
    } finally {
      setPensando(false);
    }
  }

  function tocar(b: Botao) {
    if (b.acao === "enviar") enviar(b.valor);
    else {
      navegar(b.valor);
      if (window.innerWidth < 820) setAberto(false);
    }
  }

  return (
    <>
      {!aberto && (
        <button className="assistente-botao" onClick={() => setAberto(true)} aria-label="Abrir o consultor BiKô Aí">
          <MessageCircle size={22} /> <span>Consultor IA</span>
        </button>
      )}
      {aberto && (
        <aside className="assistente" aria-label="Consultor BiKô Aí">
          <header>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Sparkles size={18} color="var(--amarelo)" />
              <div><b>Consultor BiKô Aí</b><small>Especialista no seu negócio</small></div>
            </div>
            <button className="botao texto" aria-label="Fechar" onClick={() => setAberto(false)}><X size={18} /></button>
          </header>
          <div className="assistente-msgs">
            {msgs.map((m, i) => (
              <div key={i} className={`msg ${m.de}`}>
                <div className="balao">{m.texto}</div>
                {m.botoes && m.botoes.length > 0 && (
                  <div className="chips" style={{ marginTop: 6 }}>
                    {m.botoes.map((b) => <button key={b.rotulo} className="chip" onClick={() => tocar(b)}>{b.rotulo}</button>)}
                  </div>
                )}
              </div>
            ))}
            {pensando && <div className="msg bot"><div className="balao digitando">digitando...</div></div>}
            <div ref={fim} />
          </div>
          <form onSubmit={(e: FormEvent) => { e.preventDefault(); enviar(texto); }}>
            <input value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Pergunte qualquer coisa..." aria-label="Mensagem" />
            <button className="botao" aria-label="Enviar" disabled={!texto.trim() || pensando}><ArrowUp size={18} /></button>
          </form>
        </aside>
      )}
    </>
  );
}
