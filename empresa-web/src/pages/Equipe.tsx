import { Trash2, UserPlus, Users } from "lucide-react";
import { useState, type FormEvent } from "react";
import { api } from "../api";
import { Aviso, Cabecalho, Esqueleto, Selo, useDados, Vazio } from "../ui";

export default function Equipe() {
  const { dados, erro, recarregar } = useDados(() => api<any[]>("/empresa/responsaveis"));
  const [f, setF] = useState({ nome: "", email: "", whatsapp: "", valida_presenca: true, financeiro: false });
  const [msg, setMsg] = useState<{ tipo: "erro" | "ok"; texto: string } | null>(null);

  async function salvar(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/empresa/responsaveis", { body: { ...f, email: f.email || null, whatsapp: f.whatsapp || null } });
      setF({ nome: "", email: "", whatsapp: "", valida_presenca: true, financeiro: false });
      setMsg({ tipo: "ok", texto: "Responsável adicionado." });
      recarregar();
    } catch (e: any) {
      setMsg({ tipo: "erro", texto: e.message });
    }
  }

  async function remover(id: number) {
    if (!confirm("Remover este responsável?")) return;
    await api(`/empresa/responsaveis/${id}`, { method: "DELETE" });
    recarregar();
  }

  return (
    <>
      <Cabecalho titulo="Equipe" subtitulo="Quem confirma a chegada e a saída dos profissionais e quem cuida dos pagamentos." />
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      <div style={{ display: "grid", gap: 18, gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", alignItems: "start" }}>
        <div>
          {!dados ? <Esqueleto /> : dados.length === 0 ? (
            <div className="lista"><Vazio icone={Users} titulo="Sem responsáveis" texto="Sem responsáveis, os links de validação chegam só para você." /></div>
          ) : (
            <div className="lista">
              {dados.map((r) => (
                <div className="linha" key={r.id}>
                  <div className="meio">
                    <b>{r.nome}</b>
                    <small>{[r.email, r.whatsapp].filter(Boolean).join(" · ")}</small>
                    <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                      {r.valida_presenca && <Selo cor="azul" texto="Valida presença" />}
                      {r.financeiro && <Selo cor="verde" texto="Financeiro" />}
                    </div>
                  </div>
                  <button className="botao perigo" aria-label={`Remover ${r.nome}`} onClick={() => remover(r.id)}><Trash2 size={16} /></button>
                </div>
              ))}
            </div>
          )}
        </div>
        <form className="cartao" onSubmit={salvar}>
          <h2 style={{ marginBottom: 14 }}>Adicionar responsável</h2>
          {msg && <Aviso tipo={msg.tipo}>{msg.texto}</Aviso>}
          <div className="campo"><label>Nome</label><input required value={f.nome} onChange={(e) => setF({ ...f, nome: e.target.value })} /></div>
          <div className="campo"><label>E-mail</label><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
          <div className="campo"><label>WhatsApp</label><input inputMode="tel" value={f.whatsapp} onChange={(e) => setF({ ...f, whatsapp: e.target.value })} /></div>
          <label className="check"><input type="checkbox" checked={f.valida_presenca} onChange={(e) => setF({ ...f, valida_presenca: e.target.checked })} /> Valida chegada e saída</label>
          <label className="check"><input type="checkbox" checked={f.financeiro} onChange={(e) => setF({ ...f, financeiro: e.target.checked })} /> Recebe as cobranças</label>
          <button className="botao cheio"><UserPlus size={16} /> Adicionar</button>
        </form>
      </div>
    </>
  );
}
