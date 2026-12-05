import { useEffect, useState } from "react";
import { api } from "./api";
import { keyStore } from "./keyStore";
import type { Account, Me } from "./types";

interface AuthState {
  account: Account | null;
  counts: Record<string, number> | null;
  loading: boolean;
  error: string | null;
}

export const auth = {
  key: () => keyStore.get(),
  isAuthenticated: () => keyStore.has(),
  setKey: (key: string) => keyStore.set(key),
  clear: () => keyStore.clear(),
};

export function useSession(): AuthState & {
  signIn: (key: string) => Promise<boolean>;
  register: (email: string, name: string) => Promise<{ key: string } | { error: string }>;
  signOut: () => void;
  refresh: () => void;
  setKey: (key: string) => void;
} {
  const [state, setState] = useState<AuthState>({ account: null, counts: null, loading: true, error: null });
  const [nonce, setNonce] = useState(0);

  const load = () => {
    // Always ask the server: a demo instance may allow anonymous access, in which case /auth/me
    // resolves a guest account for the shared data instead of showing the login screen.
    api
      .me()
      .then((me: Me) => {
        setState({ account: me.account, counts: me.counts, loading: false, error: null });
      })
      .catch((error: { status?: number; message?: string }) => {
        if (error?.status === 401) auth.clear();
        setState({
          account: null,
          counts: null,
          loading: false,
          error: error?.message ?? "could not verify API key",
        });
      });
  };

  useEffect(load, [nonce]);

  return {
    ...state,
    signIn: async (key: string) => {
      auth.setKey(key.trim());
      try {
        const me = await api.me();
        setState({ account: me.account, counts: me.counts, loading: false, error: null });
        return true;
      } catch (error) {
        auth.clear();
        setState({
          account: null,
          counts: null,
          loading: false,
          error: (error as { message?: string })?.message ?? "invalid API key",
        });
        return false;
      }
    },
    register: async (email: string, name: string) => {
      try {
        const response = await api.register(email, name);
        return { key: response.api_key };
      } catch (error) {
        return { error: (error as { message?: string })?.message ?? "registration failed" };
      }
    },
    signOut: () => {
      auth.clear();
      setState({ account: null, counts: null, loading: false, error: null });
    },
    refresh: () => setNonce((value) => value + 1),
    setKey: (key: string) => {
      keyStore.set(key);
      setNonce((value) => value + 1);
    },
  };
}
