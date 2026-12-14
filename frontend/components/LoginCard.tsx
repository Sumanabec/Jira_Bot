"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { getMe } from "@/lib/api";
import styles from "./LoginCard.module.css";

const ERRORS: Record<string, string> = {
  not_configured: "Atlassian sign-in is not set up yet. Add the client ID and secret to backend/.env.",
  access_denied: "Access was not granted. Accept the permissions to continue.",
  invalid_state: "Your sign-in attempt expired. Please try again.",
  atlassian_failed: "Atlassian could not complete the sign-in. Please try again.",
  no_jira_site: "That Atlassian account has no Jira site. Try a different account.",
  site_not_allowed: "Your account doesn't have access to this team's Jira site.",
};

export default function LoginCard({ error }: { error?: string }) {
  const router = useRouter();

  useEffect(() => {
    // Skip the login screen for people who are already signed in.
    getMe().then(
      () => router.replace("/chat"),
      () => {},
    );
  }, [router]);

  return (
    <main className={styles.page}>
      <div className={styles.card}>
        <h1>Jira Assistant</h1>
        <p>Ask about and manage your team&apos;s work in plain language.</p>
        {error && (
          <p role="alert" className={styles.error}>
            {ERRORS[error] ?? "Sign-in failed. Please try again."}
          </p>
        )}
        {/* A full page load is required: this redirects to Atlassian. */}
        <a className={styles.button} href="/api/auth/login">
          Sign in with Atlassian
        </a>
        <p className={styles.note}>
          You sign in with your own account, so you only see what you can already see in Jira.
        </p>
      </div>
    </main>
  );
}
