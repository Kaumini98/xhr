// Log in with Employee ID and PIN, see who is logged in, and log out. The session is in a
// cookie that JavaScript cannot read, so the page asks the API who is logged in.
import { useEffect, useState, type FormEvent } from "react";
import { getMe, logIn, logOut, UserError, type Me } from "./api";
import PinInput from "./PinInput";
import SetPin from "./SetPin";

const messageOf = (problem: unknown) =>
  problem instanceof UserError ? problem.message : "Please try again.";

// Always the time in Sri Lanka, whatever time zone this computer has.
const timeOf = (date: string) =>
  new Date(date).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Asia/Colombo",
  });

export default function Login() {
  // undefined: still asking the API. null: nobody is logged in.
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  const [employeeId, setEmployeeId] = useState("");
  const [pin, setPin] = useState("");
  const [needsPin, setNeedsPin] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function showProblem(problem: unknown) {
    setMe(null);
    setError(messageOf(problem));
  }

  // After opening or refreshing the page: is there still a session?
  useEffect(() => {
    getMe().then(setMe, showProblem);
  }, []);

  // When the session should be over, ask the API again. At least 30 seconds between two
  // questions, in case the clock of this computer is wrong.
  useEffect(() => {
    if (!me) return;
    const wait = Math.max(new Date(me.expires_at).getTime() - Date.now(), 30_000);
    const timer = setTimeout(() => getMe().then(setMe, showProblem), wait);
    return () => clearTimeout(timer);
  }, [me]);

  async function run(action: () => Promise<Me | null>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      setMe(await action());
    } catch (problem) {
      setError(messageOf(problem));
    } finally {
      setPin("");
      setBusy(false);
    }
  }

  function handleLogin(event: FormEvent) {
    event.preventDefault();
    void run(() => logIn(employeeId.trim(), pin));
  }

  return (
    <section aria-label="Log in">
      <h2>Log in</h2>
      {me === undefined && <p role="status">Please wait...</p>}

      {me && (
        <>
          <p role="status">
            You are logged in as {me.name} until {timeOf(me.expires_at)}.
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={() => run(async () => (await logOut(), null))}
          >
            Log out
          </button>
        </>
      )}

      {me === null && !needsPin && (
        <>
          <form aria-label="Log in" onSubmit={handleLogin}>
            <p>
              <label>
                Employee ID{" "}
                <input
                  autoComplete="username"
                  maxLength={50}
                  value={employeeId}
                  onChange={(event) => setEmployeeId(event.target.value)}
                />
              </label>
            </p>
            <p>
              <PinInput label="PIN" value={pin} onChange={setPin} />
            </p>
            <button type="submit" disabled={busy || !employeeId.trim() || !pin}>
              Log in
            </button>
          </form>
          <p>
            <button type="button" onClick={() => setNeedsPin(true)}>
              I registered but have no PIN
            </button>
          </p>
        </>
      )}

      {me === null && needsPin && (
        <>
          <SetPin />
          <p>
            <button type="button" onClick={() => setNeedsPin(false)}>
              Back to log in
            </button>
          </p>
        </>
      )}

      {error && <p role="alert">{error}</p>}
    </section>
  );
}
