import Constants from "expo-constants";
import * as Crypto from "expo-crypto";
import { Platform } from "react-native";
import { storage } from "./storage";

/**
 * Endereço da API:
 * 1) EXPO_PUBLIC_API_URL ou "extra.apiUrl" no app.json, se definidos;
 * 2) em desenvolvimento, o mesmo computador que roda o Expo (porta 8000).
 */
function hostDev(): string | null {
  const host = Constants.expoConfig?.hostUri?.split(":")[0];
  return host ?? null;
}

const extra = (Constants.expoConfig?.extra ?? {}) as Record<string, unknown>;
/** Só aceita texto não vazio (valores ausentes podem chegar como objeto no navegador). */
const texto = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);

export const API_URL: string =
  texto(process.env.EXPO_PUBLIC_API_URL) ??
  texto(extra.apiUrl) ??
  (Platform.OS === "web" ? "http://localhost:8000" : hostDev() ? `http://${hostDev()}:8000` : Platform.OS === "android" ? "http://10.0.2.2:8000" : "http://localhost:8000");

export const WEB_URL: string =
  texto(process.env.EXPO_PUBLIC_WEB_URL) ?? texto(extra.webUrl) ?? (Platform.OS === "web" ? "http://localhost:5173" : `http://${hostDev() ?? "localhost"}:5173`);

const CHAVE_TOKEN = "bikoai_token";
let tokenMemoria: string | null = null;
let aoExpirar: (() => void) | null = null;

export const sessao = {
  async carregar() {
    tokenMemoria = await storage.get(CHAVE_TOKEN);
    return tokenMemoria;
  },
  async salvar(t: string) {
    tokenMemoria = t;
    await storage.set(CHAVE_TOKEN, t);
  },
  async sair() {
    tokenMemoria = null;
    await storage.remove(CHAVE_TOKEN);
  },
  aoExpirar(fn: () => void) {
    aoExpirar = fn;
  },
};

export async function idAparelho(): Promise<string> {
  let id = await storage.get("bikoai_aparelho");
  if (!id) {
    id = `${Platform.OS}-${Crypto.randomUUID()}`;
    await storage.set("bikoai_aparelho", id);
  }
  return id;
}

function mensagem(dados: any): string {
  const d = dados?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d.length) return `Confira o campo ${d[0].loc?.slice(-1)[0] ?? ""}: ${String(d[0].msg).replace("Value error, ", "")}`;
  return "Algo deu errado. Tente de novo.";
}

export async function api<T = any>(caminho: string, opcoes: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (tokenMemoria) headers.Authorization = `Bearer ${tokenMemoria}`;
  if (!opcoes.form) headers["Content-Type"] = "application/json";
  let r: Response;
  try {
    r = await fetch(`${API_URL}${caminho}`, {
      method: opcoes.method ?? (opcoes.body !== undefined || opcoes.form ? "POST" : "GET"),
      headers,
      body: opcoes.form ?? (opcoes.body !== undefined ? JSON.stringify(opcoes.body) : undefined),
    });
  } catch {
    throw new Error("Sem conexão com o BiKô Aí. Confira sua internet.");
  }
  const dados = await r.json().catch(() => null);
  if (!r.ok) {
    if (r.status === 401 && tokenMemoria) {
      await sessao.sair();
      aoExpirar?.();
    }
    throw new Error(mensagem(dados));
  }
  return dados as T;
}

export const brl = (v: number | string | null | undefined) =>
  "R$ " + Number(v ?? 0).toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, ".");

export const dataBR = (v?: string | null) => {
  if (!v) return "-";
  const [a, m, d] = v.slice(0, 10).split("-");
  return `${d}/${m}/${a}`;
};

export const diaSemana = (v: string) => {
  const dias = ["dom.", "seg.", "ter.", "qua.", "qui.", "sex.", "sáb."];
  const d = new Date(v.slice(0, 10) + "T12:00:00");
  return `${dias[d.getDay()]}, ${dataBR(v).slice(0, 5)}`;
};

export const horaBR = (v?: string | null) => (v ? v.slice(11, 16) : "-");
