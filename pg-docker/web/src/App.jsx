import { useEffect, useState } from "react";

export default function App() {
  const [users, setUsers] = useState([]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function loadUsers() {
    const response = await fetch("/api/users");
    if (!response.ok) {
      throw new Error("Could not load users.");
    }
    setUsers(await response.json());
  }

  useEffect(() => {
    loadUsers().catch((err) => setError(err.message));
  }, []);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      const response = await fetch("/api/users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email }),
      });
      const body = await response.json();
      if (!response.ok) {
        setError(body.error ?? "Could not add that user.");
        return;
      }
      setName("");
      setEmail("");
      await loadUsers();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <main>
      <h1>Users</h1>
      <p className="note">
        This page talks to the Node API. The API holds the Postgres connection.
      </p>
      <form onSubmit={onSubmit}>
        <label>
          Name
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            autoComplete="name"
            required
          />
        </label>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
          />
        </label>
        <button type="submit" disabled={pending}>
          {pending ? "Adding…" : "Add user"}
        </button>
      </form>
      {error ? <p className="error">{error}</p> : null}
      <ul>
        {users.map((user) => (
          <li key={user.id}>
            <span>{user.name}</span>
            <span className="email">{user.email}</span>
          </li>
        ))}
      </ul>
    </main>
  );
}
