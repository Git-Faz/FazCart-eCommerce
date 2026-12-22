import { describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import AiChat from "./AiChat";
import { askAi } from "../api";

vi.mock("../api", () => ({ askAi: vi.fn() }));
vi.mock("sonner", () => ({ toast: { info: vi.fn() } }));

describe("AiChat", () => {
  it("sends an explicit message and renders returned source IDs", async () => {
    vi.mocked(askAi).mockResolvedValue({
      data: { answer: "A useful answer\nwith a second line", source_product_ids: [42] },
    } as never);
    renderWithProviders(<AiChat />, {
      preloadedState: {
        auth: {
          user: { id: 1, email: "faz@example.com", username: "faz", role: ["USER"] },
          token: "token", status: "idle", error: null,
        },
      },
    });

    fireEvent.click(screen.getByRole("button", { name: "Open chat assistant" }));
    fireEvent.change(screen.getByRole("textbox", { name: "Message the FazCart assistant" }), { target: { value: "Compare these" } });
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));

    await waitFor(() => expect(askAi).toHaveBeenCalledWith({ question: "Compare these", limit: 8 }));
    expect(await screen.findByText(/A useful answer/)).toHaveClass("whitespace-pre-wrap");
    expect(screen.getByRole("link", { name: "View product 42" })).toHaveAttribute("href", "/products/42");
  });

  it("does not send a blank message", () => {
    renderWithProviders(<AiChat />);
    fireEvent.click(screen.getByRole("button", { name: "Open chat assistant" }));
    expect(screen.getByRole("button", { name: "Send message" })).toBeDisabled();
    expect(askAi).not.toHaveBeenCalled();
  });
});
