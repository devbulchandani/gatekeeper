const KEY_STORAGE = "gatekeeper.apiKey";

let storedKey = "";
try {
  storedKey = window.localStorage.getItem(KEY_STORAGE) ?? "";
} catch {
  storedKey = "";
}

export const keyStore = {
  get(): string {
    return storedKey;
  },
  has(): boolean {
    return Boolean(storedKey);
  },
  set(key: string): void {
    storedKey = key;
    try {
      window.localStorage.setItem(KEY_STORAGE, key);
    } catch {
      /* private mode: keep in memory */
    }
  },
  clear(): void {
    storedKey = "";
    try {
      window.localStorage.removeItem(KEY_STORAGE);
    } catch {
      /* ignore */
    }
  },
};
