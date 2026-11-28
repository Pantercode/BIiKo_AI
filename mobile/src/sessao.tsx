import { useFocusEffect } from "expo-router";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, sessao } from "./api";

export type Usuario = {
  id: number;
  nome: string;
  email: string;
  nivel: string;
  reputacao: number;
  bicos_concluidos: number;
  raio_km: number;
  turnos: string[];
  dias: number[];
  aceita_feriados: boolean;
  chave_pix: string | null;
  canais: { whatsapp?: boolean; email?: boolean };
  kit_saldo: string;
  bicos_sem_taxa: number;
  faltam_para_fidelidade: number;
  foto_url: string | null;
  profissoes: { ocupacao_codigo: string; nome: string; registro_profissional: string | null }[];
  [k: string]: any;
};

type Ctx = {
  usuario: Usuario | null;
  pronto: boolean;
  entrar: (token: string, u: Usuario) => Promise<void>;
  sair: () => Promise<void>;
  atualizar: () => Promise<void>;
};

const Contexto = createContext<Ctx>(null as unknown as Ctx);

export function SessaoProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [pronto, setPronto] = useState(false);

  const atualizar = useCallback(async () => {
    setUsuario(await api<Usuario>("/auth/eu"));
  }, []);

  useEffect(() => {
    sessao.aoExpirar(() => setUsuario(null));
    sessao
      .carregar()
      .then((t) => (t ? atualizar() : undefined))
      .catch(() => sessao.sair())
      .finally(() => setPronto(true));
  }, [atualizar]);

  return (
    <Contexto.Provider
      value={{
        usuario,
        pronto,
        atualizar,
        entrar: async (t, u) => { await sessao.salvar(t); setUsuario(u); },
        sair: async () => { await sessao.sair(); setUsuario(null); },
      }}
    >
      {children}
    </Contexto.Provider>
  );
}

export const useSessao = () => useContext(Contexto);

/** Carrega dados da API sempre que a tela volta ao foco. */
export function useDados<T>(carregar: () => Promise<T>, deps: unknown[] = []) {
  const [dados, setDados] = useState<T | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [atualizando, setAtualizando] = useState(false);
  const buscar = useCallback(async () => {
    setErro(null);
    try {
      setDados(await carregar());
    } catch (e: any) {
      setErro(e.message);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useFocusEffect(useCallback(() => { buscar(); }, [buscar]));
  return {
    dados, erro, setDados,
    recarregar: buscar,
    atualizando,
    puxar: async () => { setAtualizando(true); await buscar(); setAtualizando(false); },
  };
}
