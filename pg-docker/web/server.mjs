import express from "express";
import pg from "pg";

const { Pool } = pg;

const pool = new Pool({
  connectionString:
    process.env.DATABASE_URL ??
    "postgresql://postgres:postgres@localhost:5432/app",
});

const app = express();
app.use(express.json());

app.get("/api/health", async (_req, res) => {
  const { rows } = await pool.query("SELECT 1 AS ok");
  res.json(rows[0]);
});

app.get("/api/users", async (_req, res) => {
  const { rows } = await pool.query(
    "SELECT id, email, name FROM users ORDER BY id",
  );
  res.json(rows);
});

app.post("/api/users", async (req, res) => {
  const name = typeof req.body?.name === "string" ? req.body.name.trim() : "";
  const email = typeof req.body?.email === "string" ? req.body.email.trim() : "";

  if (!name || !email) {
    res.status(400).json({ error: "Name and email are required." });
    return;
  }

  try {
    const { rows } = await pool.query(
      "INSERT INTO users (email, name) VALUES ($1, $2) RETURNING id, email, name",
      [email, name],
    );
    res.status(201).json(rows[0]);
  } catch (error) {
    if (error.code === "23505") {
      res.status(409).json({ error: "That email is already in the table." });
      return;
    }
    console.error(error);
    res.status(500).json({ error: "Could not insert the row." });
  }
});

async function ensureUsersTable() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS users (
      id SERIAL PRIMARY KEY,
      email TEXT NOT NULL UNIQUE,
      name TEXT NOT NULL
    )
  `);
}

const port = Number(process.env.PORT ?? 3001);
ensureUsersTable()
  .then(() => {
    app.listen(port, () => {
      console.log(`API listening on http://localhost:${port}`);
    });
  })
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
