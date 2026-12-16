// Choose a PIN, typed twice. Registration passes the account it has just created. Without
// one, the worker also types their Employee ID and phone number.
import { useState, type FormEvent } from "react";
import { setPin, UserError } from "./api";
import PinInput from "./PinInput";

type Props = { account?: { employeeId: string; phone: string } };

export default function SetPin({ account }: Props) {
  const [employeeId, setEmployeeId] = useState(account?.employeeId ?? "");
  const [phone, setPhone] = useState(account?.phone ?? "");
  const [pin, setPinText] = useState("");
  const [again, setAgain] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (pin !== again) {
      setError("The two PINs are not the same. Please type them again.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await setPin(employeeId.trim(), phone, pin);
      setDone(true);
    } catch (problem) {
      setError(problem instanceof UserError ? problem.message : "Please try again.");
    } finally {
      // Never keep a PIN on the page longer than needed.
      setPinText("");
      setAgain("");
      setBusy(false);
    }
  }

  if (done) return <p role="status">Your PIN is set. You can log in now.</p>;

  return (
    <form aria-label="Choose a PIN" onSubmit={handleSubmit}>
      <p>Choose a PIN of 4 digits. You need it every time you log in. Do not share it.</p>
      {!account && (
        <>
          <p>
            <label>
              Employee ID{" "}
              <input
                autoComplete="off"
                maxLength={50}
                value={employeeId}
                onChange={(event) => setEmployeeId(event.target.value)}
              />
            </label>
          </p>
          <p>
            <label>
              Phone number{" "}
              <input
                type="tel"
                autoComplete="tel"
                maxLength={30}
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
              />
            </label>
          </p>
        </>
      )}
      <p>
        <PinInput label="New PIN" isNew value={pin} onChange={setPinText} />
      </p>
      <p>
        <PinInput label="New PIN again" isNew value={again} onChange={setAgain} />
      </p>
      <button
        type="submit"
        disabled={busy || !employeeId.trim() || !phone.trim() || !pin || !again}
      >
        Set PIN
      </button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
