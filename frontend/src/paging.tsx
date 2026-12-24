import { useInfiniteQuery } from "@tanstack/react-query";
import { request, type Row } from "./api";
export function usePages<T = Row>(path: string, older = false) {
  const size = 25;
  const query = useInfiniteQuery({
    queryKey: [path, "pages"],
    enabled: !!path,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      request<T[]>(path + "?limit=" + size + "&offset=" + pageParam),
    getNextPageParam: (last, pages) =>
      last.length === size ? size * pages.length : undefined,
  });
  const pages = query.data?.pages;
  const data = older ? pages?.slice().reverse().flat() : pages?.flat();
  const more = query.hasNextPage ? (
    <button
      type="button"
      disabled={query.isFetchingNextPage}
      onClick={() => query.fetchNextPage()}
    >
      {query.isFetchingNextPage
        ? "Loading…"
        : older
          ? "Earlier messages"
          : "Load more"}
    </button>
  ) : query.isError ? (
    <button type="button" onClick={() => query.refetch()}>
      Retry loading
    </button>
  ) : null;
  return { data, more, isLoading: query.isLoading, error: query.error };
}
