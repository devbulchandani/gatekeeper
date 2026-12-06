import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, api } from "./api";
import type { JobSnapshot, JobSubmitted } from "./types";

interface AsyncState<T> {
  data: T | null;
  error: { status?: number; message: string } | null;
  loading: boolean;
}

export function useAsync<T>(loader: () => Promise<T>, deps: unknown[]): AsyncState<T> & { reload: () => void } {
  const [state, setState] = useState<AsyncState<T>>({ data: null, error: null, loading: true });
  const [nonce, setNonce] = useState(0);

  const run = useCallback(() => {
    let cancelled = false;
    setState((prev) => ({ ...prev, loading: true, error: null }));
    loader()
      .then((data) => {
        if (!cancelled) setState({ data, error: null, loading: false });
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        if (error instanceof ApiError) {
          setState({ data: null, error: { status: error.status, message: error.message }, loading: false });
        } else {
          setState({ data: null, error: { message: String(error) }, loading: false });
        }
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, nonce]);

  useEffect(run, [run]);

  return { ...state, reload: () => setNonce((n) => n + 1) };
}

const POLL_INTERVAL_MS = 1200;

export interface JobState {
  job: JobSnapshot | null;
  error: string | null;
  running: boolean;
  start: (submit: () => Promise<JobSubmitted>) => Promise<void>;
  reset: () => void;
}

function pendingSnapshot(submitted: JobSubmitted): JobSnapshot {
  return {
    job_id: submitted.job_id,
    kind: submitted.kind,
    owner: "",
    status: submitted.status,
    stage: "queued",
    created_at: "",
    started_at: null,
    finished_at: null,
    elapsed_s: 0,
    result: null,
    error: null,
    log_tail: "",
  };
}

/**
 * Submit work, then poll its job until it is terminal.
 *
 * The registry is single-worker, so a queued job may wait behind another run. Failures surface
 * verbatim: the job's `error` and `log_tail` are what the pipeline actually raised.
 */
export function useJob(onFinished?: (job: JobSnapshot) => void): JobState {
  const [job, setJob] = useState<JobSnapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const finishedRef = useRef(onFinished);
  finishedRef.current = onFinished;

  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    let timer: number | undefined;

    const tick = async () => {
      try {
        const snapshot = await api.job(jobId);
        if (cancelled) return;
        setJob(snapshot);
        if (snapshot.status === "succeeded" || snapshot.status === "failed") {
          finishedRef.current?.(snapshot);
          return;
        }
      } catch (caught) {
        if (!cancelled) setError(caught instanceof Error ? caught.message : String(caught));
        return;
      }
      if (!cancelled) timer = window.setTimeout(tick, POLL_INTERVAL_MS);
    };

    void tick();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [jobId]);

  const start = async (submit: () => Promise<JobSubmitted>) => {
    setError(null);
    setJob(null);
    setJobId(null);
    try {
      const submitted = await submit();
      setJob(pendingSnapshot(submitted));
      setJobId(submitted.job_id);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : String(caught));
    }
  };

  const reset = () => {
    setError(null);
    setJob(null);
    setJobId(null);
  };

  return {
    job,
    error,
    running: Boolean(jobId) && (job === null || job.status === "queued" || job.status === "running"),
    start,
    reset,
  };
}
