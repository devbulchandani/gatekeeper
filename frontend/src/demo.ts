/**
 * The public prototype deployment.
 *
 * These are deliberately public: the reviewer account exists so judges can sign in and browse the
 * certified bundles without asking for a key. It owns a seeded copy of the demo store (datasets/users
 * /reviewer, provisioned at deploy time) and has no operator privileges — operator access stays in
 * GATEKEEPER_ADMIN_KEY, which is never published.
 */
export const DEMO = {
  url: "https://gatekeeper.16-4-153-142.sslip.io",
  dashboard: "https://gatekeeper.16-4-153-142.sslip.io/#/factory",
  email: "reviewer@gatekeeper.demo",
  password: "Gatekeeper-Review-2026",
  host: "EC2 m7i-flex.large · ap-south-1 · Let's Encrypt TLS",
} as const;
