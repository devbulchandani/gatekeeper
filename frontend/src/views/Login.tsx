import { useState } from "react";
import { DEMO } from "../demo";
import { hrefFor } from "../router";
import type { useSession } from "../session";

type Mode = "login" | "signup" | "key";

const PASSWORD_HINT = "At least 10 characters.";

export function Login({
  session,
  onDone,
}: {
  session: ReturnType<typeof useSession>;
  onDone: () => void;
}) {
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const finish = (result: { ok: true } | { error: string }) => {
    if ("error" in result) {
      setError(result.error);
      return false;
    }
    onDone();
    return true;
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") {
        finish(await session.signIn(email, password));
      } else if (mode === "signup") {
        if (password !== confirm) {
          setError("Passwords do not match.");
          return;
        }
        finish(await session.signUp(email, password, name));
      } else {
        finish(await session.signInWithKey(key));
      }
    } finally {
      setBusy(false);
    }
  };

  const input =
    "mt-1 w-full rounded-2xl border border-ink-600 bg-ink-700 px-4 py-2.5 text-sm text-paper outline-none transition focus:border-brand-sage";

  return (
    <div className="min-h-screen bg-brand-mint">
      <div className="mx-auto grid min-h-screen max-w-[1180px] items-center gap-8 px-6 py-10 lg:grid-cols-[1fr_470px]">
        <div className="hidden lg:block">
          <a href={hrefFor({ name: "landing" })} className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-gold text-sm font-bold text-white">GK</span>
            <span className="text-[13px] font-semibold tracking-[0.18em] text-paper">GATEKEEPER</span>
          </a>
          <h1 className="mt-8 max-w-md font-display text-[40px] leading-[1.08] text-brand-sage">
            Sign in to your evidence.
          </h1>
          <p className="mt-4 max-w-md text-sm leading-relaxed text-muted">
            Accounts use a password and an HttpOnly session cookie. API keys are separate credentials
            for the CLI and your scripts — create as many as you need, revoke any of them instantly.
          </p>
          <div className="mt-8 rounded-[28px] bg-brand-sage px-6 py-6 text-white shadow-sidebar">
            <div className="text-[10px] font-semibold uppercase tracking-micro text-white/50">How sessions work</div>
            <ul className="mt-3 space-y-2 text-xs text-white/80">
              <li>· Passwords are hashed with scrypt; the plaintext is never stored.</li>
              <li>· The session cookie is HttpOnly and SameSite=Lax — no token in JavaScript.</li>
              <li>· Changing your password signs out every other session.</li>
              <li>· API keys are shown once and stored only as SHA-256 hashes.</li>
            </ul>
          </div>
        </div>

        <div className="panel p-6 md:p-8">
          <div className="flex rounded-pill border border-ink-600 bg-ink-700 p-1 text-xs">
            {(
              [
                ["login", "Sign in"],
                ["signup", "Create account"],
                ["key", "API key"],
              ] as [Mode, string][]
            ).map(([value, label]) => (
              <button
                key={value}
                onClick={() => {
                  setMode(value);
                  setError("");
                }}
                className={`flex-1 rounded-pill px-3 py-2 transition ${
                  mode === value ? "bg-brand-sage font-semibold text-white" : "text-muted hover:text-paper"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <form onSubmit={submit} className="mt-6 space-y-4">
            {mode !== "key" ? (
              <>
                <div>
                  <label className="micro-label" htmlFor="email">
                    Email
                  </label>
                  <input
                    id="email"
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="you@example.com"
                    className={input}
                  />
                </div>
                {mode === "signup" ? (
                  <div>
                    <label className="micro-label" htmlFor="name">
                      Display name
                    </label>
                    <input
                      id="name"
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                      placeholder="Ada Lovelace"
                      className={input}
                    />
                  </div>
                ) : null}
                <div>
                  <label className="micro-label" htmlFor="password">
                    Password
                  </label>
                  <input
                    id="password"
                    type="password"
                    required
                    minLength={mode === "signup" ? 10 : 1}
                    autoComplete={mode === "signup" ? "new-password" : "current-password"}
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder={mode === "signup" ? PASSWORD_HINT : "••••••••••"}
                    className={input}
                  />
                </div>
                {mode === "signup" ? (
                  <div>
                    <label className="micro-label" htmlFor="confirm">
                      Confirm password
                    </label>
                    <input
                      id="confirm"
                      type="password"
                      required
                      minLength={10}
                      autoComplete="new-password"
                      value={confirm}
                      onChange={(event) => setConfirm(event.target.value)}
                      placeholder="Repeat the password"
                      className={input}
                    />
                  </div>
                ) : null}
              </>
            ) : (
              <div>
                <label className="micro-label" htmlFor="key">
                  API key
                </label>
                <input
                  id="key"
                  required
                  value={key}
                  onChange={(event) => setKey(event.target.value)}
                  placeholder="gk_…"
                  className={`${input} font-mono`}
                />
                <p className="mt-2 text-[11px] text-muted">
                  Use a key created in Settings. The browser stores it locally and sends it as a bearer
                  token.
                </p>
              </div>
            )}

            {error ? (
              <div className="rounded-2xl bg-signal-fail/10 px-3 py-2 text-xs text-signal-fail">{error}</div>
            ) : null}

            <button type="submit" disabled={busy} className="btn-gold w-full py-2.5 disabled:opacity-60">
              {busy
                ? "Working…"
                : mode === "login"
                  ? "Sign in"
                  : mode === "signup"
                    ? "Create account"
                    : "Continue with key"}
            </button>

            {mode === "login" ? (
              <div className="rounded-2xl border border-brand-gold/40 bg-brand-gold/10 px-4 py-3">
                <div className="micro-label text-[#9a7420]">Reviewing this prototype?</div>
                <p className="mt-1 text-[11px] leading-relaxed text-muted">
                  A reviewer account on the public demo opens the certified bundles — 9 accepted, 61
                  rejected, 9 campaigns. It has no operator rights.
                </p>
                <div className="mt-2 space-y-0.5 font-mono text-[11px] text-brand-sage">
                  <div>{DEMO.email}</div>
                  <div>{DEMO.password}</div>
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px]">
                  <button
                    type="button"
                    className="rounded-pill bg-brand-sage px-3 py-1.5 font-semibold text-white transition hover:bg-brand-sage/90"
                    onClick={() => {
                      setMode("login");
                      setError("");
                      setEmail(DEMO.email);
                      setPassword(DEMO.password);
                    }}
                  >
                    Fill these in
                  </button>
                  <a className="underline hover:text-paper" href={hrefFor({ name: "docs" })}>
                    What to look at first
                  </a>
                </div>
              </div>
            ) : null}

            <p className="text-center text-[11px] text-muted">
              {mode === "login" ? (
                <>
                  No account yet?{" "}
                  <button type="button" className="underline hover:text-paper" onClick={() => setMode("signup")}>
                    Create one
                  </button>
                </>
              ) : mode === "signup" ? (
                "Your owner namespace is derived from the email, e.g. ada."
              ) : (
                "Keys can be created from Settings after signing in."
              )}{" "}
              <a className="underline hover:text-paper" href={hrefFor({ name: "docs" })}>
                Read the docs
              </a>
            </p>
          </form>
        </div>
      </div>
    </div>
  );
}
