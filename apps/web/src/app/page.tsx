"use client";

import { useCallback, useEffect, useState } from "react";

type Health = {
  status: string;
  service: string;
  version: string;
  stage: string;
};

type ApiState =
  | { kind: "loading" }
  | { kind: "online"; health: Health }
  | { kind: "offline" };

export default function Home() {
  const [apiState, setApiState] = useState<ApiState>({ kind: "loading" });

  const checkApi = useCallback(async () => {
    setApiState({ kind: "loading" });
    try {
      // Same-origin Next.js route proxies server-to-server to FastAPI; the browser
      // never calls a localhost/private API URL directly.
      const response = await fetch("/api/health", { cache: "no-store" });
      if (!response.ok) throw new Error("API unavailable");
      const health = (await response.json()) as Health;
      setApiState({ kind: "online", health });
    } catch {
      setApiState({ kind: "offline" });
    }
  }, []);

  useEffect(() => {
    void checkApi();
  }, [checkApi]);

  return (
    <main className="shell">
      <nav className="topbar" aria-label="Primary">
        <a className="brand" href="#top" aria-label="InvestMatch VDR home">
          <span className="brand-mark">IM</span>
          <span>InvestMatch <b>VDR</b></span>
        </a>
        <span className="top-note"><span className="pulse" /> DEVELOPMENT SCAFFOLD</span>
      </nav>

      <section className="hero" id="top">
        <div className="eyebrow"><span className="eyebrow-line" /> PRIVATE DEAL WORKSPACE</div>
        <h1>Due diligence,<br /><em>with control.</em></h1>
        <p className="intro">
          A secure workspace for approved deal materials. Document analysis is a separate,
          optional capability—not a substitute for data-room access controls.
        </p>
        <div className="hero-actions">
          <a className="button button-primary" href="#architecture">Explore the foundation <span aria-hidden="true">↘</span></a>
          <a className="button button-secondary" href="https://github.com/cskim31/VDR-Dev" target="_blank" rel="noreferrer">Project repository <span aria-hidden="true">↗</span></a>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-one" /><div className="orbit orbit-two" />
          <div className="art-core"><span>DD</span><small>ROOM</small></div>
          <div className="art-node node-a">01 <span>ACCESS</span></div>
          <div className="art-node node-b">02 <span>EVIDENCE</span></div>
          <div className="art-node node-c">03 <span>REVIEW</span></div>
        </div>
      </section>

      <section className="status-card" aria-live="polite">
        <div className="status-copy">
          <span className={`status-dot ${apiState.kind}`} />
          <div>
            <strong>API scaffold</strong>
            <p>
              {apiState.kind === "loading" && "Checking local development API…"}
              {apiState.kind === "offline" && "Not responding yet. Start the FastAPI service to connect."}
              {apiState.kind === "online" && `${apiState.health.service} · ${apiState.health.version} · ${apiState.health.stage}`}
            </p>
          </div>
        </div>
        <button className="refresh" type="button" onClick={() => void checkApi()} disabled={apiState.kind === "loading"}>
          {apiState.kind === "loading" ? "Checking…" : "Check again ↻"}
        </button>
      </section>

      <section className="principles" id="architecture">
        <div className="section-heading">
          <span className="section-index">01 / FOUNDATION</span>
          <h2>Two systems.<br /><em>One trust boundary.</em></h2>
          <p>The VDR controls who can access material. The analysis worker only processes explicitly authorized document versions.</p>
        </div>
        <div className="cards">
          <article className="info-card card-vdr">
            <span className="card-index">A — ACCESS LAYER</span>
            <div className="card-icon">⌂</div>
            <h3>Virtual data room</h3>
            <p>Company approval, room membership, private files, versions, revocation, Q&amp;A, and audit.</p>
            <div className="card-tags"><span>FastAPI</span><span>PostgreSQL*</span><span>Private storage*</span></div>
          </article>
          <article className="info-card card-analysis">
            <span className="card-index">B — OPTIONAL INTELLIGENCE</span>
            <div className="card-icon">⌁</div>
            <h3>Document analysis</h3>
            <p>Opt-in extraction, specialist review, evidence checks, and human-approved reports.</p>
            <div className="card-tags"><span>Python worker</span><span>Job-scoped input</span><span>Human review</span></div>
          </article>
        </div>
      </section>

      <section className="boundary">
        <span className="section-index">SECURITY RULE</span>
        <p>A match is not access.<br /><b>A report is not permission.</b></p>
        <span className="boundary-note">Every protected request must be authorized by the server.</span>
      </section>

      <footer>
        <span>INVESTMATCH · VDR-DEV</span>
        <span>* Provisional architecture assumptions · No real data · No VDR features implemented yet</span>
      </footer>
    </main>
  );
}
