// A box for a 4-digit PIN. It shows dots, and phones open the number keyboard.
type Props = { label: string; isNew?: boolean; value: string; onChange: (pin: string) => void };

export default function PinInput({ label, isNew = false, value, onChange }: Props) {
  return (
    <label>
      {label}{" "}
      <input
        type="password"
        inputMode="numeric"
        autoComplete={isNew ? "new-password" : "current-password"}
        maxLength={4}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
