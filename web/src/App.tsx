// The first page: the app name, the API health, and one page: chat, registration or login.
import { useEffect, useState } from "react";
import { getHealth, type Health } from "./api";
import Chat from "./Chat";
import Login from "./Login";
import Register from "./Register";

const MESSAGES: Record<Health, string> = {
  ok: "ok",
  down: "down",
  unreachable: "We can't reach the XHR server right now. Please try again in a moment.",
};

export default function App() {
  // null means "still checking".
  const [health, setHealth] = useState<Health | null>(null);
  const [page, setPage] = useState<"chat" | "register" | "login">("chat");

  useEffect(() => {
    getHealth().then(setHealth);
  }, []);

  return (
    <main>
      <h1>XHR</h1>
      <p role="status">API health: {health === null ? "checking…" : MESSAGES[health]}</p>
      <nav>
        <button type="button" aria-pressed={page === "chat"} onClick={() => setPage("chat")}>
          Chat
        </button>{" "}
        <button
          type="button"
          aria-pressed={page === "register"}
          onClick={() => setPage("register")}
        >
          Register
        </button>{" "}
        <button type="button" aria-pressed={page === "login"} onClick={() => setPage("login")}>
          Log in
        </button>
      </nav>
      {page === "chat" && <Chat />}
      {page === "register" && <Register />}
      {page === "login" && <Login />}
    </main>
  );
}
