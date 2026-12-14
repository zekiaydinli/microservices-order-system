# Microservices-Based Order Management System

An academic prototype of an order management workflow built from three Flask microservices, orchestrated with Docker Compose, and extended with a chaos-engineering fault injector and a basic static security scanner.

This project was developed collaboratively by a team of three Computer Engineering students at Konya Food and Agriculture University as part of a Software Architecture course (2025–2026). Although the repository is hosted under a personal GitHub account, it represents team work. It is a teaching-oriented prototype, not a production system.

> **Naming note.** The Python files and Compose services were originally named in Turkish (`siparis`, `stok`, `odeme`) and were renamed to `order`, `inventory` and `payment`. The HTTP routes, JSON field names, variable names and user-interface text still use the original Turkish identifiers. The accompanying PDF and PowerPoint documents also still use the original file names.

## Table of Contents

- [Project Overview](#project-overview)
- [System Architecture](#system-architecture)
- [Implementation](#implementation)
- [Development Team and Personal Contributions](#development-team-and-personal-contributions)
- [Chaos Engineering](#chaos-engineering)
- [Security Analysis](#security-analysis)
- [Technologies Used](#technologies-used)
- [Project Structure](#project-structure)
- [Installation and Execution](#installation-and-execution)
- [Usage Examples](#usage-examples)
- [Technical Skills Demonstrated](#technical-skills-demonstrated)
- [Current Limitations and Future Improvements](#current-limitations-and-future-improvements)

## Project Overview

The system models the purchase path of a small online shop. A user presses a single "buy" button in a web page; behind it, three independently running services cooperate over HTTP:

1. The **Order Service** serves the web page and coordinates the purchase.
2. The **Inventory Service** checks whether the product is still in stock and reserves one unit.
3. The **Payment Service** simulates the payment authorisation step.

Each service runs in its own Docker container on a shared Compose network and finds the others by service name through Docker's internal DNS. Communication is synchronous: the Order Service calls the Inventory Service, waits for the answer, and only then calls the Payment Service.

The project has two goals beyond the happy path:

- **System resilience.** A small script (`chaos.py`) randomly switches the Payment Service into a failed state while the system is running. This makes it possible to observe how a failure in one service propagates through the call chain and how the Order Service reports it to the user, including the case where inventory succeeds but payment fails.
- **Security analysis.** A second script (`security.py`) scans the service source files for two well-known weaknesses: plain-text `http://` traffic between services and the use of Flask's development server.

The design intent is described in `project-paper.pdf`: concepts and failure behaviour over production completeness.

## System Architecture

```mermaid
flowchart LR
    user([Browser])

    subgraph compose["Docker Compose network"]
        order["<b>Order Service</b><br/>order.py · port 5000<br/>web UI and orchestration"]
        inventory["<b>Inventory Service</b><br/>inventory.py · port 5001<br/>in-memory stock counter"]
        payment["<b>Payment Service</b><br/>payment.py · port 5002<br/>simulated authorisation"]
        order -->|"GET /stok-kontrol/&lt;id&gt;"| inventory
        order -->|"GET /odeme-yap"| payment
    end

    user -->|"HTTP, host port 5000"| order
    chaos["chaos.py<br/>host process"] -.->|"GET /cokert via localhost:5002"| payment
    security["security.py<br/>host process"] -.->|"reads source files"| order
    security -.-> inventory
    security -.-> payment
```

Solid arrows are runtime service calls. Dashed arrows are the two auxiliary tools, which run on the host machine and are not part of the Compose file.

### Service responsibilities

| Service | Source file | Port | Responsibility |
|---|---|---|---|
| Order Service | `order.py` | 5000 | Serves the HTML user interface, exposes the order endpoint, and orchestrates the call sequence inventory → payment. It is the only service that calls other services. |
| Inventory Service | `inventory.py` | 5001 | Holds a stock counter (initially 10) and decrements it for every successful stock check. Answers with HTTP 404 once the stock is exhausted. |
| Payment Service | `payment.py` | 5002 | Simulates payment authorisation with an on/off switch. When the switch is on it reports success; when it is off it answers with HTTP 500. The `/cokert` endpoint turns the switch off. |

The Order Service plays the role of a simple orchestrator, similar to a lightweight Backend-for-Frontend, as described in the project paper.

## Implementation

All descriptions in this section were checked against the source files in the repository.

### Python and Flask microservices

Each service is a single-file Flask application (`app = Flask(__name__)`) started with `app.run(host='0.0.0.0', port=<port>)`. Binding to `0.0.0.0` makes the service reachable from outside its container. The services share one `requirements.txt` (`flask`, `requests`) and one `Dockerfile`.

### REST API endpoints

| Service | Method and path | Success response | Failure response |
|---|---|---|---|
| Order | `GET /` | HTML page (rendered with `render_template_string`) | |
| Order | `GET /siparis-ver/<urun_id>` | JSON with `sonuc` and `detay` | JSON with an error `sonuc` (see below) |
| Inventory | `GET /stok-kontrol/<urun_id>` | `200`, `{"durum": "basarili", "mesaj": "Stok var. Kalan: N"}` | `404`, `{"durum": "hata", "mesaj": "Stok tukendi!"}` |
| Payment | `GET /odeme-yap` | `200`, `{"durum": "basarili", "mesaj": "Odeme basariyla alindi."}` | `500`, `{"durum": "hata", "mesaj": "Odeme servisi su an calismiyor!"}` |
| Payment | `GET /cokert` | `200`, plain text `Salter indirildi.` (switch turned off) | |

The route and field names are the original Turkish identifiers: *siparis-ver* (place order), *stok-kontrol* (stock check), *odeme-yap* (make payment), *cokert* (crash it), *durum* (status), *basarili* (successful), *hata* (error), *mesaj* (message), *sonuc* (result), *detay* (detail).

### HTTP and JSON service communication

The Order Service uses the `requests` library to call the other services by their Compose service names:

- `http://inventory:5001/stok-kontrol/<urun_id>`
- `http://payment:5002/odeme-yap`

Both answers are parsed with `.json()` and the `durum` field decides how the workflow continues. Because the error responses of both services also carry a JSON body, the Order Service can read the `durum` field even when the status code is 404 or 500.

### Order processing workflow

```mermaid
sequenceDiagram
    participant B as Browser
    participant O as Order Service
    participant I as Inventory Service
    participant P as Payment Service

    B->>O: GET /siparis-ver/1
    O->>I: GET /stok-kontrol/1
    alt stock available
        I-->>O: 200, durum = basarili (counter decremented)
        O->>P: GET /odeme-yap
        alt payment switch on
            P-->>O: 200, durum = basarili
            O-->>B: "HARIKA! Siparis Tamamlandi"
        else payment switch off
            P-->>O: 500, durum = hata
            O-->>B: "ODEME HATASI"
        end
    else out of stock
        I-->>O: 404, durum = hata
        O-->>B: "STOK HATASI"
    end
```

The Order Service returns one of four results:

| `sonuc` | Meaning |
|---|---|
| `HARIKA! Siparis Tamamlandi` | Stock was available and payment succeeded. `detay` carries the inventory message, for example `Stok var. Kalan: 9`. |
| `STOK HATASI` | The Inventory Service answered with anything other than `basarili`. |
| `ODEME HATASI` | Stock was reserved, but the Payment Service answered with anything other than `basarili`. |
| `SİSTEM ÇÖKTÜ` | A request raised an exception, for example because a service could not be reached. |

### Inventory management

`inventory.py` keeps the stock in a module-level variable (`stok_miktari = 10`). Every call to `/stok-kontrol/<urun_id>` that finds stock above zero decrements it by one and returns the remaining quantity. The product ID in the URL is accepted but not used: there is a single shared counter and no product catalogue. The state lives in process memory only, so restarting the container resets it to 10.

### Payment simulation

`payment.py` uses a module-level boolean (`salter_acik`, "the switch is on"). While it is `True`, `/odeme-yap` reports success. After a call to `/cokert` it becomes `False` and `/odeme-yap` returns HTTP 500. No real payment logic, amounts or card data exist, and there is no endpoint to switch the service back on; restarting the container restores it.

### Docker containerisation

The `Dockerfile` builds one image definition that is reused by all three services:

- base image `python:3.9-slim`
- working directory `/app`
- `COPY . /app` copies the whole repository into the image
- `RUN pip install -r requirements.txt`

The Dockerfile has no `CMD`; the command of each service is supplied by Compose.

### Docker Compose orchestration

`docker-compose.yml` defines three services (`order`, `inventory`, `payment`). Each uses `build: .`, runs its own command (`python order.py`, `python inventory.py`, `python payment.py`) and publishes its port (`5000:5000`, `5001:5001`, `5002:5002`). Compose creates a default network on which the service names resolve as host names, which is how the Order Service reaches `inventory` and `payment`. The file does not use `depends_on`, health checks, restart policies, volumes or environment variables.

### Exception handling

- `order.py` wraps the whole service-to-service chain in `try/except Exception` and turns any failure, such as an unreachable service or invalid JSON, into a JSON response with `sonuc = "SİSTEM ÇÖKTÜ"`, instead of an unhandled server error.
- `chaos.py` wraps its HTTP call in `try/except` so the script keeps running when the Payment Service cannot be reached.
- `security.py` catches `FileNotFoundError` and reports a missing file instead of aborting.

### Chaos Engineering and failure simulation

`chaos.py` is a long-running script that triggers the payment failure mode at random. Details are in [Chaos Engineering](#chaos-engineering).

### Basic automated security analysis

`security.py` is a static scanner for two patterns in the service source files. Details are in [Security Analysis](#security-analysis).

### Frontend implementation

The user interface is a single HTML page embedded as a string in `order.py` and returned by `GET /`. It contains inline CSS and JavaScript and needs no build step:

- a card with a heading, a short description and a "buy" button (`Sepete Ekle ve Satın Al`);
- when pressed, the button is disabled to prevent repeated clicks, and two progress messages ("1/3: order received, asking the Inventory Service" and "2/3: stock reserved, connecting to the Payment Service") are shown, each after a fixed 1.5-second delay;
- after the second delay, the page calls `fetch('/siparis-ver/1')` and reads the JSON result. The first two progress messages are timed animations for demonstration purposes; they do not reflect the actual progress of the backend calls;
- a result containing `HARIKA` is shown with a green background; every other result is shown with a red background and the `detay` text;
- the button is re-enabled with the label "Tekrar Satın Al" (buy again).

The product ID is hard-coded to `1`. The page text is in Turkish.

## Development Team and Personal Contributions

This was a **collaborative academic project developed by a team of three Computer Engineering students** at Konya Food and Agriculture University. The repository is hosted under the personal GitHub account of **Zeki Zafer Aydinli**, a member of the development team and the repository owner. Hosting the project under one account does not make it an individual work: the architecture, the services, the chaos and security tooling and the project documents are the result of the team's joint effort.

### Collaborative achievements

The following were delivered by the team as a whole:

- the decomposition of the order workflow into three independent Flask services and their orchestration with Docker Compose;
- the synchronous HTTP/JSON communication between the services and the user-facing error handling;
- the chaos-engineering fault injector and the static security scanner;
- the embedded web interface;
- the project paper, the installation guide and the classroom presentation.

### Verified individual contributions

What the available material establishes about the repository owner is limited to the following:

- Zeki Zafer Aydinli is listed as one of the three team members on the title slide of the classroom presentation.
- The Git history contains a single commit, "Add files via upload" (19 May 2026), which published the complete project from his account. It records who published the project, not who wrote which part, and it contains no per-author history.
- The metadata of the three Word-exported documents (`project-paper.pdf`, `Installation.pdf`, `Classroom Presentation.pdf`) lists "zeki aydinli" as the author.

Neither the source code, the documents nor the presentation assign individual tasks, such as a specific service or tool, to any team member. Individual responsibilities beyond the points above therefore cannot be verified, and this README does not attribute specific components to any person.

## Chaos Engineering and failure simulation

`chaos.py` is a long-running script that triggers the payment failure mode at random. Details are in [Chaos Engineering](#chaos-engineering).

### Basic automated security analysis

`security.py` is a static scanner for two patterns in the service source files. Details are in [Security Analysis](#security-analysis).

### Frontend implementation

The user interface is a single HTML page embedded as a string in `order.py` and returned by `GET /`. It contains inline CSS and JavaScript and needs no build step:

- a card with a heading, a short description and a "buy" button (`Sepete Ekle ve Satın Al`);
- when pressed, the button is disabled to prevent repeated clicks, and two progress messages ("1/3: order received, asking the Inventory Service" and "2/3: stock reserved, connecting to the Payment Service") are shown, each after a fixed 1.5-second delay;
- after the second delay, the page calls `fetch('/siparis-ver/1')` and reads the JSON result. The first two progress messages are timed animations for demonstration purposes; they do not reflect the actual progress of the backend calls;
- a result containing `HARIKA` is shown with a green background; every other result is shown with a red background and the `detay` text;
- the button is re-enabled with the label "Tekrar Satın Al" (buy again).

The product ID is hard-coded to `1`. The page text is in Turkish.

## Development Team and Personal Contributions

This was a **collaborative academic project developed by a team of three students** in the Computer Engineering programme at Konya Food and Agriculture University. The title slide of the classroom presentation (`microservices-presentation .pptx`) lists the project team as:

- Emre Keser
- Zeki Zafer Aydinli
- Gökmen Can Izgar

**Zeki Zafer Aydinli** is a member of the development team and the owner of this GitHub repository.

What the repository does and does not show about individual contributions:

- The Git history contains a single commit, "Add files via upload" (19 May 2026), which uploaded the complete project from the repository owner's account. It records who published the project, not who wrote which part, and it contains no per-author history.
- The metadata of the three Word-exported documents (`project-paper.pdf`, `Installation.pdf`, `Classroom Presentation.pdf`) lists "zeki aydinli" as the author.
- Neither the source code, the documents nor the presentation assign individual tasks, such as "Zeki implemented the payment service", to any team member.

Individual responsibilities therefore cannot be verified from the available material, and this README does not attribute specific components to individual team members. The implementation described in this document is the result of collaborative team work.

## Chaos Engineering

Chaos Engineering means deliberately introducing controlled faults into a system to check whether it behaves acceptably under failure. In this project the principle is applied at laboratory scale to the payment path.

### Failure injection mechanism

`chaos.py` runs an endless loop:

1. wait 3 seconds;
2. draw a random integer from 1 to 10 (`random.randint(1, 10)`);
3. if the number is greater than 7 (that is 8, 9 or 10, a probability of 30 % per cycle), send `GET http://127.0.0.1:5002/cokert`;
4. otherwise only print a status message.

The target address `127.0.0.1:5002` is the port that Compose publishes on the host, so the script is run **on the host machine**, next to the running Compose stack. It is not a container in `docker-compose.yml`.

### Simulated payment failure

`/cokert` flips the payment switch to `False`. From that moment every `/odeme-yap` call returns HTTP 500 with the message `Odeme servisi su an calismiyor!`. The state is not reverted by the script; only a restart of the Payment Service restores it. Repeated calls to `/cokert` have no further effect and still answer with HTTP 200, so the `except` branch in `chaos.py` is reached only when the request itself fails (for example when the payment container is not running), not when the service is merely switched off.

### Observed system behaviour

Behaviour that follows from the code and was reproduced by running the three services locally (without Docker):

- Before the fault, a purchase succeeds and the stock counter decreases.
- After the fault, the Order Service still contacts the Inventory Service first, so the stock check succeeds and the counter is decremented; the subsequent payment call fails and the user sees `ODEME HATASI` ("order received, but the payment service is faulty"). Inventory has therefore succeeded while payment failed, which is the partial-success scenario discussed in the project paper.
- There is no compensation: the reserved unit is not returned to stock.
- If the Payment Service is not reachable at all, the request raises an exception and the user sees `SİSTEM ÇÖKTÜ`.

The project does not contain automated tests or recorded measurements; no quantitative results are claimed.

## Security Analysis

### The Security Monkey

`security.py` (called "Security Monkey" in the output) is a small command-line script. It reads the three service files (`order.py`, `inventory.py`, `payment.py`) from the current directory, waits one second between files for readable output, and checks each file's text for two substrings:

| Check | Pattern | Message |
|---|---|---|
| Unencrypted inter-service traffic | the text `http://` appears anywhere in the file | `KRİTİK AÇIK` (critical): services communicate over plain HTTP |
| Development server in use | the text `app.run` appears anywhere in the file | `UYARI` (warning): Flask's development server should not be used in production |

Running it against the current code reports the HTTP finding for `order.py` (the only file that calls other services) and the development-server warning for all three files.

### Limitations

- The check is a plain substring search. It does not parse the code, understand context, or distinguish a URL in a call from one in a comment or string.
- Only these two patterns are covered. It does not check for authentication, input validation, dependency vulnerabilities, secrets or container configuration.
- The list of scanned files is hard-coded; `chaos.py` and `security.py` themselves are not scanned.
- The script always finishes normally; it has no exit code that could fail a pipeline.
- It must be started from the directory that contains the service files.

It is best understood as a demonstration of automated, rule-based code review rather than as a security audit.

## Technologies Used

| Area | Technology |
|---|---|
| Language | Python 3 (container image `python:3.9-slim`) |
| Web framework | Flask |
| HTTP client | Requests |
| Containers | Docker, Docker Compose |
| Communication format | HTTP (REST-style `GET` endpoints) with JSON payloads |
| Frontend | HTML, CSS and JavaScript (Fetch API), embedded in `order.py` |
| Documentation | Word-exported PDF documents and a PowerPoint presentation |
| Version control | Git, GitHub |

## Project Structure

```text
microservices-project/
├── order.py                          # Order Service: web UI and workflow orchestration (port 5000)
├── inventory.py                      # Inventory Service: in-memory stock counter (port 5001)
├── payment.py                        # Payment Service: simulated payment with failure switch (port 5002)
├── chaos.py                          # Chaos script: randomly disables the Payment Service
├── security.py                       # Security scanner: checks the service files for two patterns
├── Dockerfile                        # Shared image definition (python:3.9-slim, installs requirements)
├── docker-compose.yml                # Defines the three services, their commands and ports
├── requirements.txt                  # Python dependencies: flask, requests
├── project-paper.pdf                 # Short project paper (architecture, chaos concept, limitations)
├── Installation.pdf                  # Installation guide for Docker Desktop on Windows
├── Classroom Presentation.pdf        # Outline and speaker notes for the classroom presentation
└── microservices-presentation .pptx  # Slide deck (file name contains a space before the extension)
```

## Installation and Execution

### Prerequisites

- Docker with Docker Compose v2 (Docker Desktop on Windows or macOS, or Docker Engine with the Compose plugin on Linux). Docker Desktop installation on Windows is described step by step in `Installation.pdf`.
- Free host ports 5000, 5001 and 5002.
- Python 3 with `pip` is only needed for the optional chaos and security scripts.

### Start the system

```bash
git clone https://github.com/zekiaydinli/microservices-project.git
cd microservices-project
docker compose up --build
```

On the first run, Docker downloads the base image and installs the Python dependencies, which can take several minutes. When the three services are running, open <http://localhost:5000>.

Useful variants:

```bash
docker compose up --build -d   # run in the background
docker compose ps              # show container status
docker compose logs -f         # follow the logs
docker compose down            # stop and remove the containers
```

Compose v2 may print a warning that the `version` attribute in `docker-compose.yml` is obsolete. It is harmless. With the older standalone Compose v1, use `docker-compose` instead of `docker compose`.

### Run the chaos script (optional)

With the stack running, open a second terminal in the project directory:

```bash
pip install -r requirements.txt
python chaos.py
```

Stop it with `Ctrl+C`. To bring the Payment Service back after it has been disabled:

```bash
docker compose restart payment
```

### Run the security scan (optional)

```bash
python security.py
```

The script reads the service files from the current directory, so it does not need the containers to be running.

## Usage Examples

### Normal order

1. Open <http://localhost:5000> and press the "buy" button.
2. The page shows the two progress messages and then a green result, for example `HARIKA! Siparis Tamamlandi` with the detail `Stok var. Kalan: 9`.

The same request can be made without the browser:

```bash
curl http://localhost:5000/siparis-ver/1
# {"detay":"Stok var. Kalan: 9","sonuc":"HARIKA! Siparis Tamamlandi"}
```

### Simulated payment outage

Either let `chaos.py` run until it strikes, or trigger the failure manually:

```bash
curl http://localhost:5002/cokert
# Salter indirildi.

curl http://localhost:5000/siparis-ver/1
# {"detay":"Siparis alindi ama odeme servisi arizali.","sonuc":"ODEME HATASI"}
```

In the browser the same request produces a red error box. Note that the stock counter was still decremented by this request.

### Out-of-stock scenario

After ten successful stock checks, the eleventh answer from the Inventory Service is a 404, and the Order Service reports `STOK HATASI` with the detail `Maalesef bu urun tukendi!`. Restart the inventory container to reset the counter:

```bash
docker compose restart inventory
```

### Service unavailable

If a service is stopped (for example `docker compose stop inventory`), the order request ends in the exception handler and returns `SİSTEM ÇÖKTÜ` with the detail `Arka plandaki servislerden birine ulaşılamıyor!`.

## Technical Skills Demonstrated

- **Backend development.** Design of small REST-style HTTP APIs with Flask, JSON request handling and consistent status codes for success and failure.
- **Microservices architecture.** Decomposition of a workflow into services with separate responsibilities, and orchestration of the call chain from one coordinating service.
- **Distributed systems.** Synchronous inter-service communication, partial failure (inventory succeeds, payment fails) and the absence of compensation, as well as the consequences of in-memory state per service.
- **Containerisation.** Packaging with a Dockerfile, multi-service setup with Docker Compose, port publishing and service discovery by name.
- **System resilience.** Randomised fault injection against a dependency, and translation of backend failures into distinct, user-visible messages.
- **Security awareness.** Static, rule-based detection of plain-text HTTP and development-server usage, plus an understanding of what the scanner cannot detect.
- **Frontend basics.** A self-contained HTML, CSS and JavaScript interface using the Fetch API.
- **Technical documentation.** An accompanying paper, an installation guide and a presentation outline.
- **Teamwork.** A collaborative project delivered by a three-person team.

## Current Limitations and Future Improvements

### Current limitations (existing behaviour)

- **Prototype status.** Inventory and payment are simulations. There is no database, no persistence, no real payment logic and no user, product or order model. All state is held in process memory.
- **No compensation.** Stock is reserved before payment; a failed payment does not release it.
- **Synchronous chain without protection.** The Order Service calls the other services with `requests.get` without timeouts, retries or circuit breakers, and uses a single broad `except Exception`.
- **State-changing `GET` endpoints.** Stock reservation (`/stok-kontrol`) and the failure switch (`/cokert`) are triggered by `GET` requests, and `/cokert` is unauthenticated.
- **No transport or access security.** All traffic is plain HTTP, and there is no authentication or authorisation.
- **Development servers.** The services run on Flask's built-in server. The base image `python:3.9-slim` uses a Python version that has reached end of life.
- **Limited container setup.** No health checks, restart policies or `depends_on`; there is no `.dockerignore`, so the documents are copied into the images.
- **Chaos script not containerised.** `chaos.py` runs on the host and has the target address hard-coded. The payment failure can only be reverted by restarting the service.
- **Narrow scanner.** `security.py` checks two substrings only (see [Security Analysis](#security-analysis)).
- **No automated tests.**
- **Hard-coded product and mixed language.** The UI always orders product `1`, and the user interface and API identifiers are in Turkish.
- **Documentation differs from the code in places.** The project documents use the original file and service names. `Installation.pdf` mentions an optional Compose profile for the security scan, and the presentation describes the chaos tool as running inside Docker; neither is part of the current `docker-compose.yml`. This README describes the code as it exists in the repository.

### Possible future improvements (not implemented)

The project paper and presentation name several of these as next steps:

- TLS for service traffic, for example terminated at a reverse proxy, and authentication and authorisation between services.
- A production-grade WSGI server such as Gunicorn or uWSGI instead of the Flask development server.
- Compensation or saga-style rollback so that failed payments release reserved stock.
- Request timeouts, retries and circuit breakers in the Order Service.
- Logging, metrics and tracing for observability.
- Running the chaos tool as an additional Compose service, with an endpoint or mechanism to restore the Payment Service.
- Idempotent, state-changing operations via `POST`, and a persistent data store.
- A CI pipeline that runs the security checks and automated tests.
