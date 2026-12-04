import { useEffect, useState } from "react";

export type Route =
  | { name: "factory" }
  | { name: "campaigns" }
  | { name: "portfolio" }
  | { name: "inspector"; taskId: string }
  | { name: "specificity"; taskId: string };

export function parseRoute(hash: string): Route {
  const clean = hash.replace(/^#/, "");
  const parts = clean.split("/").filter(Boolean);
  if (parts[0] === "campaigns") {
    return { name: "campaigns" };
  }
  if (parts[0] === "curve") {
    return { name: "portfolio" };
  }
  if (parts[0] === "tasks" && parts[1] && parts[2] === "specificity") {
    return { name: "specificity", taskId: decodeURIComponent(parts[1]) };
  }
  if (parts[0] === "tasks" && parts[1]) {
    return { name: "inspector", taskId: decodeURIComponent(parts[1]) };
  }
  return { name: "factory" };
}

export function hrefFor(route: Route): string {
  switch (route.name) {
    case "campaigns":
      return "#/campaigns";
    case "portfolio":
      return "#/curve";
    case "inspector":
      return `#/tasks/${encodeURIComponent(route.taskId)}`;
    case "specificity":
      return `#/tasks/${encodeURIComponent(route.taskId)}/specificity`;
    default:
      return "#/";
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
