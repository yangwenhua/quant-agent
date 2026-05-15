const API_BASE = "/api";

export interface StockResult {
  code: string;
  name: string;
  market: string;
  type: string;
  score: number;
}

export interface SearchResponse {
  results: StockResult[];
  total: number;
}

export async function searchStocks(q: string): Promise<StockResult[]> {
  const res = await fetch(`${API_BASE}/search?q=${encodeURIComponent(q)}`);
  const data: SearchResponse = await res.json();
  return data.results || [];
}

export interface ProgressEvent {
  phase: string;
  status: string;
  agent_name: string;
  agent_role: string;
  summary?: string;
  error?: string;
}

export async function startAnalysis(stockCode: string): Promise<{ task_id: string }> {
  const res = await fetch(`${API_BASE}/analyze?stock_code=${encodeURIComponent(stockCode)}`, {
    method: "POST",
  });
  return res.json();
}

export function createProgressStream(
  taskId: string,
  onEvent: (event: ProgressEvent) => void,
  onDone: () => void
): EventSource {
  const es = new EventSource(`${API_BASE}/analyze/${taskId}/stream`);
  es.onmessage = (e) => {
    const event: ProgressEvent = JSON.parse(e.data);
    onEvent(event);
    if (event.phase === "report_generation" && event.status === "completed") {
      es.close();
      onDone();
    }
    if (event.status === "error" && event.phase === "report_generation") {
      es.close();
      onDone();
    }
  };
  es.onerror = () => {
    es.close();
    onDone();
  };
  return es;
}

export async function getResult(taskId: string) {
  const res = await fetch(`${API_BASE}/analyze/${taskId}/result`);
  return res.json();
}
