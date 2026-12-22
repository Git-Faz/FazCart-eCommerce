import api from "@/app/axios";
import type { AiChatRequest, AiChatResponse, AiProduct, AiSearchResponse } from "./types";

export const searchWithAi = (query: string, signal?: AbortSignal) =>
  api.post<AiSearchResponse>("/ai/search", { query, limit: 10 }, { signal });

export const askAi = (request: AiChatRequest, signal?: AbortSignal) =>
  api.post<AiChatResponse>("/ai/chat", request, { signal });

export type { AiProduct };
