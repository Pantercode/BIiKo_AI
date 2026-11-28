import * as ImagePicker from "expo-image-picker";
import * as Location from "expo-location";
import { Platform } from "react-native";

export type Foto = { uri: string; base64: string | null };

/** Abre a câmera (frontal para selfie) e devolve a foto em JPEG comprimido. */
export async function tirarFoto(frontal = false): Promise<Foto | null> {
  if (Platform.OS !== "web") {
    const p = await ImagePicker.requestCameraPermissionsAsync();
    if (!p.granted) throw new Error("Permita o uso da câmera nos ajustes do celular.");
  }
  const r = await ImagePicker.launchCameraAsync({
    mediaTypes: ["images"],
    cameraType: frontal ? ImagePicker.CameraType.front : ImagePicker.CameraType.back,
    quality: 0.5,
    base64: true,
  });
  if (r.canceled || !r.assets?.length) return null;
  return { uri: r.assets[0].uri, base64: r.assets[0].base64 ?? null };
}

export const dataUrl = (f: Foto | null) => (f?.base64 ? (f.base64.startsWith("data:") ? f.base64 : `data:image/jpeg;base64,${f.base64}`) : null);

/** Adiciona a foto a um FormData (multipart), funcionando no celular e no navegador. */
export async function anexar(form: FormData, campo: string, f: Foto) {
  if (Platform.OS === "web") {
    const blob = await (await fetch(f.uri)).blob();
    form.append(campo, blob, `${campo}.jpg`);
  } else {
    form.append(campo, { uri: f.uri, name: `${campo}.jpg`, type: "image/jpeg" } as unknown as Blob);
  }
}

export async function localizacao(): Promise<{ lat: number; lng: number } | null> {
  const p = await Location.requestForegroundPermissionsAsync();
  if (!p.granted) return null;
  const l = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
  return { lat: l.coords.latitude, lng: l.coords.longitude };
}
