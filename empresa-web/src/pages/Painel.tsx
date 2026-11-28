import { Briefcase, CalendarDays, ChevronRight, Plus, Users } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { api, brl, dataBR, tempoRestante } from "../api";
import { nomeEmpresa, useSessao } from "../sessao";
import { Aviso, Cabecalho, Esqueleto, Selo, useDados, Vazio } from "../ui";

function saudacao() {
  const h = new Date().getHours();
  return h < 12 ? "Bom dia" : h < 18 ? "Boa tarde" : "Boa noite";
}

export default function Painel() {
  const { usuario } = useSessao();
  const navegar = useNavigate();
  const vagas = useDados(() => api<any[]>("/vagas/minhas"));
  const contratos = useDados(() => api<any[]>("/contratos"));
  const pendente = contratos.dados?.find((c) => c.status === "aguardando_pix");
  const agora = contratos.dados?.filter((c) => ["confirmado", "em_andamento", "concluido", "disputa"].includes(c.status)) ?? [];
  const abertas = vagas.dados?.filter((v) => v.status === "aberta") ?? [];

  return (
    <>
      <Cabecalho
        titulo={`${saudacao()}, ${nomeEmpresa(usuario)}`}
        subtitulo="Tudo o que precisa da sua atenção hoje."
        acao={<Link to="/publicar" className="botao"><Plus size={18} /> Publicar vaga</Link>}
      />
      {(vagas.erro || contratos.erro) && <Aviso tipo="erro">{vagas.erro || contratos.erro}</Aviso>}

      {pendente && (
        <div className="destaque sol">
          <div>
            <small>Falta pagar para confirmar {pendente.colaborador?.nome?.split(" ")[0] ?? "o profissional"}</small>
            <div className="grande">{tempoRestante(pendente.segundos_para_pix)}</div>
            <small>para pagar {brl(pendente.total_empresa)}. Sem pagamento no prazo, a contratação é cancelada.</small>
          </div>
          <button className="botao" onClick={() => navegar("/contratos")}>Pagar agora</button>
        </div>
      )}

      <section className="secao">
        <div className="titulo-secao"><h2>Vagas abertas</h2><small>{abertas.length} no total</small></div>
        {!vagas.dados ? <Esqueleto /> : abertas.length === 0 ? (
          <div className="lista"><Vazio icone={Briefcase} titulo="Nenhuma vaga aberta" texto="Publique uma vaga e os profissionais mais próximos são avisados na hora." acao={<Link to="/publicar" className="botao">Publicar vaga</Link>} /></div>
        ) : (
          <div className="lista">
            {abertas.map((v) => (
              <Link to={`/vagas/${v.id}`} className="linha" key={v.id}>
                <div className="icone"><CalendarDays size={18} /></div>
                <div className="meio">
                  <b>{v.titulo} {v.urgente && <Selo cor="amarelo" texto="Urgente" />} {v.aguardando_voce > 0 && <Selo cor="azul" texto={`${v.aguardando_voce} aguardando você`} />}</b>
                  <small>{dataBR(v.data_inicio)} · {v.dias} dia(s) de {v.horas_por_dia}h · {v.contratados}/{v.pessoas} pessoa(s) · {v.negociavel ? "negociável" : "preço fixo"}</small>
                </div>
                <div className="valor">{brl(v.diaria)}<small>por dia</small></div>
                <ChevronRight size={18} color="var(--texto-2)" />
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="secao">
        <div className="titulo-secao"><h2>Acontecendo agora</h2></div>
        {!contratos.dados ? <Esqueleto linhas={2} /> : agora.length === 0 ? (
          <div className="lista"><Vazio icone={Users} titulo="Ninguém trabalhando agora" texto="Quando um profissional fizer check-in, você vê aqui e recebe um link para confirmar a chegada." /></div>
        ) : (
          <div className="lista">
            {agora.map((c) => (
              <Link to="/contratos" className="linha" key={c.id}>
                <div className="icone" style={{ background: "var(--verde-claro)", color: "var(--verde)" }}><Users size={18} /></div>
                <div className="meio">
                  <b>{c.vaga} · contrato #{c.id}</b>
                  <small>{c.colaborador?.nome} · {dataBR(c.inicio_servico)}</small>
                </div>
                <Selo status={c.status} />
                <ChevronRight size={18} color="var(--texto-2)" />
              </Link>
            ))}
          </div>
        )}
      </section>
    </>
  );
}
