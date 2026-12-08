import type { MouseEvent } from "react";

/**
 * Scroll to an on-page section without touching location.hash.
 *
 * The app routes on the hash ("#/docs"), so a plain `href="#evidence"` would be parsed as a route,
 * match nothing and bounce the reader to the landing page. Every in-page anchor therefore prevents
 * the default navigation and scrolls instead.
 */
export function scrollToSection(event: MouseEvent<HTMLAnchorElement>, id: string): void {
  const target = document.getElementById(id);
  if (!target) return;
  event.preventDefault();
  target.scrollIntoView({ behavior: "smooth", block: "start" });
}
