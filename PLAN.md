# TLDR Queue Service — Project Plan

## Overview

Micro service untuk menerima HTTP request, mem-parsing body (url, method, payload), lalu mendorongnya sebagai Google Cloud Tasks (HTTP task). Dideploy sebagai Cloud Run Function. Infrastruktur dikelola via Terraform dengan GCS backend.

---

## Tech Stack

| Komponen        | Pilihan                |
| --------------- | ---------------------- |
| Bahasa          | **Go**                 |
| Cloud Runtime   | Cloud Run Function     |
| Queue Service   | Google Cloud Tasks     |
| Infra as Code   | Terraform + GCS Backend |
| Testing         | None                   |
| CI/CD           | Manual deploy          |

---

## Input Format (HTTP POST)

Cloud Run Function menerima POST request dengan JSON body:

```json
{
  "url": "https://target-service.com/endpoint",
  "method": "POST",
  "headers": {
    "Content-Type": "application/json",
    "Authorization": "Bearer xxx"
  },
  "body": "{\"key\": \"value\"}"
}
```

Function akan mengkonversi ini menjadi Google Cloud Tasks HTTP task dan push ke queue.

---

## Project Structure

```
tldr-queue-service/
├── main.go              # Entry point (Cloud Run Function signature)
├── go.mod               # Go module
├── handler.go           # HTTP handler — parsing request & calling Cloud Tasks
├── cloudtasks.go        # Cloud Tasks client & push logic
├── config.go            # Environment-based config (project ID, queue name, location)
├── .env.yaml            # Local env vars sample (for deployment)
└── terraform/
    ├── backend.tf       # GCS backend config
    ├── main.tf          # Cloud Tasks queue definition
    ├── variables.tf     # Input variables
    └── outputs.tf       # Queue name / location output
```

### File Responsibilities

- **`main.go`** — Exports `FunctionEntry(w http.ResponseWriter, r *http.Request)` sesuai Cloud Run Function contract
- **`handler.go`** — Validates input JSON, calls `cloudtasks.go` to create & send task
- **`cloudtasks.go`** — Wrapper around `cloud.google.com/go/cloudtasks/apiv2`, creates HTTP task with url/method/headers/body
- **`config.go`** — Reads `PROJECT_ID`, `QUEUE_NAME`, `QUEUE_LOCATION`, `QUEUE_REGION` dari env
- **`terraform/main.tf`** — Defines `google_cloud_tasks_queue` dengan konfigurasi retry & timeout
- **`terraform/backend.tf`** — `backend "gcs"` pointing to a GCS bucket
- **`terraform/variables.tf`** — project_id, region, location, queue name, retry config, etc.

---

## Configuration (Environment Variables)

| Variable          | Description                  |
| ----------------- | ---------------------------- |
| `PROJECT_ID`      | GCP Project ID               |
| `QUEUE_NAME`      | Nama Cloud Tasks queue       |
| `QUEUE_LOCATION`  | Lokasi queue (e.g. `asia-southeast2`) |
| `QUEUE_REGION`    | Region (same as location)    |

---

## Google Cloud Tasks Configuration (Terraform)

Yang akan dikonfigurasi di `terraform/main.tf`:

- `max_retry_duration`
- `max_attempts`
- `min_backoff` / `max_backoff`
- `max_doublings`
- `task_ttl`
- `tombstone_ttl`

Semua nilai ini dijadikan variable di `terraform/variables.tf` supaya mudah diubah tanpa touching kode.

---

## Deployment Steps (Manual)

1. Build function: `GOOS=linux GOARCH=amd64 go build -o function .`
2. Deploy: `gcloud functions deploy tldr-queue-service --runtime go121 --trigger-http --entry-point FunctionEntry`
3. Init terraform: `cd terraform && terraform init && terraform apply`

Atau langsung deploy source-based:
```
gcloud functions deploy tldr-queue-service \
  --runtime go121 \
  --trigger-http \
  --entry-point FunctionEntry \
  --source .
```

---

## Next Actions

1. Init Go module (`go mod init github.com/user/tldr-queue-service`)
2. Tulis `config.go` — baca env vars
3. Tulis `cloudtasks.go` — Cloud Tasks client
4. Tulis `handler.go` — HTTP handler
5. Tulis `main.go` — entry point
6. Generate `go.mod` / `go.sum`
7. Tulis Terraform files (`backend.tf`, `main.tf`, `variables.tf`, `outputs.tf`)
8. Buat `.env.yaml` untuk referensi deployment