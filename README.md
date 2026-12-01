# Image Vault

Self-hosted image storage with metadata search, built on **Garage** (S3-compatible object storage), **FastAPI**, and **SQLite**.

- 📦 Images stored in Garage object storage
- 🏷️ Titles, tags, and descriptions stored in SQLite
- 🔍 Search across all metadata fields
- 🔒 Secure, time-limited presigned URLs for viewing images

---

## 1. Prerequisites

| Requirement | Version | Check |
|---|---|---|
| Docker + Compose | 20.10+ / v2 | `docker compose version` |
| Python | 3.10+ | `python3 --version` |
| OpenSSL | any | `openssl version` |

**Free ports required:** `3900`, `3901`, `3902`, `3903`, `8000`

> On Windows, use WSL2 (Ubuntu) and run all commands inside the WSL terminal.

---

## 2. Clone the Repository

```bash
git clone https://github.com/Arz-zrs/BI-Object-Storage.git
cd BI-Object-Storage
```

You should see:

```
.
├── docker-compose.yml
├── garage.toml
├── main.py
├── index.html
├── requirements.txt
└── .gitignore
```

> ⚠️ There is **no `.env` file** in the repo — it is gitignored. You create it in the next step.

---

## 3. Create Your `.env` File

The repo ships a template called `.env.example`. Copy it to `.env`:

```bash
cp .env.example .env
```

Now fill in the values. You can either:

### Option A — Generate everything automatically (recommended)

This one-liner fills in fresh, cryptographically secure secrets:

```bash
sed -i "s|^GARAGE_DEFAULT_ACCESS_KEY=.*|GARAGE_DEFAULT_ACCESS_KEY=GK$(openssl rand -hex 16)|" .env
sed -i "s|^GARAGE_DEFAULT_SECRET_KEY=.*|GARAGE_DEFAULT_SECRET_KEY=$(openssl rand -hex 32)|" .env
sed -i "s|^GARAGE_RPC_SECRET=.*|GARAGE_RPC_SECRET=$(openssl rand -hex 32)|" .env
sed -i "s|^GARAGE_ADMIN_TOKEN=.*|GARAGE_ADMIN_TOKEN=$(openssl rand -hex 32)|" .env
```

### Option B — Fill in manually

Open `.env` in your editor and paste your own values. Remember:
- `GARAGE_RPC_SECRET` must be **exactly 64 hex characters** (only `0-9` and `a-f`)
- `GARAGE_DEFAULT_ACCESS_KEY` must start with `GK` followed by 32 hex chars

Verify it looks correct:

```bash
cat .env
```
---

## 4. Start Garage (Object Storage)

```bash
docker compose up -d
```

Confirm it is **`Up`**, not `Restarting`:

```bash
docker ps
```

Check the logs:

```bash
docker logs garage --tail 20
```

On first boot, Garage automatically:
1. Configures a single-node cluster (`--single-node`)
2. Creates the `images` bucket (`--default-bucket`)
3. Creates an access key from your `.env` values

Verify the bucket exists:

```bash
docker compose exec garage /garage bucket list
```

> 💡 **Admin UI:** Garage v2.6+ ships a web GUI at <http://localhost:3903>.
> Log in with the `GARAGE_ADMIN_TOKEN` value from your `.env`.

---

## 5. Set Up the Python Backend

Use a virtual environment — this avoids `ModuleNotFoundError` caused by mixing system and user packages (common on Ubuntu/WSL).

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Your prompt should now start with `(venv)`.

<details>
<summary>No <code>requirements.txt</code>? Install manually instead.</summary>

```bash
pip install fastapi uvicorn boto3 sqlalchemy python-multipart python-dotenv
```
</details>

---

## 6. Run the App

```bash
uvicorn main:app --reload --port 8000
```

Open **<http://127.0.0.1:8000/>** in your browser.

You should see the Image Vault interface. 🎉

---

## 7. Using the Interface

### Upload an image
1. Click the file picker and choose an image.
2. Fill in:
   - **Title** (required) — e.g. `Mountain Sunset`
   - **Tags** — comma-separated, e.g. `nature, landscape, evening`
   - **Description** — free text
3. Click **Upload to Storage**.
4. The image is written to Garage, its metadata to SQLite, and the grid refreshes.

### Search
- Type any term in the search box and click **Search**.
- Matching is case-insensitive across **title, tags, and description**.
- Leave the box empty and search to list everything.

