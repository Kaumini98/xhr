// Registration: type the Employee ID, confirm the details and enter the phone number, then
// choose a PIN. Nothing is saved in the browser.
import { useState, type FormEvent } from "react";
import { lookupEmployee, registerEmployee, UserError, type Employee } from "./api";
import SetPin from "./SetPin";

type Step = "id" | "confirm" | "done";

export default function Register() {
  const [step, setStep] = useState<Step>("id");
  const [employeeId, setEmployeeId] = useState("");
  const [phone, setPhone] = useState("");
  const [employee, setEmployee] = useState<Employee | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Both forms work the same way: call the API, then go to the next step or show the error.
  async function submit(event: FormEvent, call: () => Promise<Employee>, next: Step) {
    event.preventDefault(); // stop the browser from reloading the page
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      setEmployee(await call());
      setStep(next);
    } catch (problem) {
      setError(problem instanceof UserError ? problem.message : "Please try again.");
    } finally {
      setBusy(false);
    }
  }

  function startAgain() {
    setStep("id");
    setEmployeeId("");
    setPhone("");
    setEmployee(null);
    setError("");
  }

  return (
    <section aria-label="Register">
      <h2>Register</h2>

      {step === "id" && (
        <form
          onSubmit={(event) => submit(event, () => lookupEmployee(employeeId.trim()), "confirm")}
        >
          <label>
            Employee ID{" "}
            <input
              autoComplete="off"
              maxLength={50}
              value={employeeId}
              readOnly={busy}
              onChange={(event) => setEmployeeId(event.target.value)}
            />
          </label>{" "}
          <button type="submit" disabled={busy || employeeId.trim() === ""}>
            Find me
          </button>
        </form>
      )}

      {employee && (
        <dl>
          <dt>Name</dt>
          <dd>{employee.name}</dd>
          <dt>Company</dt>
          <dd>{employee.company}</dd>
          <dt>Section</dt>
          <dd>{employee.section}</dd>
        </dl>
      )}

      {step === "confirm" && (
        <form
          onSubmit={(event) =>
            submit(event, () => registerEmployee(employeeId.trim(), phone), "done")
          }
        >
          <p>Is this you? Enter the phone number that HR has for you.</p>
          <label>
            Phone number{" "}
            <input
              type="tel"
              autoComplete="tel"
              maxLength={30}
              value={phone}
              readOnly={busy}
              onChange={(event) => setPhone(event.target.value)}
            />
          </label>{" "}
          <button type="submit" disabled={busy || phone.trim() === ""}>
            Register
          </button>{" "}
          <button type="button" disabled={busy} onClick={startAgain}>
            This is not me
          </button>
        </form>
      )}

      {busy && <p role="status">Please wait...</p>}
      {error && <p role="alert">{error}</p>}
      {step === "done" && (
        <>
          <p role="status">You are registered.</p>
          <SetPin account={{ employeeId: employeeId.trim(), phone }} />
        </>
      )}
    </section>
  );
}
