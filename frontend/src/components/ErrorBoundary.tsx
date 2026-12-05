import { Component, type ErrorInfo, type ReactNode } from "react";

interface State {
  error: Error | null;
  info: string;
}

/**
 * Render failures must never present as a blank page: show the error, the component stack and a
 * recovery path (reload, or clear the stored key if the session looks broken).
 */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null, info: "" };

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    this.setState({ info: info.componentStack ?? "" });
    // eslint-disable-next-line no-console
    console.error("Gatekeeper render error:", error, info.componentStack);
  }

  private reset = () => this.setState({ error: null, info: "" });

  private clearSession = () => {
    try {
      window.localStorage.removeItem("gatekeeper.apiKey");
    } catch {
      /* ignore */
    }
    window.location.hash = "#/login";
    window.location.reload();
  };

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="min-h-screen bg-brand-mint px-6 py-16">
        <div className="mx-auto max-w-2xl rounded-card border border-ink-600 bg-ink-800 p-6 shadow-card">
          <div className="micro-label text-signal-fail">Render error</div>
          <h1 className="mt-1 font-display text-2xl text-paper">This view could not be rendered.</h1>
          <p className="mt-2 text-xs leading-relaxed text-muted">
            The error below was caught before it could blank the page. Your stored data is untouched.
          </p>
          <pre className="mt-4 overflow-auto rounded-2xl bg-brand-sage p-3 font-mono text-[11px] leading-relaxed text-white/90">
            {this.state.error.message}
            {this.state.info ? `\n${this.state.info.slice(0, 1200)}` : ""}
          </pre>
          <div className="mt-4 flex flex-wrap gap-2">
            <button onClick={() => window.location.reload()} className="btn-gold">
              Reload page
            </button>
            <button onClick={this.reset} className="btn-ghost">
              Try again
            </button>
            <button onClick={this.clearSession} className="btn-ghost">
              Sign in again
            </button>
            <a href="#/docs" className="btn-ghost">
              Open docs
            </a>
          </div>
        </div>
      </div>
    );
  }
}
