"use client";

import { useEffect, useRef, useState } from "react";
import { text } from "@/lib/i18n";
import type { DetectResponse, HealthResponse, Language, Sample } from "@/lib/types";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

function classLabel(detection: DetectResponse["detections"][number], language: Language): string {
  return language === "pt" ? detection.label_pt : detection.class_name;
}

async function errorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
  } catch {
    return fallback;
  }
  return fallback;
}

export function Workbench() {
  const [language, setLanguage] = useState<Language>("pt");
  const [samples, setSamples] = useState<Sample[]>([]);
  const [sampleId, setSampleId] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [confidence, setConfidence] = useState(0.35);
  const [result, setResult] = useState<DetectResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const copy = text(language);
  const copyRef = useRef(copy);
  copyRef.current = copy;
  const selected = samples.find((sample) => sample.id === sampleId) ?? null;

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  useEffect(() => {
    let cancelled = false;
    fetch("/samples/manifest.json")
      .then((response) => response.json())
      .then((body: Sample[]) => {
        if (cancelled) return;
        setSamples(body);
        const first = body[0];
        if (!first) return;
        setSampleId(first.id);
        return fetch(`/samples/${first.file}`)
          .then((image) => image.blob())
          .then((blob) => {
            if (cancelled) return;
            setFile(new File([blob], first.file, { type: blob.type || "image/jpeg" }));
          });
      })
      .catch(() => {
        if (!cancelled) setError(copyRef.current.readFail);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API}/health`)
      .then((response) => response.json())
      .then((body: HealthResponse) => {
        if (!cancelled) setHealth(body);
      })
      .catch(() => {
        if (!cancelled) setHealth(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!file) {
      setPreview(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  useEffect(() => {
    if (!file) return;
    const controller = new AbortController();
    const handle = window.setTimeout(() => {
      const body = new FormData();
      body.append("file", file);
      body.append("confidence", confidence.toFixed(2));
      setLoading(true);
      setError(null);
      fetch(`${API}/detect`, { method: "POST", body, signal: controller.signal })
        .then(async (response) => {
          if (!response.ok) {
            throw new Error(await errorMessage(response, copy.readFail));
          }
          return response.json() as Promise<DetectResponse>;
        })
        .then((payload) => {
          setResult(payload);
        })
        .catch((reason: unknown) => {
          if (reason instanceof DOMException && reason.name === "AbortError") return;
          const current = copyRef.current;
          if (reason instanceof Error && reason.message) {
            setError(reason.name === "TypeError" ? current.network : reason.message);
            return;
          }
          setError(current.network);
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoading(false);
        });
    }, 280);
    return () => {
      controller.abort();
      window.clearTimeout(handle);
    };
  }, [file, confidence]);

  async function chooseSample(sample: Sample) {
    setSampleId(sample.id);
    setError(null);
    const response = await fetch(`/samples/${sample.file}`);
    const blob = await response.blob();
    setFile(new File([blob], sample.file, { type: blob.type || "image/jpeg" }));
  }

  function onFiles(list: FileList | null) {
    const next = list?.[0];
    if (!next) return;
    setSampleId(null);
    setError(null);
    setFile(next);
  }

  const shown = result?.annotated_image ?? preview;
  const countLabel =
    result && result.count === 1 ? `1 ${copy.detection}` : `${result?.count ?? 0} ${copy.detections}`;

  return (
    <div className="min-h-screen">
      <div className="h-1 bg-amber" />
      <header className="mx-auto flex max-w-6xl flex-wrap items-end justify-between gap-4 px-5 pb-2 pt-6">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-amber">{copy.kicker}</p>
          <h1 className="mt-1 text-4xl leading-none text-ink">{copy.title}</h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-mute">{copy.lede}</p>
        </div>
        <div className="text-right">
          <p className="font-serif text-lg text-ink">{copy.author}</p>
          <p className="text-xs text-mute">{copy.role}</p>
          <div className="mt-3 inline-flex overflow-hidden rounded-full border border-line">
            {(["pt", "en"] as const).map((code) => (
              <button
                key={code}
                type="button"
                data-testid={`lang-${code}`}
                aria-pressed={language === code}
                onClick={() => setLanguage(code)}
                className={`px-3 py-1 font-mono text-xs uppercase ${
                  language === code ? "bg-amber text-paper" : "bg-transparent text-mute"
                }`}
              >
                {code}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl gap-5 px-5 py-6 lg:grid-cols-[320px_minmax(0,1fr)]">
        <section className="rounded-2xl border border-line bg-panel p-4 shadow-frame">
          <h2 className="text-xl text-ink">{copy.source}</h2>
          <label
            className="mt-3 flex min-h-20 cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-line bg-panel2 px-4 py-4 text-center"
            onDragOver={(event) => event.preventDefault()}
            onDrop={(event) => {
              event.preventDefault();
              onFiles(event.dataTransfer.files);
            }}
          >
            <span className="text-sm text-ink">{copy.drop}</span>
            <span className="mt-1 text-xs text-mute">{copy.dropHint}</span>
            <input
              data-testid="file-input"
              className="sr-only"
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={(event) => onFiles(event.target.files)}
            />
          </label>

          <h3 className="mt-5 font-sans text-xs font-semibold uppercase tracking-[0.16em] text-mute">
            {copy.samples}
          </h3>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {samples.map((sample) => (
              <button
                key={sample.id}
                type="button"
                data-testid={`sample-${sample.id}`}
                onClick={() => void chooseSample(sample)}
                className={`overflow-hidden rounded-lg border text-left ${
                  sample.id === sampleId ? "border-amber" : "border-line"
                }`}
              >
                <img src={`/samples/${sample.file}`} alt={sample.title[language]} className="h-14 w-full object-cover" />
                <span className="block px-2 py-1 text-[11px] text-ink">{sample.title[language]}</span>
              </button>
            ))}
          </div>
          {selected && (
            <p className="mt-2 text-[11px] leading-relaxed text-mute">
              {selected.source ? (
                <a className="underline decoration-line underline-offset-2" href={selected.source}>
                  {selected.credit[language]}
                </a>
              ) : (
                selected.credit[language]
              )}
            </p>
          )}

          <label className="mt-5 block" htmlFor="confidence">
            <span className="flex items-baseline justify-between text-sm text-ink">
              {copy.confidence}
              <span data-testid="confidence-value" className="font-mono text-amber">
                {confidence.toFixed(2)}
              </span>
            </span>
            <input
              id="confidence"
              data-testid="confidence"
              type="range"
              min={0.05}
              max={0.9}
              step={0.05}
              value={confidence}
              onChange={(event) => setConfidence(Number(event.target.value))}
            />
          </label>

          <p className="mt-4 font-mono text-[11px] leading-relaxed text-mute">
            {health
              ? `${health.detector} · ${health.model} · ${health.device}`
              : copy.apiOffline}
            {" · "}
            <a className="underline decoration-line underline-offset-2" href={`${API}/docs`}>
              {copy.docs}
            </a>
          </p>
        </section>

        <section className="rounded-2xl border border-line bg-panel p-4 shadow-frame">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <h2 className="text-xl text-ink">{copy.result}</h2>
            <div className="flex flex-wrap gap-2 font-mono text-[11px]">
              <span data-testid="engine" className="rounded-full border border-line px-2 py-1 text-amber">
                {result ? (result.engine === "yolo" ? copy.engineYolo : copy.engineFallback) : "—"}
                {result ? ` · ${result.model}` : ""}
              </span>
              <span data-testid="inference-time" className="rounded-full border border-line px-2 py-1 text-ink">
                {copy.inference} {result ? `${result.inference_ms.toFixed(1)} ms` : "—"}
              </span>
              <span data-testid="detection-count" className="rounded-full border border-line px-2 py-1 text-moss">
                {result ? countLabel : "—"}
              </span>
            </div>
          </div>

          {error && (
            <p role="alert" className="mt-3 rounded-lg border border-amber/50 bg-panel2 px-3 py-2 text-sm text-ink">
              {error}
            </p>
          )}
          {result?.notice && (
            <p className="mt-3 rounded-lg border border-line bg-panel2 px-3 py-2 text-sm text-mute">{result.notice}</p>
          )}

          <div className="mt-3 flex h-[300px] items-center justify-center overflow-hidden rounded-xl border border-line bg-paper">
            {shown ? (
              <img
                data-testid="annotated-image"
                src={shown}
                alt={copy.result}
                className={`max-h-full max-w-full object-contain ${loading ? "opacity-60" : ""}`}
              />
            ) : (
              <p className="px-6 text-center text-sm text-mute">{copy.waiting}</p>
            )}
          </div>
          {loading && <p className="mt-2 font-mono text-xs text-amber">{copy.running}</p>}

          <div className="mt-4 max-h-64 overflow-auto rounded-xl border border-line">
            <table data-testid="detection-table" className="w-full border-collapse text-left text-sm">
              <thead className="sticky top-0 bg-panel2 text-[11px] uppercase tracking-wide text-mute">
                <tr>
                  <th className="px-3 py-2 font-medium">{copy.tableClass}</th>
                  <th className="px-3 py-2 font-medium">{copy.tableScore}</th>
                  <th className="px-3 py-2 font-medium">{copy.tableBox}</th>
                </tr>
              </thead>
              <tbody>
                {result && result.detections.length === 0 && (
                  <tr>
                    <td colSpan={3} className="px-3 py-3 text-mute">
                      {copy.none}
                    </td>
                  </tr>
                )}
                {result?.detections.map((detection, index) => (
                  <tr key={`${detection.class_id}-${index}`} className="border-t border-line">
                    <td className="px-3 py-2 text-ink">{classLabel(detection, language)}</td>
                    <td className="px-3 py-2">
                      <span className="font-mono text-xs text-amber">{detection.score.toFixed(2)}</span>
                      <span className="ml-2 inline-block h-1.5 w-16 overflow-hidden rounded-full bg-paper align-middle">
                        <span
                          className="block h-full bg-amber"
                          style={{ width: `${Math.round(detection.score * 100)}%` }}
                        />
                      </span>
                    </td>
                    <td className="px-3 py-2 font-mono text-xs text-mute">
                      {detection.box.x1}, {detection.box.y1}, {detection.box.x2}, {detection.box.y2}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}
