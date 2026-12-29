import type { ReactNode } from "react";
import { Link, NavLink, useParams } from "react-router-dom";

export interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const { collectionId } = useParams<{ collectionId?: string }>();

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <header className="topbar">
        <Link className="topbar-brand" to="/">
          <span className="brand-mark" aria-hidden="true">
            AV
          </span>
          <span>
            AdaptiveVision
            <span className="topbar-subtitle"> · Visual Retrieval &amp; Review</span>
          </span>
        </Link>

        <nav className="topbar-nav" aria-label="Primary navigation">
          <NavLink end to="/">
            Collections
          </NavLink>
          {collectionId ? (
            <>
              <NavLink end to={`/collections/${encodeURIComponent(collectionId)}`}>
                Overview
              </NavLink>
              <NavLink to={`/collections/${encodeURIComponent(collectionId)}/upload`}>
                Upload
              </NavLink>
              <NavLink to={`/collections/${encodeURIComponent(collectionId)}/search`}>
                Search
              </NavLink>
              <NavLink to={`/collections/${encodeURIComponent(collectionId)}/compare`}>
                Compare
              </NavLink>
              <NavLink to={`/collections/${encodeURIComponent(collectionId)}/history`}>
                History
              </NavLink>
              <NavLink to={`/collections/${encodeURIComponent(collectionId)}/export`}>
                Export
              </NavLink>
            </>
          ) : null}
        </nav>

        <span className="topbar-pill" title="Local single-user loopback mode; no authentication in V4">
          127.0.0.1 · Local MVP
        </span>
      </header>

      <main id="main-content" className="main-container">
        {children}
      </main>

      <footer className="footer-bar">
        <span>
          Human-in-the-loop candidate retrieval &amp; review. Retrieval scores are
          non-calibrated signals — never automatic physical-unit identity verdicts.
        </span>
        <span className="mono">VR-ADR-018 · review_event_v1 · loopback-only</span>
      </footer>
    </div>
  );
}
