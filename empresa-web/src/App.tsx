import { BarChart3, CreditCard, LayoutGrid, LogOut, PlusCircle, ShieldCheck, Users } from "lucide-react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import Assistente from "./Assistente";
import Admin from "./pages/Admin";
import Contratos from "./pages/Contratos";
import CriarSenha from "./pages/CriarSenha";
import Entrar from "./pages/Entrar";
import Equipe from "./pages/Equipe";
import Identidade from "./pages/Identidade";
import NovaVaga from "./pages/NovaVaga";
import Painel from "./pages/Painel";
import Relatorio from "./pages/Relatorio";
import Validar from "./pages/Validar";
import VagaDetalhe from "./pages/VagaDetalhe";
import { useSessao } from "./sessao";
import { Esqueleto } from "./ui";

const MENU = [
  { para: "/", rotulo: "Início", icone: LayoutGrid },
  { para: "/publicar", rotulo: "Publicar", icone: PlusCircle },
  { para: "/contratos", rotulo: "Pagamentos", icone: CreditCard },
  { para: "/relatorio", rotulo: "Relatório", icone: BarChart3 },
  { para: "/equipe", rotulo: "Equipe", icone: Users },
];

function Area() {
  const { usuario, carregando, sair } = useSessao();
  if (carregando) return <div className="conteudo"><Esqueleto linhas={4} /></div>;
  if (!usuario) return <Entrar />;
  const admin = usuario.tipo === "admin";
  const itens = admin ? [{ para: "/", rotulo: "Operação", icone: ShieldCheck }] : MENU;

  return (
    <div className="layout">
      <aside className="lateral">
        <div className="marca">
          <img src="/icone.svg" alt="" />
          <div>
            <b>BiKô Aí</b>
            <small>{admin ? "equipe interna" : "para empresas"}</small>
          </div>
        </div>
        {itens.map(({ para, rotulo, icone: Icone }) => (
          <NavLink key={para} to={para} end className={({ isActive }) => `menu ${isActive ? "ativo" : ""}`}>
            <Icone size={18} /> {rotulo}
          </NavLink>
        ))}
        <button className="menu menu-fim botao texto" style={{ justifyContent: "flex-start" }} onClick={sair}>
          <LogOut size={18} /> Sair
        </button>
      </aside>
      <header className="topo">
        <div className="marca" style={{ padding: 0 }}>
          <img src="/icone.svg" alt="" />
          <b>BiKô Aí</b>
        </div>
        <button className="botao texto" aria-label="Sair" onClick={sair}><LogOut size={18} /></button>
      </header>
      <main className="conteudo">
        <Routes>
          {admin ? (
            <Route path="*" element={<Admin />} />
          ) : (
            <>
              <Route path="/" element={<Painel />} />
              <Route path="/publicar" element={<NovaVaga />} />
              <Route path="/vagas/:id" element={<VagaDetalhe />} />
              <Route path="/contratos" element={<Contratos />} />
              <Route path="/relatorio" element={<Relatorio />} />
              <Route path="/equipe" element={<Equipe />} />
              <Route path="*" element={<Navigate to="/" />} />
            </>
          )}
        </Routes>
      </main>
      {!admin && <Assistente />}
      <nav className="abas">
        {itens.map(({ para, rotulo, icone: Icone }) => (
          <NavLink key={para} to={para} end className={({ isActive }) => (isActive ? "ativo" : "")}>
            <Icone size={20} />
            {rotulo}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      {/* Páginas públicas, abertas por link, sem login */}
      <Route path="/validar/:token" element={<Validar />} />
      <Route path="/identidade/:token" element={<Identidade />} />
      <Route path="/criar-senha/:token" element={<CriarSenha />} />
      <Route path="/*" element={<Area />} />
    </Routes>
  );
}
