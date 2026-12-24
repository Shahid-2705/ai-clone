import { QueryClient, useQuery } from "@tanstack/react-query";
export const qc = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});
export const prefix = "/api/v1/";
export async function request<T = Row>(
  path: string,
  method = "GET",
  data?: unknown,
  signal?: AbortSignal,
) {
  const file = data instanceof FormData;
  const r = await fetch(prefix + path, {
    method,
    headers: file ? {} : { "Content-Type": "application/json" },
    body: file ? data : JSON.stringify(data),
    signal,
  });
  if (!r.ok) {
    if (r.status === 401 && !path.startsWith("auth/")) location.reload();
    throw Error(
      (await r.json().catch(() => null))?.detail || "Local API unavailable",
    );
  }
  return (await r.json()) as T;
}
export function read<T>(path: string, interval?: number) {
  return useQuery<T>({
    queryKey: [path],
    queryFn: () => request<T>(path),
    enabled: !!path,
    refetchInterval: interval,
  });
}
export function refresh() {
  return qc.invalidateQueries();
}
export type Config = {
  model: string;
  context: number;
  output: number;
  temperature: number;
  importance: number;
  recency: number;
  chunk: number;
  overlap: number;
};
export type Policy = {
  objective: string;
  responsibilities: string;
  style: string;
  format: string;
  risk: string;
  constraints: string;
  criteria: string;
  knowledge: boolean;
  memory: boolean;
  decisions: boolean;
};
export type Source = {
  name: string;
  id: string;
  page?: number;
  text?: string;
  version?: number;
};
export type Row = {
  id: string;
  name: string;
  created: number;
  title: string;
  access: string;
  current: boolean;
  config: Policy;
  profile: Record<string, string>;
  text: string;
  kind: string;
  status: string;
  importance: number;
  confidence: number;
  source: string;
  speaker: string;
  sources: Source[];
  role: string;
  rating: string;
  correction: string;
  pages: string[];
  version: number;
  outcome: string;
};
export type Twin = Omit<Row, "config"> & {
  config: Config;
  provenance?: Record<
    string,
    {
      source: string;
      classification: string;
      confidence: number;
      created: number;
      updated: number;
      evidence?: string;
    }
  >;
};
export type System = {
  cooldown: number;
  cpu: number;
  ram: number;
  gpu?: number;
  used: number;
  total: number;
  temp: number;
  models: string[];
  loaded: { name: string; size: number; vram: number }[];
  busy: boolean;
};
export type Stats = {
  preflight?: number;
  estimated_input?: number;
  context?: number;
  input: number;
  output: number;
  model: string;
  first: number;
  seconds: number;
  tps: number;
  chunks: number;
  hits: number;
  misses: number;
  retrieval: number;
  load: number;
};
export type Props = {
  t: Twin;
  org: string;
  base: string;
  roles: Row[];
  sys?: System;
  select: (s: string) => void;
  go: (s: string) => void;
  act: (f: () => Promise<unknown>, msg?: string) => Promise<void>;
  notify: (s: string) => void;
};
export function date(time: number) {
  return new Date(time * 1000).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
export const del = (p: Props, key: string) => {
  if (confirm("Permanently delete this item?"))
    void p.act(() => request(p.base + key, "DELETE"), "Deleted");
};
