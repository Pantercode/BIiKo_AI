export const API_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const CHAVE = "bikoai_empresa_token";

export const sessao = {
  token: () => localStorage.getItem(CHAVE),
  salvar: (t: string) => localStorage.setItem(CHAVE, t),
  sair: () => localStorage.removeItem(CHAVE),
};

export class ErroApi extends Error {
  status: number;
  constructor(msg: string, status: number) {
    super(msg);
    this.status = status;
  }
}

function mensagem(dados: any): string {
  const d = dados?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d.length) {
    const campo = d[0].loc?.slice(-1)[0];
    return `Confira o campo ${campo ?? ""}: ${d[0].msg}`.replace("Value error, ", "");
  }
  return "Algo deu errado. Tente de novo.";
}

export async function api<T = any>(caminho: string, opcoes: { method?: string; body?: unknown } = {}): Promise<T> {
  const token = sessao.token();
  const r = await fetch(`${API_URL}${caminho}`, {
    method: opcoes.method ?? (opcoes.body !== undefined ? "POST" : "GET"),
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: opcoes.body !== undefined ? JSON.stringify(opcoes.body) : undefined,
  });
  const dados = await r.json().catch(() => null);
  if (!r.ok) {
    if (r.status === 401 && token) {
      sessao.sair();
    }
    throw new ErroApi(mensagem(dados), r.status);
  }
  return dados as T;
}

export async function baixar(caminho: string, nome: string) {
  const r = await fetch(`${API_URL}${caminho}`, { headers: { Authorization: `Bearer ${sessao.token()}` } });
  if (!r.ok) throw new ErroApi("Não foi possível baixar o arquivo.", r.status);
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = nome;
  a.click();
  URL.revokeObjectURL(url);
}

export const brl = (v: number | string | null | undefined) =>
  Number(v ?? 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

export const dataBR = (v?: string | null) => (v ? new Date(v.length === 10 ? v + "T12:00:00" : v).toLocaleDateString("pt-BR") : "-");

export const dataHoraBR = (v?: string | null) =>
  v ? new Date(v).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "-";

export function tempoRestante(segundos: number) {
  const d = Math.floor(segundos / 86400);
  const h = Math.floor((segundos % 86400) / 3600);
  const m = Math.floor((segundos % 3600) / 60);
  if (d > 0) return `${d}d ${h}h`;
  if (h > 0) return `${h}h ${m}min`;
  return `${m}min`;
}

export const STATUS: Record<string, { rotulo: string; cor: string }> = {
  aguardando_pix: { rotulo: "Aguardando pagamento", cor: "amarelo" },
  confirmado: { rotulo: "Pago · confirmado", cor: "azul" },
  em_andamento: { rotulo: "Trabalhando", cor: "verde" },
  concluido: { rotulo: "Concluído", cor: "azul" },
  repassado: { rotulo: "Pago ao profissional", cor: "verde" },
  cancelado: { rotulo: "Cancelado", cor: "cinza" },
  disputa: { rotulo: "Em análise", cor: "vermelho" },
  falta: { rotulo: "Falta", cor: "vermelho" },
  aberta: { rotulo: "Aberta", cor: "verde" },
  preenchida: { rotulo: "Preenchida", cor: "azul" },
  cancelada: { rotulo: "Cancelada", cor: "cinza" },
};