| Query | Matches |
|---|---|
| `nature` | Any image tagged or described with "nature" |
| `sunset` | Titles or descriptions containing "sunset" |
| *(empty)* | All images |

### How images are served
Images are **not** public. The backend generates a **presigned URL** valid for **1 hour**, so credentials never reach the browser. If images stop loading after a long idle period, just refresh the page.

---

## 8. Daily Commands

```bash
# Start everything
docker compose up -d
source venv/bin/activate
uvicorn main:app --reload --port 8000

# Stop the backend           → Ctrl+C
# Stop Garage
docker compose down

# View logs
docker logs garage --tail 50 -f

# Garage CLI
docker compose exec garage /garage status
docker compose exec garage /garage bucket list
docker compose exec garage /garage key list
```

---

## 9. Data & Backup

| Path | Contents |
|---|---|
| `garage-data/` | The actual image files (blocks) |
| `garage-meta/` | Garage's bucket/key/cluster database |
| `metadata.db` | App metadata (titles, tags, descriptions) |
| `.env` | Secrets — back up separately and securely |

All three data locations must be backed up **together** to stay consistent.

```bash
# Backup
docker compose down
tar -czf backup-$(date +%F).tar.gz garage-data garage-meta metadata.db .env
docker compose up -d

# Restore
docker compose down
tar -xzf backup-YYYY-MM-DD.tar.gz
docker compose up -d
```

---

## 10. Troubleshooting

### Container shows `Restarting`
```bash
docker logs garage --tail 30
```

| Log message | Fix |
|---|---|
| `Invalid RPC secret key: expected 32 bytes of random hex` | `GARAGE_RPC_SECRET` contains non-hex characters or is the wrong length. Regenerate with `openssl rand -hex 32`. |
| `exec: "server": executable file not found` | Compose `command` must start with `/garage`, not `server`. |
| `Address already in use` | Another process holds port 3900–3903. Stop it or remap ports. |

After fixing `.env`:
```bash
docker compose down && docker compose up -d
```

### Upload fails: `Could not connect to the endpoint URL`
Garage isn't running or is crash-looping. Run `docker ps` and check the logs above.

### `RuntimeError: Missing Garage credentials in .env file`
The `.env` file is missing, empty, misnamed (e.g. `.env.txt`), or has spaces around `=`.
```bash
ls -la .env && cat .env
```

### `ModuleNotFoundError: No module named 'boto3'`
The virtual environment isn't active, or packages were installed outside it.
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Changed the keys in `.env` but uploads now fail with `AccessDenied`
`GARAGE_DEFAULT_ACCESS_KEY` / `GARAGE_DEFAULT_SECRET_KEY` are only applied on **first boot** (empty `garage-meta/`). Either revert to the original keys, or create a new key manually:

```bash
docker compose exec garage /garage key create new-app-key
docker compose exec garage /garage bucket allow --read --write --owner images --key new-app-key
```
Then put the printed Key ID / Secret key into `.env` and restart the backend.

> 🧨 **Full reset (deletes all data):**
> ```bash
> docker compose down
> rm -rf garage-data garage-meta metadata.db
> docker compose up -d
> ```

### `404 Not Found` at `/`
The root route serving `index.html` is missing from `main.py`, or `index.html` isn't in the same directory you launched uvicorn from.

---

## 11. Ports Reference

| Port | Service |
|---|---|
| 8000 | FastAPI app + web UI |
| 3900 | Garage S3 API |
| 3901 | Garage RPC (internal) |
| 3902 | Garage S3 static website hosting |
| 3903 | Garage Admin API + Web GUI |

---

## 12. Before Going to Production

- [ ] Regenerate all secrets in `.env` with `openssl rand -hex 32`
- [ ] Restrict CORS in `main.py` — replace `allow_origins=["*"]` with your domain
- [ ] Put the app behind HTTPS (Caddy / nginx / Traefik)
- [ ] Bind Garage ports to `127.0.0.1` or a private network, not `0.0.0.0`
- [ ] Add authentication to the upload endpoint
- [ ] Set up scheduled backups of `garage-data`, `garage-meta`, `metadata.db`
- [ ] Consider `replication_factor = 3` with a multi-node Garage cluster

---

## Links

- [Garage documentation](https://garagehq.deuxfleurs.fr/documentation/)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [boto3 S3 reference](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
