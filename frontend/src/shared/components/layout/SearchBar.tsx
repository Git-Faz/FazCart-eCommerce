import { useEffect, useState, type JSX } from "react";
import { Link, useNavigate, useLocation, useSearchParams } from "react-router-dom";
import { Input } from "../ui/input";
import { Button } from "../ui/button";
import { SearchIcon, Sparkles } from "lucide-react";
import { cn } from "@/shared/utils/utils";
import { useAuth } from "@/features/auth/useAuth";
import { toast } from "sonner";

interface SearchBarProps {
  onSearch?: (query: string) => void; // optional
  className?: string;
}

export default function SearchBar({ onSearch, className }: SearchBarProps): JSX.Element {
  const [searchParams, setSearchParams] = useSearchParams();
  const isAiMode = searchParams.get("mode") === "ai";
  const urlQuery = isAiMode
    ? searchParams.get("aiQuery") ?? searchParams.get("name") ?? ""
    : searchParams.get("name") ?? "";
  const [query, setQuery] = useState(urlQuery);
  const navigate = useNavigate();
  const location = useLocation();
  const { isLoggedIn } = useAuth();

  const isOnProductsPage =
    location.pathname === "/products";

  const navigateOrSearch = (trimmed: string) => {
    if (isAiMode) {
      if (trimmed && !isLoggedIn) {
        toast.info(<>Sign in to use AI search. <Link to="/auth" className="underline">Sign in</Link></>);
        return;
      }
      if (isOnProductsPage && trimmed) {
        const params = new URLSearchParams(searchParams);
        params.set("mode", "ai");
        params.set("aiQuery", trimmed);
        params.delete("category");
        setSearchParams(params, { replace: true });
      } else if (trimmed) {
        navigate(`/products?mode=ai&aiQuery=${encodeURIComponent(trimmed)}`);
      }
      return;
    }
    if (isOnProductsPage) {
      // Already on products — just update the URL param, no navigation
      setSearchParams(trimmed ? { name: trimmed } : {}, { replace: true });
    } else if (trimmed) {
      // else navigate to products with query
      navigate(`/products?name=${encodeURIComponent(trimmed)}`);
    }
  };

  // Sync input if URL param changes externally (e.g. browser back/forward)
  useEffect(() => {
    setQuery(urlQuery);
  }, [urlQuery]);

  // Debounced live search
  useEffect(() => {
    if (isAiMode) return;
    const handler = setTimeout(() => {
      const cleanQuery = query.trim().toLowerCase();

      if (cleanQuery.length > 0 && cleanQuery.length < 3) return;
      navigateOrSearch(cleanQuery);
    }, 300);

    return () => clearTimeout(handler);
  }, [query, isAiMode]);

  const handleExplicitSearch = () => {
    const cleanQuery = query.trim().toLowerCase();
    navigateOrSearch(cleanQuery);
    onSearch?.(cleanQuery);
  };

  const toggleMode = () => {
    const params = new URLSearchParams(searchParams);
    if (isAiMode) params.delete("mode");
    else params.set("mode", "ai");
    // A mode change only selects the next search flow. It does not resubmit an earlier AI query.
    params.delete("aiQuery");
    if (isOnProductsPage) setSearchParams(params, { replace: true });
    else navigate(params.size ? `/products?${params.toString()}` : "/products");
  };

  return (
    <div
      className={cn(
        "m-1 flex w-full min-w-0 flex-1 flex-col gap-1 p-1 sm:max-w-3xl sm:flex-row sm:gap-0 sm:p-2",
        className,
      )}
    >
      <div className="flex min-w-0 flex-1">
        <Input
          placeholder={isAiMode ? "Describe what you need…" : "Search products…"}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => { if (!isAiMode) handleExplicitSearch(); }}
          onKeyDown={(e) => e.key === "Enter" && handleExplicitSearch()}
          aria-label={isAiMode ? "Search products with AI" : "Search products"}
          className="min-w-0 rounded-r-none border-black bg-neutral-200 dark:border-blue-500/50 dark:bg-inherit focus-visible:ring-0 focus-visible:ring-transparent focus-visible:border-blue-500"
        />
        <Button
          type="button"
          size="icon"
          variant="default"
          aria-label={isAiMode ? "Submit AI search" : "Search products"}
          onClick={handleExplicitSearch}
          className="shrink-0 rounded-l-none border-blue-300 dark:bg-blue-500 dark:outline-blue-500"
        >
          <SearchIcon />
        </Button>
      </div>
      <Button
        type="button"
        variant={isAiMode ? "default" : "outline"}
        aria-pressed={isAiMode}
        onClick={toggleMode}
        className={cn("h-9 shrink-0 justify-center gap-1.5 px-3 text-xs sm:ml-2 sm:text-sm", isAiMode && "bg-blue-600 text-white hover:bg-blue-700 dark:bg-blue-500")}
      >
        <Sparkles size={15} />
        {isAiMode ? "AI search on" : "AI search"}
      </Button>
    </div>
  );
}
