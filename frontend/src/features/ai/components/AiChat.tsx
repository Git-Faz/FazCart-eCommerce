import { useEffect, useRef, useState, type FormEvent, type JSX } from "react";
import { Link, useLocation } from "react-router-dom";
import { Bot, MessageCircle, Send, X } from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/features/auth/useAuth";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { askAi } from "../api";
import type { AiChatResponse } from "../types";

interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  text: string;
  sources?: number[];
  failed?: boolean;
}

export default function AiChat(): JSX.Element {
  const { isLoggedIn } = useAuth();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pending, setPending] = useState(false);
  const [retryQuestion, setRetryQuestion] = useState<string | null>(null);
  const launcherRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const sequence = useRef(0);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  useEffect(() => {
    if (open && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, pending, open]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        launcherRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  const sendQuestion = async (question: string, addUserMessage: boolean) => {
    if (pending) return;
    const clean = question.trim();
    if (!clean) return;
    if (!isLoggedIn) {
      toast.info(
        <span>Sign in to chat with FazCart. <Link to="/auth" className="underline">Sign in</Link></span>,
      );
      return;
    }

    if (addUserMessage) {
      sequence.current += 1;
      setMessages((current) => [...current, { id: sequence.current, role: "user", text: clean }]);
    }
    setPending(true);
    setRetryQuestion(null);
    try {
      const response = await askAi({ question: clean, limit: 8 });
      const result: AiChatResponse = response.data;
      sequence.current += 1;
      setMessages((current) => [
        ...current,
        {
          id: sequence.current,
          role: "assistant",
          text: result.answer,
          sources: result.source_product_ids ?? [],
        },
      ]);
    } catch {
      sequence.current += 1;
      setMessages((current) => [
        ...current,
        { id: sequence.current, role: "assistant", text: "I couldn’t get an answer. Try again.", failed: true },
      ]);
      setRetryQuestion(clean);
    } finally {
      setPending(false);
    }
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const clean = value.trim();
    if (!clean || pending) return;
    setValue("");
    void sendQuestion(clean, true);
  };

  return (
    <div className={`fixed ${["/checkout", "/cart"].includes(location.pathname) ? "bottom-[max(6rem,env(safe-area-inset-bottom))]" : "bottom-[max(1rem,env(safe-area-inset-bottom))]"} right-4 z-[70] flex flex-col items-end gap-3 sm:right-6`}>
      {open && (
        <section
          id="fazcart-chat-panel"
          role="dialog"
          aria-label="FazCart chat assistant"
          aria-modal="false"
          className="flex h-[min(36rem,calc(100dvh-6rem-env(safe-area-inset-bottom)))] w-[min(23rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-xl border border-blue-200 bg-white text-slate-900 shadow-2xl dark:border-blue-500/40 dark:bg-[#000614] dark:text-slate-100 sm:h-[min(38rem,calc(100dvh-7rem))] sm:w-[24rem]"
        >
          <header className="flex shrink-0 items-center justify-between border-b border-blue-100 px-4 py-3 dark:border-blue-500/20">
            <div className="flex items-center gap-2">
              <span className="grid size-9 place-items-center rounded-lg bg-blue-100 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300"><Bot size={20} /></span>
              <div><h2 className="font-semibold leading-tight">FazCart assistant</h2><p className="text-xs text-slate-500 dark:text-slate-400">Product answers from the catalogue</p></div>
            </div>
            <Button variant="ghost" size="icon" aria-label="Close chat" onClick={() => { setOpen(false); launcherRef.current?.focus(); }}>
              <X size={18} />
            </Button>
          </header>

          <div ref={scrollRef} className="min-h-0 flex-1 space-y-3 overflow-y-auto px-3 py-4" aria-live="polite" aria-relevant="additions text">
            {messages.length === 0 && (
              <div className="mx-1 mt-2 rounded-lg border-l-2 border-blue-500 bg-blue-50 px-3 py-3 text-sm leading-relaxed text-slate-700 dark:bg-blue-950/30 dark:text-slate-200">
                Ask about products, features, or how two items compare.
              </div>
            )}
            {messages.map((message) => (
              <div key={message.id} className={`max-w-[90%] rounded-xl px-3 py-2.5 text-sm leading-relaxed ${message.role === "user" ? "ml-auto bg-blue-600 text-white" : "mr-auto border border-slate-200 bg-slate-50 dark:border-blue-500/20 dark:bg-white/5"}`}>
                <p className="whitespace-pre-wrap break-words">{message.text}</p>
                {message.failed && retryQuestion && !pending && (
                  <button type="button" className="mt-2 text-sm font-medium underline underline-offset-2 focus-visible:outline-2 focus-visible:outline-offset-2" onClick={() => void sendQuestion(retryQuestion, false)}>Retry</button>
                )}
                {!!message.sources?.length && (
                  <div className="mt-3 border-t border-current/15 pt-2">
                    <p className="mb-1 text-xs font-semibold">Products mentioned</p>
                    <ul className="space-y-1">
                      {message.sources.map((id) => <li key={id}><Link className="text-blue-700 underline underline-offset-2 dark:text-blue-300" to={`/products/${id}`} onClick={() => setOpen(false)}>View product {id}</Link></li>)}
                    </ul>
                  </div>
                )}
              </div>
            ))}
            {pending && <p className="mr-auto rounded-lg bg-blue-50 px-3 py-2 text-sm text-slate-600 dark:bg-blue-950/30 dark:text-slate-300" role="status">Finding an answer…</p>}
          </div>

          <form onSubmit={onSubmit} className="flex shrink-0 items-center gap-2 border-t border-blue-100 p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] dark:border-blue-500/20">
            <Input ref={inputRef} value={value} onChange={(event) => setValue(event.target.value)} disabled={pending} maxLength={1000} aria-label="Message the FazCart assistant" placeholder="Ask about a product…" className="min-w-0 border-slate-300 dark:border-blue-500/30" />
            <Button type="submit" size="icon" aria-label="Send message" disabled={pending || !value.trim()} className="shrink-0 bg-blue-600 text-white hover:bg-blue-700 dark:bg-blue-500 dark:hover:bg-blue-400"><Send size={17} /></Button>
          </form>
        </section>
      )}
      <div
        id="fazcart-chat-hint"
        role="tooltip"
        className="rounded-md border border-blue-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 shadow-md dark:border-blue-500/40 dark:bg-[#000614] dark:text-slate-100"
      >
        Need help? Ask AI
      </div>
      <Button
        ref={launcherRef}
        type="button"
        size="icon-lg"
        aria-label={open ? "Close chat assistant" : "Open chat assistant"}
        aria-expanded={open}
        aria-controls="fazcart-chat-panel"
        aria-describedby="fazcart-chat-hint"
        onClick={() => setOpen((current) => !current)}
        className="size-12 rounded-full bg-blue-600 text-white shadow-lg hover:bg-blue-700 focus-visible:ring-4 focus-visible:ring-blue-300 dark:bg-blue-500 dark:hover:bg-blue-400"
      >
        {open ? <X size={21} /> : <MessageCircle size={21} />}
      </Button>
    </div>
  );
}
