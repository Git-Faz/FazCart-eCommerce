import { describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { useSearchParams } from "react-router-dom";
import SearchBar from "./SearchBar";
import { renderWithProviders } from "@/test/test-utils";
import { useAiProductSearch } from "@/features/ai/queries";
import { searchWithAi } from "@/features/ai/api";
import { toast } from "sonner";

vi.mock("@/features/ai/api", () => ({
  searchWithAi: vi.fn().mockResolvedValue({ data: { products: [] } }),
}));
vi.mock("sonner", () => ({ toast: { info: vi.fn() } }));

function SearchProbe() {
  const [params] = useSearchParams();
  const mode = params.get("mode") === "ai";
  useAiProductSearch(params.get("aiQuery") ?? "", mode);
  return null;
}

const signedIn = {
  auth: {
    user: { id: 1, email: "faz@example.com", username: "faz", role: ["USER"] },
    token: "token", status: "idle" as const, error: null,
  },
};

describe("SearchBar AI mode", () => {
  it("does not call AI when toggled or typed, and submits only on action", async () => {
    vi.mocked(searchWithAi).mockClear();
    renderWithProviders(<><SearchBar /><SearchProbe /></>, { route: "/products", preloadedState: signedIn });

    fireEvent.click(screen.getByRole("button", { name: "AI search" }));
    const input = screen.getByRole("textbox", { name: "Search products with AI" });
    fireEvent.change(input, { target: { value: "quiet keyboard" } });
    await new Promise((resolve) => setTimeout(resolve, 350));
    expect(searchWithAi).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Submit AI search" }));
    await waitFor(() => expect(searchWithAi).toHaveBeenCalledWith("quiet keyboard", expect.any(AbortSignal)));
  });

  it("prompts a guest to sign in without sending an AI request", () => {
    vi.mocked(searchWithAi).mockClear();
    renderWithProviders(<SearchBar />, { route: "/products" });
    fireEvent.click(screen.getByRole("button", { name: "AI search" }));
    fireEvent.change(screen.getByRole("textbox", { name: "Search products with AI" }), { target: { value: "headphones" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit AI search" }));
    expect(toast.info).toHaveBeenCalled();
    expect(searchWithAi).not.toHaveBeenCalled();
  });
});
