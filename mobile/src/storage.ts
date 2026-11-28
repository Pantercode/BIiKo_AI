import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

/** Guarda dados sensíveis no cofre do aparelho (Keychain / Keystore). No navegador usa o localStorage. */
export const storage = {
  async get(chave: string): Promise<string | null> {
    if (Platform.OS === "web") return globalThis.localStorage?.getItem(chave) ?? null;
    return SecureStore.getItemAsync(chave);
  },
  async set(chave: string, valor: string) {
    if (Platform.OS === "web") return globalThis.localStorage?.setItem(chave, valor);
    return SecureStore.setItemAsync(chave, valor);
  },
  async remove(chave: string) {
    if (Platform.OS === "web") return globalThis.localStorage?.removeItem(chave);
    return SecureStore.deleteItemAsync(chave);
  },
};
