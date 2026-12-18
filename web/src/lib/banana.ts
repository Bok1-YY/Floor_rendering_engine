import type { ModelKey, GenParams } from "./types";

export const editNames = ["Nano Banana 3", "Nano Banana 2.1", "Nano Banana Pro", "Nano Banana 2", "Nano Banana 2 Lite", "Nano Banana"];
export const names = {
  b3: "Banana 3", b21: "Banana 2.1", pro: "Banana Pro", b2: "Banana 2",
  lite: "Banana 2 Lite", b1: "Banana 初代", sd35: "SD 3.5",
};
export const sizes = (key: ModelKey) => key === "b3" ? ["1K", "2K", "4K", "8K"]
  : key === "lite" || key === "b1" ? ["1K"] : key === "sd35" ? ["2K", "4K"] : ["1K", "2K", "4K"];
export function outputSize(key: ModelKey, params: GenParams) {
  const wanted = params.output_sizes?.[key] || params.resolution || "4K";
  const allowed = sizes(key);
  return allowed.includes(wanted) ? wanted : wanted === "1K" ? allowed[0] : allowed[allowed.length - 1];
}
