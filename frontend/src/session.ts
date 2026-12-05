import { useEffect, useState } from "react";
import { api } from "./api";
import { keyStore } from "./keyStore";
import type { Account, Me } from "./types";

interface AuthState {
  account: Account | null;
  counts: Record<string, number> | null;
  method: string;
  loading: boolean;
  error: string | null;
}

export const auth = {
  key: () => keyStore.get(),
  clearKey: () => keyStore.clear(),
};

export function useSession(): AuthState & {
  signIn: (email: string, password: string) => Promise<{ ok: true } | { error: string }>;
  signUp: (email: string, password: string, name: string) => Promise<{ ok: true } | { error: string }>;
  signInWithKey: (key: string) => Promise<{ ok: true } | { error: string }>;
  signOut: () => Promise<void>;
  refresh: () => void;
} {
  const [state, setState] = useState<AuthState>({
    account: null,
    counts: null,
    method: "",
    loading: true,
    error: null,
  });
  const [nonce, setNonce] = useState(0);

  const load = () => {
    api
      .me()
      .then((me: Me) =>
        setState({
          account: me.account,
          counts: me.counts,
          method: me.method ?? "session",
          loading: false,
          error: null,
        }),
      )
      .catch((error: { status?: number; message?: string }) => {
        if (error?.status === 401) keyStore.clear();
        setState((previous) => ({
          ...previous,
          account: null,
          counts: null,
          loading: false,
          error: error?.status === 401 ? null : (error?.message ?? "could not verify the session"),
        }));
      });
  };

  useEffect(load, [nonce]);

  useEffect(() => {
    const onUnauthorized = () => {
      keyStore.clear();
      setState({ account: null, counts: null, method: "", loading: false, error: null });
    };
    window.addEventListener("gk:unauthorized", onUnauthorized);
    return () => window.removeEventListener("gk:unauthorized", onUnauthorized);
  }, []);

  const adopt = (account: Account) => {
    api
      .me()
      .then((me) =>
        setState({ account, counts: me.counts, method: me.method ?? "session", loading: false, error: null }),
      )
      .catch(() =>
        setState({ account, counts: null, method: "session", loading: false, error: null }),
      );
  };

  return {
    ...state,
    signIn: async (email, password) => {
      keyStore.clear();
      try {
        const { account } = await api.login(email.trim(), password);
        adopt(account);
        return { ok: true };
      } catch (error) {
        return { error: (error as { message?: string })?.message ?? "sign-in failed" };
      }
    },
    signUp: async (email, password, name) => {
      keyStore.clear();
      try {
        const { account } = await api.signup(email.trim(), password, name.trim());
        adopt(account);
        return { ok: true };
      } catch (error) {
        return { error: (error as { message?: string })?.message ?? "sign-up failed" };
      }
    },
    signInWithKey: async (key) => {
      keyStore.set(key.trim());
      try {
        const me = await api.me();
        setState({
          account: me.account,
          counts: me.counts,
          method: me.method ?? "api_key",
          loading: false,
          error: null,
        });
        return { ok: true };
      } catch (error) {
        keyStore.clear();
        return { error: (error as { message?: string })?.message ?? "that key was not accepted" };
      }
    },
    signOut: async () => {
      try {
        await api.logout();
      } catch {
        /* the cookie may already be gone */
      }
      keyStore.clear();
      setState({ account: null, counts: null, method: "", loading: false, error: null });
    },
    refresh: () => setNonce((value) => value + 1),
  };
}
