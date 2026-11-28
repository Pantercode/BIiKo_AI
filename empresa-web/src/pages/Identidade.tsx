import { BadgeCheck, XCircle } from "lucide-react";
import { useParams } from "react-router-dom";
import { api, dataHoraBR } from "../api";
import { Esqueleto, useDados } from "../ui";

/** Página aberta pelo QR Code da identidade digital do profissional. */
export default function Identidade() {
  const { token } = useParams();
  const { dados: d, erro } = useDados(() => api(`/identidade/verificar/${token}`), [token]);

  return (
    <div className="publica" style={{ textAlign: "center" }}>
      <div className="marca" style={{ justifyContent: "center" }}><img src="/icone.svg" alt="" /><b>BiKô Aí</b></div>
      {!d && !erro && <Esqueleto linhas={2} altura={160} />}
      {erro && (
        <div className="cartao">
          <XCircle size={48} color="var(--vermelho)" />
          <h1 style={{ margin: "12px 0" }}>Não confirmado</h1>
          <p>{erro}</p>
        </div>
      )}
      {d && (
        <div className="cartao">
          {d.foto_url ? (
            <img src={d.foto_url} alt={`Foto de ${d.nome}`} style={{ width: 140, height: 140, borderRadius: "50%", objectFit: "cover" }} />
          ) : (
            <div style={{ width: 140, height: 140, borderRadius: "50%", background: "var(--azul-claro)", margin: "0 auto" }} />
          )}
          <h1 style={{ margin: "14px 0 6px" }}>{d.nome}</h1>
          <span className="selo verde"><BadgeCheck size={12} /> Identidade verificada</span>
          <div className="grade" style={{ marginTop: 16 }}>
            <div className="numero"><small>Nível</small><b style={{ fontSize: 16 }}>{d.nivel}</b></div>
            <div className="numero"><small>Bicos</small><b>{d.bicos}</b></div>
            <div className="numero"><small>Reputação</small><b>{Math.round(d.reputacao)}</b></div>
          </div>
          {d.registros.map((r: any) => (
            <p key={r.registro}><b>{r.profissao}</b>: {r.registro}</p>
          ))}
          <p style={{ color: "var(--texto-2)", fontSize: 12 }}>Conferido em {dataHoraBR(d.conferido_em)}. Compare o rosto da foto com a pessoa à sua frente.</p>
        </div>
      )}
    </div>
  );
}
