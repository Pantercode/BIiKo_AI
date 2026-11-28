import Ionicons from "@expo/vector-icons/Ionicons";
import { Tabs } from "expo-router";
import { cores, fontes } from "../../src/tema";

const ABAS = [
  { nome: "index", titulo: "Início", icone: "chatbubbles" },
  { nome: "bicos", titulo: "Bicos", icone: "search" },
  { nome: "negociacoes", titulo: "Negociar", icone: "swap-horizontal" },
  { nome: "meus-bicos", titulo: "Meus bicos", icone: "briefcase" },
  { nome: "perfil", titulo: "Perfil", icone: "person-circle" },
] as const;

export default function LayoutAbas() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: cores.azul,
        tabBarInactiveTintColor: "#8A93AB",
        tabBarLabelStyle: { fontFamily: fontes.media, fontSize: 11 },
        tabBarStyle: { backgroundColor: "rgba(255,255,255,0.97)", borderTopColor: cores.borda },
      }}
    >
      {ABAS.map((a) => (
        <Tabs.Screen
          key={a.nome}
          name={a.nome}
          options={{
            title: a.titulo,
            tabBarIcon: ({ color, focused }) => <Ionicons name={(focused ? a.icone : `${a.icone}-outline`) as any} size={24} color={color as string} />,
          }}
        />
      ))}
    </Tabs>
  );
}
