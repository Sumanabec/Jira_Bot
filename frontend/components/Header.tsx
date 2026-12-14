import type { Me } from "@/lib/api";
import styles from "./Chat.module.css";

export default function Header({ me, onLogout }: { me: Me; onLogout: () => void }) {
  return (
    <header className={styles.header}>
      <div>
        <strong>Jira Assistant</strong>
        <a className={styles.site} href={me.site.url} target="_blank" rel="noreferrer">
          {me.site.name}
        </a>
      </div>
      <div className={styles.user}>
        {me.avatarUrl && (
          // eslint-disable-next-line @next/next/no-img-element -- avatar hosts vary per user
          <img src={me.avatarUrl} alt="" width={28} height={28} />
        )}
        <span>{me.name}</span>
        <button type="button" className={styles.secondary} onClick={onLogout}>
          Log out
        </button>
      </div>
    </header>
  );
}
