import { useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import { Aviso } from "../ui";

/** Link enviado por e-mail ao colaborador aprovado. */
export default function CriarSenha() {
  const { token } = useParams();
  const [senha, setSenha] = useState("");
  const [repetir, setRepetir] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [ok, setOk] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    if (senha !== repetir) return setErro("As senhas não são iguais.");
    try {
      await api("/cadastro/definir-senha", { body: { token, senha } });
      setOk(true);
    } catch (e: any) {
      setErro(e.message);
    }
  }

  return (
    <div className="publica">
      <div className="marca"><img src="/icone.svg" alt="" /><b>BiKô Aí</b></div>
      {ok ? (
        <Aviso tipo="ok">Senha criada! Agora é só abrir o app BiKô Aí e entrar com seu e-mail e a nova senha.</Aviso>
      ) : (
        <form className="cartao" onSubmit={enviar}>
          <h1 style={{ marginBottom: 6 }}>Crie sua senha</h1>
          <p style={{ color: "var(--texto-2)" }}>Seu cadastro foi aprovado. Use pelo menos 8 caracteres.</p>
          {erro && <Aviso tipo="erro">{erro}</Aviso>}
          <div className="campo"><label htmlFor="s1">Senha</label><input id="s1" type="password" minLength={8} required value={senha} onChange={(e) => setSenha(e.target.value)} /></div>
          <div className="campo"><label htmlFor="s2">Repita a senha</label><input id="s2" type="password" minLength={8} required value={repetir} onChange={(e) => setRepetir(e.target.value)} /></div>
          <button className="botao cheio">Criar senha</button>
        </form>
      )}
    </div>
  );
}
