/**
 * Paleta "Sol de BH": tirada do próprio ícone (degradê do K azul -> verde, seta amarela, risco laranja).
 * Fundo claro e textos em tinta índigo; nada de fundo escuro. O azul-noite fica só no ícone.
 */
export const cores = {
  noite: "#06102E", // só no ícone
  tinta: "#1B2559", // títulos e textos fortes
  azul: "#2F6BFF", // ações
  azulClaro: "#E8EFFF",
  verde: "#12A06B", // dinheiro e confirmações
  verdeClaro: "#DDF5EA",
  amarelo: "#FFD23F", // sol: urgência e destaque
  amareloClaro: "#FFF4C7",
  laranja: "#FF7A1A",
  laranjaClaro: "#FFE9D9",
  vermelho: "#E5383B",
  vermelhoClaro: "#FDEAEA",
  fundo: "#F5F8FF",
  cartao: "#FFFFFF",
  texto: "#1B2559",
  texto2: "#5E6A8F",
  borda: "#E1E7F5",
};

/** Assinatura da marca: o degradê do K. Usar só em destaques (um por tela). */
export const degradeK = ["#4F86FF", "#2FB7B0", "#22C793"] as const;
/** Sol: alertas alegres (prazo do Pix, urgente). */
export const degradeSol = ["#FFE27A", "#FFD23F", "#FFB938"] as const;

export const fontes = {
  marca: "Unbounded_600SemiBold",
  normal: "Sora_400Regular",
  media: "Sora_500Medium",
  semi: "Sora_600SemiBold",
  negrito: "Sora_700Bold",
};
