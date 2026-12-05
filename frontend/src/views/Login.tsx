import { useState } from "react";
import { hrefFor } from "../router";
import type { useSession } from "../session";

type Mode = "create" | "key";

export function Login({
  session,
  onDone,
}: {
  session: ReturnType<typeof useSession>;
  onDone: () => void;
}) {
  const [mode, setMode] = useState<Mode>("create");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [key, setKey] = useState("");
  const [issuedKey, setIssuedKey] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  const submitCreate = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    const result = await session.register(email.trim(), name.trim());
    setBusy(false);
    if ("error" in result) {
      setError(result.error);
      return;
    }
    setIssuedKey(result.key);
    const ok = await session.signIn(result.key);
    if (!ok) setError("account created, but the key could not be verified");
  };

  const submitKey = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    const ok = await session.signIn(key);
    setBusy(false);
    if (ok) onDone();
    else setError("That key was not accepted.");
  };

  const copyKey = async () => {
    try {
      await navigator.clipboard.writeText(issuedKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("copy failed — select the key manually");
    }
  };

  return (
    <div className="min-h-screen bg-brand-mint">
      <div className="mx-auto grid min-h-screen max-w-[1180px] items-center gap-8 px-6 py-10 lg:grid-cols-[1fr_460px]">
        <div className="hidden lg:block">
          <a href={hrefFor({ name: "landing" })} className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-gold text-sm font-bold text-white">
              GK
            </span>
            <span className="text-[13px] font-semibold tracking-[0.18em] text-paper">GATEKEEPER</span>
          </a>
          <h1 className="mt-8 max-w-md font-display text-[40px] leading-[1.08] text-brand-sage">
            Your workspace, your evidence.
          </h1>
          <p className="mt-4 max-w-md text-sm leading-relaxed text-muted">
            Every account gets its own namespace: tasks, audits, evaluations and campaigns are stored
            under your owner directory and served only to your API key.
          </p>
          <div className="mt-8 rounded-[28px] bg-brand-sage px-6 py-6 text-white shadow-sidebar">
            <div className="text-[10px] font-semibold uppercase tracking-micro text-white/50">Why a key</div>
            <ul className="mt-3 space-y-2 text-xs text-white/80">
              <li>· Keys are stored as SHA-256 hashes — the plaintext is shown once.</li>
              <li>· Rotating a key invalidates the previous one immediately.</li>
              <li>· The dashboard sends it as a bearer token; no cookies, no sessions.</li>
            </ul>
          </div>
        </div>

        <div className="panel p-6 md:p-8">
          <div className="flex rounded-pill border border-ink-600 bg-ink-700 p-1 text-xs">
            {(
              [
                ["create", "Create account"],
                ["key", "I have a key"],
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

          {issuedKey ? (
            <div className="mt-6">
              <div className="rounded-2xl border border-brand-gold/40 bg-brand-gold/10 px-4 py-3">
                <div className="micro-label text-[#9a7420]">Your API key — shown once</div>
                <div className="mt-2 break-all rounded-xl bg-ink-800 px-3 py-2 font-mono text-[11px] text-paper">
                  {issuedKey}
                </div>
                <button onClick={copyKey} className="btn-ghost mt-3 w-full py-2 text-xs">
                  {copied ? "Copied" : "Copy key"}
                </button>
              </div>
              <p className="mt-3 text-[11px] leading-relaxed text-muted">
                Store it somewhere safe. The dashboard already signed in with it; if you lose it, sign in
                with the old key and use “Rotate key” in the sidebar.
              </p>
              <button onClick={onDone} className="btn-gold mt-4 w-full py-2.5">
                Enter dashboard
              </button>
            </div>
          ) : mode === "create" ? (
            <form onSubmit={submitCreate} className="mt-6 space-y-4">
              <div>
                <label className="micro-label" htmlFor="email">
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="mt-1 w-full rounded-2xl border border-ink-600 bg-ink-700 px-4 py-2.5 text-sm text-paper outline-none transition focus:border-brand-sage"
                />
              </div>
              <div>
                <label className="micro-label" htmlFor="name">
                  Display name
                </label>
                <input
                  id="name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Ada Lovelace"
                  className="mt-1 w-full rounded-2xl border border-ink-600 bg-ink-700 px-4 py-2.5 text-sm text-paper outline-none transition focus:border-brand-sage"
                />
              </div>
              {error ? <div className="rounded-2xl bg-signal-fail/10 px-3 py-2 text-xs text-signal-fail">{error}</div> : null}
              <button type="submit" disabled={busy} className="btn-gold w-full py-2.5 disabled:opacity-60">
                {busy ? "Creating…" : "Create account"}
              </button>
              <p className="text-center text-[11px] text-muted">
                Your owner namespace is derived from the email, e.g. <span className="font-mono">ada</span>.{" "}
                <a className="underline hover:text-paper" href={hrefFor({ name: "docs" })}>
                  Read the docs
                </a>
              </p>
            </form>
          ) : (
            <form onSubmit={submitKey} className="mt-6 space-y-4">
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
                  className="mt-1 w-full rounded-2xl border border-ink-600 bg-ink-700 px-4 py-2.5 font-mono text-sm text-paper outline-none transition focus:border-brand-sage"
                />
              </div>
              {error ? <div className="rounded-2xl bg-signal-fail/10 px-3 py-2 text-xs text-signal-fail">{error}</div> : null}
              <button type="submit" disabled={busy} className="btn-gold w-full py-2.5 disabled:opacity-60">
                {busy ? "Checking…" : "Open dashboard"}
              </button>
              <a className="block text-center text-[11px] text-muted underline hover:text-paper" href={hrefFor({ name: "docs" })}>
                Read the docs
              </a>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
