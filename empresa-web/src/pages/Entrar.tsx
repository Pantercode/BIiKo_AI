import { Building2, Home } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";
import { api } from "../api";
import { useSessao } from "../sessao";
import { Aviso } from "../ui";

function idAparelho() {
  let id = localStorage.getItem("bikoai_aparelho");
  if (!id) {
    id = "web-" + crypto.randomUUID();
    localStorage.setItem("bikoai_aparelho", id);
  }
  return id;
}

export default function Entrar() {
  const { entrar } = useSessao();
  const [modo, setModo] = useState<"login" | "cadastro">("login");
  const [erro, setErro] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [codigo, setCodigo] = useState("");
  const [pedeCodigo, setPedeCodigo] = useState(false);
  const [f, setF] = useState<Record<string, string>>({ pessoa: "PJ", cidade: "Belo Horizonte", uf: "MG" });
  const set = (k: string) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function login(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      if (pedeCodigo) {
        const r = await api("/auth/codigo", { body: { email, device_id: idAparelho(), codigo } });
        entrar(r.token, r.usuario);
        return;
      }
      const r = await api("/auth/login", { body: { email, senha, device_id: idAparelho() } });
      if (r.requer_codigo) {
        setPedeCodigo(true);
        setInfo(r.mensagem + (r.codigo_dev ? ` (modo de teste: ${r.codigo_dev})` : ""));
      } else if (r.usuario.tipo === "colaborador") {
        setErro("Esta conta é de colaborador. Use o app BiKô Aí no celular.");
      } else entrar(r.token, r.usuario);
    } catch (e: any) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  async function buscarCnpj() {
    setErro(null);
    try {
      const r = await api(`/cadastro/cnpj/${f.cnpj ?? ""}`);
      setF({ ...f, ...Object.fromEntries(Object.entries(r).filter(([, v]) => v)) as Record<string, string> });
      setInfo(`Encontramos ${r.razao_social} (${r.situacao}).`);
    } catch (e: any) {
      setErro(e.message);
    }
  }

  const [cepInfo, setCepInfo] = useState<{ tipo: "buscando" | "ok" | "erro"; texto: string } | null>(null);
  const numeroRef = useRef<HTMLInputElement>(null);

  /** Máscara 00000-000; com 8 dígitos, busca o endereço na hora e pula para o número. */
  async function digitarCep(valor: string) {
    const d = valor.replace(/\D/g, "").slice(0, 8);
    setF((x) => ({ ...x, cep: d.length > 5 ? `${d.slice(0, 5)}-${d.slice(5)}` : d }));
    if (d.length < 8) return setCepInfo(null);
    setCepInfo({ tipo: "buscando", texto: "Buscando endereço..." });
    try {
      const r = await api(`/cadastro/cep/${d}`);
      setF((x) => ({
        ...x, endereco: r.endereco ?? x.endereco ?? "", bairro: r.bairro ?? x.bairro ?? "", cidade: r.cidade ?? x.cidade ?? "",
        uf: r.uf ?? x.uf ?? "", lat: r.lat ?? "", lng: r.lng ?? "",
      }));
      setCepInfo({ tipo: "ok", texto: `${r.cidade}/${r.uf}` });
      numeroRef.current?.focus();
    } catch {
      setCepInfo({ tipo: "erro", texto: "Não achamos esse CEP. Confira os números ou preencha o endereço à mão." });
    }
  }

  async function cadastrar(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      const corpo: Record<string, unknown> = { ...f };
      corpo.lat = f.lat ? Number(f.lat) : null;
      corpo.lng = f.lng ? Number(f.lng) : null;
      const r = await api("/cadastro/contratante", { body: corpo });
      entrar(r.token, r.usuario);
    } catch (e: any) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="entrar">
      <section className="lado">
        <img src="/icone.svg" alt="" width={64} height={64} style={{ borderRadius: 16 }} />
        <h1>Tem bico?<br />BiKô Aí.</h1>
        <p>Gente treinada, uniformizada e segurada para trabalhar na sua empresa ou na sua casa, por um ou poucos dias. Você só paga depois de contratar.</p>
      </section>
      <section className="form">
        <div>
          {modo === "login" ? (
            <form onSubmit={login}>
              <h1 style={{ marginBottom: 18 }}>Entrar</h1>
              {erro && <Aviso tipo="erro">{erro}</Aviso>}
              {info && <Aviso>{info}</Aviso>}
              {!pedeCodigo ? (
                <>
                  <div className="campo"><label htmlFor="email">E-mail</label><input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></div>
                  <div className="campo"><label htmlFor="senha">Senha</label><input id="senha" type="password" autoComplete="current-password" required value={senha} onChange={(e) => setSenha(e.target.value)} /></div>
                </>
              ) : (
                <div className="campo"><label htmlFor="codigo">Código de 6 dígitos</label><input id="codigo" inputMode="numeric" maxLength={6} required value={codigo} onChange={(e) => setCodigo(e.target.value)} /></div>
              )}
              <button className="botao cheio" disabled={enviando}>{enviando ? "Entrando..." : pedeCodigo ? "Confirmar código" : "Entrar"}</button>
              <p style={{ textAlign: "center", marginTop: 18 }}>
                Ainda não tem conta? <button type="button" className="botao texto" onClick={() => { setModo("cadastro"); setErro(null); setInfo(null); }}>Criar conta grátis</button>
              </p>
            </form>
          ) : (
            <form onSubmit={cadastrar}>
              <h1 style={{ marginBottom: 6 }}>Criar conta</h1>
              <p style={{ color: "var(--texto-2)", marginTop: 0 }}>Para empresas e para famílias que contratam em casa.</p>
              {erro && <Aviso tipo="erro">{erro}</Aviso>}
              {info && <Aviso tipo="ok">{info}</Aviso>}
              <div className="opcoes">
                <button type="button" className={`opcao ${f.pessoa === "PJ" ? "ativa" : ""}`} onClick={() => setF({ ...f, pessoa: "PJ" })}><b><Building2 size={16} /> Empresa</b><small>Com CNPJ</small></button>
                <button type="button" className={`opcao ${f.pessoa === "PF" ? "ativa" : ""}`} onClick={() => setF({ ...f, pessoa: "PF" })}><b><Home size={16} /> Pessoa física</b><small>Com CPF</small></button>
              </div>
              {f.pessoa === "PJ" ? (
                <div className="campo">
                  <label htmlFor="cnpj">CNPJ</label>
                  <div className="copia"><input id="cnpj" required value={f.cnpj ?? ""} onChange={set("cnpj")} /><button type="button" className="botao secundario" onClick={buscarCnpj}>Buscar</button></div>
                </div>
              ) : (
                <div className="campo"><label htmlFor="cpf">CPF</label><input id="cpf" required value={f.cpf ?? ""} onChange={set("cpf")} /></div>
              )}
              <div className="dupla">
                <div className="campo"><label>Seu nome</label><input required value={f.nome ?? ""} onChange={set("nome")} /></div>
                <div className="campo"><label>Cargo</label><input value={f.cargo ?? ""} onChange={set("cargo")} placeholder="Gerente, dona da casa..." /></div>
              </div>
              <div className="dupla">
                <div className="campo"><label>E-mail</label><input type="email" required value={f.email ?? ""} onChange={set("email")} /></div>
                <div className="campo"><label>WhatsApp</label><input inputMode="tel" required value={f.whatsapp ?? ""} onChange={set("whatsapp")} /></div>
              </div>
              <div className="dupla">
                <div className="campo">
                  <label htmlFor="cep">CEP</label>
                  <input id="cep" required inputMode="numeric" autoComplete="postal-code" placeholder="00000-000" value={f.cep ?? ""} onChange={(e) => digitarCep(e.target.value)} />
                  {cepInfo && <span className="ajuda" role="status" style={{ color: cepInfo.tipo === "erro" ? "var(--vermelho)" : cepInfo.tipo === "ok" ? "var(--verde)" : undefined }}>{cepInfo.texto}</span>}
                </div>
                <div className="campo"><label htmlFor="numero">Número</label><input id="numero" ref={numeroRef} required value={f.numero ?? ""} onChange={set("numero")} /></div>
              </div>
              <div className="campo"><label>Endereço</label><input required value={f.endereco ?? ""} onChange={set("endereco")} /></div>
              <div className="dupla">
                <div className="campo"><label>Bairro</label><input value={f.bairro ?? ""} onChange={set("bairro")} /></div>
                <div className="campo"><label>Cidade</label><input required value={f.cidade ?? ""} onChange={set("cidade")} /></div>
              </div>
              <div className="campo"><label>Senha (mínimo 8 caracteres)</label><input type="password" minLength={8} required value={f.senha ?? ""} onChange={set("senha")} /></div>
              <button className="botao cheio" disabled={enviando}>{enviando ? "Criando..." : "Criar conta"}</button>
              <p style={{ textAlign: "center", marginTop: 18 }}>
                Já tem conta? <button type="button" className="botao texto" onClick={() => setModo("login")}>Entrar</button>
              </p>
            </form>
          )}
        </div>
      </section>
    </div>
  );
}
