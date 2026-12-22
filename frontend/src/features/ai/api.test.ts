import { describe, expect, it, vi } from "vitest";
import api from "@/app/axios";
import { askAi, searchWithAi } from "./api";

vi.mock("@/app/axios", () => ({
  default: { post: vi.fn() },
}));

describe("AI API", () => {
  it("sends the verified AI search contract through Core", async () => {
    vi.mocked(api.post).mockResolvedValue({ data: { products: [] } });
    await searchWithAi("quiet keyboard");
    expect(api.post).toHaveBeenCalledWith("/api/ai/search", { query: "quiet keyboard", limit: 10 }, { signal: undefined });
  });

  it("sends only the current question to chat", async () => {
    vi.mocked(api.post).mockResolvedValue({ data: { answer: "Try this", source_product_ids: [4] } });
    await askAi({ question: "Compare these", limit: 8 });
    expect(api.post).toHaveBeenCalledWith("/api/ai/chat", { question: "Compare these", limit: 8 }, { signal: undefined });
  });
});
