import { useQuery } from "@tanstack/react-query";
import { searchWithAi } from "./api";

export function useAiProductSearch(query: string, enabled: boolean) {
  return useQuery({
    queryKey: ["ai-product-search", query],
    queryFn: async ({ signal }) => (await searchWithAi(query, signal)).data,
    enabled: enabled && query.trim().length > 0,
    retry: false,
    staleTime: 30_000,
  });
}
