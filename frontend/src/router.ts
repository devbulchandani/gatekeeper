import { useEffect, useState } from "react";

export type Route =
  | { name: "landing" }
  | { name: "login" }
  | { name: "docs" }
  | { name: "account" }
  | { name: "factory" }
  | { name: "portfolio" }
  | { name: "campaigns" }
  | { name: "inspector"; taskId: string }
  | { name: "specificity"; taskId: string };

export function parseRoute(hash: string): Route {
  const clean = hash.replace(/^#/, "");
  const parts = clean.split("/").filter(Boolean);
  if (parts.length === 0) return { name: "landing" };
  if (parts[0] === "login") return { name: "login" };
  if (parts[0] === "docs") return { name: "docs" };
  if (parts[0] === "account") return { name: "account" };
  if (parts[0] === "factory") return { name: "factory" };
  if (parts[0] === "curve") return { name: "portfolio" };
  if (parts[0] === "campaigns") return { name: "campaigns" };
  if (parts[0] === "tasks" && parts[1]) {
    if (parts[2] === "specificity") return { name: "specificity", taskId: decodeURIComponent(parts[1]) };
    return { name: "inspector", taskId: decodeURIComponent(parts[1]) };
  }
  return { name: "landing" };
}

export function hrefFor(route: Route): string {
  switch (route.name) {
    case "landing":
      return "#/";
    case "login":
      return "#/login";
    case "docs":
      return "#/docs";
    case "account":
      return "#/account";
    case "factory":
      return "#/factory";
    case "portfolio":
      return "#/curve";
    case "campaigns":
      return "#/campaigns";
    case "inspector":
      return `#/tasks/${encodeURIComponent(route.taskId)}`;
    case "specificity":
      return `#/tasks/${encodeURIComponent(route.taskId)}/specificity`;
  }
}

export function navigate(route: Route): void {
  window.location.hash = hrefFor(route);
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseRoute(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

export const APP_ROUTES: Route["name"][] = [
  "factory",
  "portfolio",
  "campaigns",
  "inspector",
  "specificity",
  "account",
];

export function isAppRoute(route: Route): boolean {
  return APP_ROUTES.includes(route.name);
}

export function initials(name: string): string {
  const parts = name.replace(/[^A-Za-z0-9 ]/g, " ").trim().split(/\s+/);
  if (parts.length === 0 || !parts[0]) return "GK";
  return (parts[0][0] + (parts[1]?.[0] ?? "")).toUpperCase();
}
