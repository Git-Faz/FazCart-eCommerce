import { type JSX, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import ProductCard from "@/features/products/components/ProductCard";
import placeholder from "@/assets/images/placeholder.jpg";
import { useAddToCart } from "@/features/cart/mutation";
import { toast } from "sonner";
import Loading from "@/shared/components/ui/myUI/Loading";
import Error from "@/shared/components/ui/myUI/Error";
import { useAuth } from "@/features/auth/useAuth";
import { useProducts } from "../queries";
import { type ProductsListProps } from "../types";
import { cn } from "@/shared/utils/utils";
import { useAiProductSearch } from "@/features/ai/queries";
import { Button } from "@/shared/components/ui/button";

export default function ProductsList({
  query: propQuery,
  category: propCategory,
  hidePagination = false,
  size,
  sortBy,
  direction,
  minPrice,
  maxPrice,
  className,
  aiMode = false,
  aiQuery = "",
}: ProductsListProps): JSX.Element {
  const [searchParams] = useSearchParams();

  const query =
    propQuery ?? searchParams.get("name")?.trim()?.toLowerCase() ?? "";

  const category = propCategory ?? searchParams.get("category") ?? undefined;

  const [page, setPage] = useState(0);

  const { isLoggedIn } = useAuth();
  const navigate = useNavigate();

  const { data, isLoading, isFetching, isError } = useProducts({
    query: query,
    page,
    category,
    ...(size !== undefined && { size }),
    sortBy,
    direction,
    minPrice,
    maxPrice,
    enabled: !aiMode,
  });
  const aiSearch = useAiProductSearch(aiQuery, aiMode);
  const { mutate: addToCart, isPending } = useAddToCart();

  const products = aiMode ? aiSearch.data?.products ?? [] : data?.content ?? [];
  const totalPages = data?.totalPages ?? 0;

  useEffect(() => {
    setPage(0);
  }, [query, category, sortBy, direction, minPrice, maxPrice]);

  function handleAddToCart(prodId: number, qty = 1) {
    if (!isLoggedIn) {
      toast.info(
        <>
          <Link to="/auth" className="underline">
            Login
          </Link>{" "}
          to add items to cart
        </>,
      );
      return;
    }
    addToCart(
      { productId: prodId, quantity: qty },
      {
        onSuccess: () => {
          toast.success("Item added to cart!");
        },
        onError: () => {
          toast.error("Failed to add item to cart");
        },
      },
    );
  }

  if (aiMode && !aiQuery) {
    return <p className="mx-auto max-w-xl px-4 py-16 text-center text-sm text-slate-600 dark:text-slate-300">Describe what you’re looking for, then submit to see relevant products.</p>;
  }

  if (aiMode && (aiSearch.isLoading || aiSearch.isFetching)) {
    return <div className="flex min-h-40 items-center justify-center" role="status"><Loading message="Finding relevant products…" /></div>;
  }
  if (!aiMode && (isLoading || isFetching)) return <Loading message="Loading Products..." />;

  if (aiMode && aiSearch.isError) {
    return <div className="mx-auto my-10 max-w-md px-4 text-center" role="alert"><p className="text-base font-medium">AI search is unavailable right now.</p><p className="mt-1 text-sm text-slate-600 dark:text-slate-300">Regular search is still available.</p><Button className="mt-4 bg-blue-600 text-white hover:bg-blue-700" onClick={() => void aiSearch.refetch()}>Retry AI search</Button></div>;
  }

  if (!aiMode && isError) {
    return <Error errorMsg="Could not load products..." />;
  }

  if (aiMode && products.length === 0) {
    return <div className="mx-auto my-10 max-w-xl px-4 text-center"><h2 className="text-xl font-semibold">No relevant products found</h2><p className="mt-2 text-sm text-slate-600 dark:text-slate-300">Try describing the product another way, or switch to regular search.</p></div>;
  }

  return (
    <div
      className={cn(
        "w-full px-2 sm:px-3 md:px-1 lg:px-0 bg-transparent",
        className,
      )}
    >
      <div className="grid grid-cols-2 overflow-x-scroll gap-5 sm:gap-4 md:grid-cols-[repeat(auto-fit,minmax(220px,220px))] md:justify-center">
        {products.map((product) => (
          <ProductCard
            key={product.id}
            img={{
              link: product.imageUrl || placeholder,
              alt: "product image",
            }}
            name={product.name}
            price={product.price}
            onClick={() => navigate(`/products/${product.id}`)}
            onBtnClick={() => handleAddToCart(product.id)}
            disabled={isPending}
            classname="bg-white/90 dark:bg-[#000924]/10 border border-black/5 dark:border-white/10
            text-gray-900 dark:text-white w-full max-w-65 mx-auto"
          />
        ))}
      </div>

      {!aiMode && !hidePagination && (
        <div className="mt-8 flex justify-center gap-4">
          <button
            disabled={page === 0}
            onClick={() => setPage((prev) => prev - 1)}
            className="px-4 py-2 border rounded"
          >
            Previous
          </button>

          <span>
            Page {page + 1} of {totalPages}
          </span>

          <button
            disabled={page + 1 >= totalPages}
            onClick={() => setPage((prev) => prev + 1)}
            className="px-4 py-2 border rounded"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
