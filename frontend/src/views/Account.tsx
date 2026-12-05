import { useEffect, useState } from "react";
import { api } from "../api";
import type { Account as AccountType, ApiKeyRecord } from "../types";
import { hrefFor } from "../router";
import { PageHeader } from "../components/Shell";
import { ErrorBanner, Panel, StatusChip } from "../components/Ui";

export function AccountPage({
  account,
  method,
  onSessionChanged,
}: {
  account: AccountType;
  method: string;
  onSessionChanged: () => void;
}) {
  const [keys, setKeys] = useState<ApiKeyRecord[]>([]);
  const [keysError, setKeysError] = useState<string | null>(null);
  const [newLabel, setNewLabel] = useState("cli");
  const [issuedKey, setIssuedKey] = useState("");
  const [copied, setCopied] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordState, setPasswordState] = useState<{ kind: "idle" | "ok" | "error"; text: string }>({
    kind: "idle",
    text: "",
  });
  const [busy, setBusy] = useState(false);

  const loadKeys = () => {
    api
      .listKeys()
      .then(setKeys)
      .catch((error: { message?: string }) => setKeysError(error?.message ?? "could not load keys"));
  };

  useEffect(loadKeys, []);

  const createKey = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setKeysError(null);
    try {
      const { api_key } = await api.createKey(newLabel.trim() || "cli");
      setIssuedKey(api_key);
      setCopied(false);
      loadKeys();
    } catch (error) {
      setKeysError((error as { message?: string })?.message ?? "could not create key");
    } finally {
      setBusy(false);
    }
  };

  const revoke = async (id: string) => {
    try {
      await api.revokeKey(id);
      loadKeys();
    } catch (error) {
      setKeysError((error as { message?: string })?.message ?? "could not revoke key");
    }
  };

  const changePassword = async (event: React.FormEvent) => {
    event.preventDefault();
    setPasswordState({ kind: "idle", text: "" });
    if (newPassword !== confirmPassword) {
      setPasswordState({ kind: "error", text: "The new passwords do not match." });
      return;
    }
    if (newPassword.length < 10) {
      setPasswordState({ kind: "error", text: "Use at least 10 characters." });
      return;
    }
    setBusy(true);
    try {
      await api.changePassword(newPassword, account.has_password ? currentPassword : undefined);
      setPasswordState({ kind: "ok", text: "Password updated. Other sessions were signed out." });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      onSessionChanged();
    } catch (error) {
      setPasswordState({
        kind: "error",
        text: (error as { message?: string })?.message ?? "could not change the password",
      });
    } finally {
      setBusy(false);
    }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(issuedKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setKeysError("copy failed — select the key manually");
    }
  };

  const input =
    "mt-1 w-full rounded-2xl border border-ink-600 bg-ink-700 px-4 py-2.5 text-sm text-paper outline-none transition focus:border-brand-sage";

  return (
    <div className="space-y-5">
      <PageHeader
        kicker="Workspace"
        title="Account & security"
        description="Your profile, password and API keys. Keys are separate from your password and can be revoked individually."
        actions={
          <a href={hrefFor({ name: "docs" })} className="btn-ghost text-xs">
            Read the docs
          </a>
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel kicker="Profile" title={account.name || account.email}>
          <div className="flex items-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-brand-sage text-xl font-semibold text-white">
              {(account.name || account.email).slice(0, 2).toUpperCase()}
            </div>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-paper">{account.email}</div>
              <div className="mt-1 flex flex-wrap items-center gap-2">
                <StatusChip status="ok" label={account.owner} />
                <span className="text-[10px] uppercase tracking-micro text-muted">{method}</span>
                {account.is_admin ? <StatusChip status="inconclusive" label="operator" /> : null}
              </div>
            </div>
          </div>
          <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
            <div>
              <dt className="micro-label">Member since</dt>
              <dd className="num mt-1 text-paper">{account.created_at.slice(0, 10)}</dd>
            </div>
            <div>
              <dt className="micro-label">API keys</dt>
              <dd className="num mt-1 text-paper">{keys.length}</dd>
            </div>
          </dl>
          <p className="mt-4 text-[11px] leading-relaxed text-muted">
            Data for this account lives in <span className="font-mono">datasets/users/{account.owner}/</span>.
            The shared example bundles under the <span className="font-mono">demo</span> owner are read-only
            examples.
          </p>
        </Panel>

        <Panel kicker="Password" title={account.has_password ? "Change your password" : "Set a password"}>
          {account.is_admin ? (
            <p className="text-xs text-muted">
              This is the operator account from <span className="font-mono">GATEKEEPER_ADMIN_KEY</span>; its
              credentials come from the environment.
            </p>
          ) : (
            <form onSubmit={changePassword} className="space-y-3">
              {account.has_password ? (
                <div>
                  <label className="micro-label" htmlFor="current">
                    Current password
                  </label>
                  <input
                    id="current"
                    type="password"
                    required
                    autoComplete="current-password"
                    value={currentPassword}
                    onChange={(event) => setCurrentPassword(event.target.value)}
                    className={input}
                  />
                </div>
              ) : (
                <p className="rounded-2xl bg-brand-gold/10 px-3 py-2 text-[11px] text-[#8a6720]">
                  This account was created before password login. Set one now — your API key or session
                  already proves ownership.
                </p>
              )}
              <div>
                <label className="micro-label" htmlFor="new">
                  New password
                </label>
                <input
                  id="new"
                  type="password"
                  required
                  minLength={10}
                  autoComplete="new-password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  placeholder="At least 10 characters"
                  className={input}
                />
              </div>
              <div>
                <label className="micro-label" htmlFor="confirm-new">
                  Confirm new password
                </label>
                <input
                  id="confirm-new"
                  type="password"
                  required
                  minLength={10}
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  className={input}
                />
              </div>
              {passwordState.text ? (
                <div
                  className={`rounded-2xl px-3 py-2 text-[11px] ${
                    passwordState.kind === "ok"
                      ? "bg-signal-pass/10 text-signal-pass"
                      : "bg-signal-fail/10 text-signal-fail"
                  }`}
                >
                  {passwordState.text}
                </div>
              ) : null}
              <button type="submit" disabled={busy} className="btn-gold w-full py-2.5 disabled:opacity-60">
                {busy ? "Saving…" : account.has_password ? "Update password" : "Set password"}
              </button>
              <p className="text-[10px] text-muted">
                Changing the password revokes every other session; the current one stays valid.
              </p>
            </form>
          )}
        </Panel>
      </div>

      <Panel
        kicker="Credentials"
        title="API keys"
        right={<span className="micro-label">{keys.length} active</span>}
      >
        {keysError ? <ErrorBanner error={{ message: keysError }} /> : null}

        {issuedKey ? (
          <div className="mb-4 rounded-2xl border border-brand-gold/40 bg-brand-gold/10 px-4 py-3">
            <div className="micro-label text-[#8a6720]">New key — shown once</div>
            <div className="mt-2 break-all rounded-xl bg-ink-800 px-3 py-2 font-mono text-[11px] text-paper">
              {issuedKey}
            </div>
            <div className="mt-2 flex gap-2">
              <button onClick={copy} className="btn-ghost py-1.5 text-xs">
                {copied ? "Copied" : "Copy"}
              </button>
              <button onClick={() => setIssuedKey("")} className="btn-ghost py-1.5 text-xs">
                Done
              </button>
            </div>
          </div>
        ) : null}

        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] border-collapse text-left">
            <thead>
              <tr className="border-b border-ink-600">
                {["Label", "Prefix", "Created", ""].map((label) => (
                  <th key={label} className="micro-label px-2 py-2 font-normal">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {keys.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-2 py-3 text-xs text-muted">
                    No API keys yet. Create one for the CLI or a script.
                  </td>
                </tr>
              ) : null}
              {keys.map((record) => (
                <tr key={record.id} className="border-b border-ink-700">
                  <td className="px-2 py-2 text-xs text-paper">{record.label}</td>
                  <td className="num px-2 py-2 text-[11px] text-muted">{record.prefix}…</td>
                  <td className="num px-2 py-2 text-[11px] text-muted">{record.created_at.slice(0, 10)}</td>
                  <td className="px-2 py-2 text-right">
                    <button
                      onClick={() => revoke(record.id)}
                      className="rounded-pill border border-signal-fail/30 px-2.5 py-1 text-[10px] text-signal-fail hover:bg-signal-fail/10"
                    >
                      Revoke
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={createKey} className="mt-4 flex flex-wrap items-end gap-2">
          <div className="min-w-[180px] flex-1">
            <label className="micro-label" htmlFor="label">
              New key label
            </label>
            <input
              id="label"
              value={newLabel}
              onChange={(event) => setNewLabel(event.target.value)}
              placeholder="laptop"
              className={input}
            />
          </div>
          <button type="submit" disabled={busy} className="btn-gold py-2.5 disabled:opacity-60">
            Create key
          </button>
        </form>
        <p className="mt-2 text-[10px] text-muted">
          Keys authenticate as you (no password needed). Use <span className="font-mono">--owner {account.owner}</span>{" "}
          on the CLI when you operate this workspace locally.
        </p>
      </Panel>
    </div>
  );
}
