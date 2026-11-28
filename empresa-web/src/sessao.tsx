import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, sessao } from "./api";

export type Usuario = {
  id: number;
  tipo: "empresa" | "admin" | "colaborador";
  nome: string;
  email: string;
  nome_fantasia?: string | null;
  razao_social?: string | null;
};

type Ctx = { usuario: Usuario | null; carregando: boolean; entrar: (token: string, u: Usuario) => void; sair: () => void };
const Contexto = createContext<Ctx>({ usuario: null, carregando: true, entrar: () => {}, sair: () => {} });

export function SessaoProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [carregando, setCarregando] = useState(true);
  useEffect(() => {
    if (!sessao.token()) {
      setCarregando(false);
      return;
    }
    api<Usuario>("/auth/eu")
      .then(setUsuario)
      .catch(() => sessao.sair())
      .finally(() => setCarregando(false));
  }, []);
  return (
    <Contexto.Provider
      value={{
        usuario,
        carregando,
        entrar: (t, u) => { sessao.salvar(t); setUsuario(u); },
        sair: () => { sessao.sair(); setUsuario(null); },
      }}
    >
      {children}
    </Contexto.Provider>
  );
}

export const useSessao = () => useContext(Contexto);
export const nomeEmpresa = (u: Usuario | null) => u?.nome_fantasia || u?.razao_social || u?.nome || "";
