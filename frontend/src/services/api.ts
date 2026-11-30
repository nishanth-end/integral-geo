const DATA_BASE_URL = (import.meta.env.VITE_DATA_BASE_URL as string | undefined)?.replace(/\/$/, '') || '/data';

export class DataFetchError extends Error {
  readonly status?: number;
  readonly url: string;

  constructor(message: string, url: string, status?: number) {
    super(message);
    this.name = 'DataFetchError';
    this.url = url;
    this.status = status;
  }
}

export function getDataAssetUrl(relativePath: string): string {
  const clean = relativePath.replace(/^\/+/, '');
  return `${DATA_BASE_URL}/${clean}`;
}

export async function fetchJson<T>(relativePath: string, signal?: AbortSignal): Promise<T> {
  const url = getDataAssetUrl(relativePath);
  const response = await fetch(url, { signal });

  if (!response.ok) {
    throw new DataFetchError(
      `Failed to load ${relativePath} (HTTP ${response.status})`,
      url,
      response.status
    );
  }

  return (await response.json()) as T;
}
