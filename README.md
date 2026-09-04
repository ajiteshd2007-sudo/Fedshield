# 🛡️ FedShield

### Federated Learning–Based Network Intrusion Detection System

**FedShield** is a privacy-preserving Network Intrusion Detection System (IDS) prototype that uses **Federated Learning (FL)** to collaboratively train an intrusion detection model across multiple simulated organizations without sharing their raw network-traffic data.

> 🔐 **Core idea:** Data stays with each organization. Only model weight updates are exchanged.

---

## 🌐 Live Architecture

```text
                     ┌──────────────────────────┐
                     │      FedShield Server     │
                     │                          │
                     │   Flower + FedAvg        │
                     │   Global Model           │
                     └────────────┬─────────────┘
                                  │
                    Model Updates │ Global Weights
                                  │
          ┌───────────────────────┼───────────────────────┐
          │                       │                       │
          ▼                       ▼                       ▼
   ┌─────────────┐        ┌─────────────┐        ┌─────────────┐
   │ Organization│        │ Organization│        │ Organization│
   │     1       │        │     2       │        │     3       │
   └──────┬──────┘        └──────┬──────┘        └──────┬──────┘
          │                       │                       │
     Local Data              Local Data              Local Data
          │                       │                       │
     Local Model              Local Model              Local Model
          │                       │                       │
          └───────────────┬───────┴───────────────┬───────┘
                          │                       │
                    Organizations 4 & 5
                          │
                   Local Training
```

### 🔄 How FedShield Works

```text
Network Traffic
      │
      ▼
┌─────────────┐
│ Organization│
│ Local Data  │
└──────┬──────┘
       │
       ▼
 Local Preprocessing
       │
       ▼
 Local PyTorch Model
       │
       ▼
 Local Training
       │
       │  Only model updates
       ▼
┌─────────────────┐
│   FedAvg Server │
└────────┬────────┘
         │
         ▼
   Global Model
         │
         ▼
 Send Global Model
 back to clients
         │
         ▼
   Next FL Round
```

---

# 🎯 Key Features

| Feature               | Description                                            |
| --------------------- | ------------------------------------------------------ |
| 🔐 Privacy-Preserving | Raw network traffic never leaves the client            |
| 🤝 Federated Learning | Multiple organizations collaboratively train one model |
| ⚡ FedAvg              | Uses Flower's Federated Averaging strategy             |
| 🧠 PyTorch IDS        | Lightweight neural network for intrusion detection     |
| 🌐 FastAPI            | Backend REST API                                       |
| 📊 React Dashboard    | Interactive monitoring and visualization               |
| 🏢 Non-IID Data       | Each organization has a different attack distribution  |
| 📈 Model Comparison   | Local vs Centralized vs Federated training             |
| 🧪 Live Prediction    | Test network-flow samples through the dashboard        |
| 📁 Batch Prediction   | Predict multiple flows using CSV upload                |

---

# 🧠 Machine Learning Model

FedShield uses a lightweight PyTorch neural network:

```text
Input Features
      │
      ▼
┌─────────────┐
│   Linear    │
│   64 units  │
└──────┬──────┘
       │
      ReLU
       │
       ▼
┌─────────────┐
│   Linear    │
│   32 units  │
└──────┬──────┘
       │
      ReLU
       │
       ▼
┌─────────────┐
│   Linear    │
│   16 units  │
└──────┬──────┘
       │
      ReLU
       │
       ▼
┌─────────────┐
│ Output Layer │
└─────────────┘
```

The model predicts traffic classes such as:

```text
Normal
DoS
PortScan
BruteForce
Botnet
WebAttack
```

---

# 🔄 Federated Learning Process

FedShield simulates **5 independent organizations**.

Each organization:

1. Keeps its own traffic data locally.
2. Receives the current global model.
3. Trains the model locally.
4. Sends model parameters/updates to the federation.
5. Does **not** send its raw network traffic.
6. Receives the new global model.

### Example

```text
Round 1

Client 1 ──┐
Client 2 ──┤
Client 3 ──┼──► FedAvg ──► Global Model
Client 4 ──┤
Client 5 ──┘

             ↓

Round 2

Client 1 ◄── Global Model
Client 2 ◄── Global Model
Client 3 ◄── Global Model
Client 4 ◄── Global Model
Client 5 ◄── Global Model

             ↓

        Local Training

             ↓

       Updated Weights

             ↓

            FedAvg
```

The prototype runs:

* **5 clients**
* **8 federated rounds**
* **2 local epochs per round**

---

# 🏢 Simulated Organizations

```text
             FEDSHIELD FEDERATION

       ┌───────────────┐
       │ Organization 1│
       │ Local Traffic │
       └───────┬───────┘
               │
               │
┌──────────────▼──────────────┐
│                             │
│       FEDAVG SERVER         │
│                             │
│     Global IDS Model        │
│                             │
└──────────────┬──────────────┘
               │
       ┌───────┼───────┐
       │       │       │
       ▼       ▼       ▼
     Org 2   Org 3   Org 4
                       │
                       ▼
                     Org 5
```

The dataset is intentionally **non-IID** so that organizations do not all have identical attack distributions.

---

# 📊 Model Comparison

FedShield evaluates three approaches:

```text
                  ┌─────────────────┐
                  │   IDS Training  │
                  └────────┬────────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
     Local Only       Centralized       Federated
          │                │                │
     Each client       All data       Local data +
     trains alone      pooled          FedAvg
          │                │                │
          └────────────────┼────────────────┘
                           ▼
                   Performance Metrics
```

### Metrics

The project evaluates:

* Accuracy
* Precision
* Recall
* F1 Score
* False Positive Rate (FPR)
* False Negative Rate (FNR)
* Confusion Matrix

Results are generated into:

```text
backend/results/

├── local_only.json
├── centralized.json
└── federated.json
```

---

# 🧪 Interactive Prediction

The React dashboard includes a **Live Prediction Tester**.

You can select example network traffic:

```text
┌─────────────────────────────────┐
│       LIVE PREDICTION TESTER    │
├─────────────────────────────────┤
│                                 │
│  Traffic Type:                  │
│                                 │
│  [ Normal       ▼ ]             │
│                                 │
│  ┌───────────────────────────┐  │
│  │      PREDICT TRAFFIC      │  │
│  └───────────────────────────┘  │
│                                 │
│  Prediction: NORMAL             │
│  Confidence: 94.2%              │
│  Severity: LOW                  │
│                                 │
└─────────────────────────────────┘
```

Available presets include:

* 🟢 Normal
* 🔴 DoS
* 🟠 Port Scan
* 🟡 Brute Force

---

# 🌐 API

The backend is built using **FastAPI**.

## Health Check

```http
GET /api/health
```

Example:

```bash
curl http://127.0.0.1:8000/api/health
```

---

## Get Model Results

```http
GET /api/results/summary
```

Example:

```bash
curl http://127.0.0.1:8000/api/results/summary
```

Returns metric blocks for:

```text
local_only
centralized
federated
```

---

## Predict a CSV

```http
POST /api/predict/csv
```

The CSV should contain the same feature columns used by the model.

`Label` and `client_id` are not required for prediction.

Example:

```bash
curl -X POST \
  http://127.0.0.1:8000/api/predict/csv \
  -F "file=@traffic.csv"
```

---

# 🗂️ Project Structure

```text
fedshield/
│
├── backend/
│   │
│   ├── data/
│   │   ├── generate_dataset.py
│   │   ├── client_1.csv
│   │   ├── client_2.csv
│   │   ├── client_3.csv
│   │   ├── client_4.csv
│   │   ├── client_5.csv
│   │   └── full_dataset.csv
│   │
│   ├── federated/
│   │   ├── client.py
│   │   └── run_federated.py
│   │
│   ├── model.py
│   ├── preprocessing.py
│   ├── evaluation.py
│   ├── train_local.py
│   ├── train_centralized.py
│   ├── api.py
│   │
│   ├── results/
│   │   ├── local_only.json
│   │   ├── centralized.json
│   │   └── federated.json
│   │
│   └── models/
│       ├── centralized_model.pt
│       └── federated_global_model.pt
│
└── frontend/
    │
    ├── src/
    │   ├── App.jsx
    │   ├── api.js
    │   ├── presets.js
    │   │
    │   └── components/
    │       ├── FederationMap.jsx
    │       ├── RoundsChart.jsx
    │       ├── ComparisonChart.jsx
    │       ├── ClientRoster.jsx
    │       ├── ConfusionMatrix.jsx
    │       └── PredictionPanel.jsx
    │
    └── ...
```

---

# ⚙️ Technology Stack

```text
┌─────────────────────────────────────┐
│             FEDSHIELD               │
├─────────────────────────────────────┤
│                                     │
│  Frontend                           │
│  ├── React                          │
│  └── Vite                           │
│                                     │
│  Backend                            │
│  ├── Python                         │
│  └── FastAPI                        │
│                                     │
│  Machine Learning                   │
│  ├── PyTorch                        │
│  └── Scikit-learn / preprocessing   │
│                                     │
│  Federated Learning                 │
│  └── Flower                         │
│                                     │
│  Data                               │
│  └── CIC-IDS2017-compatible schema  │
│                                     │
└─────────────────────────────────────┘
```

---

# 📦 Requirements

Before starting, install:

* **Python 3.10+**
* **Node.js 18+**
* **npm**

Python dependencies are pinned in:

```text
backend/requirements.txt
```

---

# 🚀 Installation & Setup

<details>
<summary><b>1️⃣ Install Backend Dependencies</b></summary>

```bash
cd backend
pip install -r requirements.txt
```

</details>

<details>
<summary><b>2️⃣ Generate Dataset</b></summary>

The prototype includes a synthetic dataset generator.

```bash
cd backend/data

python generate_dataset.py \
    --n-clients 5 \
    --rows-per-client 4000

cd ..
```

This generates:

```text
client_1.csv
client_2.csv
client_3.csv
client_4.csv
client_5.csv
full_dataset.csv
```

</details>

<details>
<summary><b>3️⃣ Train Local Models</b></summary>

```bash
python train_local.py
```

Output:

```text
results/local_only.json
```

</details>

<details>
<summary><b>4️⃣ Train Centralized Model</b></summary>

```bash
python train_centralized.py
```

Output:

```text
results/centralized.json
models/centralized_model.pt
```

</details>

<details>
<summary><b>5️⃣ Run Federated Learning</b></summary>

```bash
python -m federated.run_federated
```

This launches the Flower FedAvg simulation.

Output:

```text
results/federated.json
models/federated_global_model.pt
```

Configuration:

```text
Clients:        5
Rounds:         8
Local epochs:   2
Aggregation:    FedAvg
```

</details>

<details>
<summary><b>6️⃣ Start FastAPI Backend</b></summary>

```bash
uvicorn api:app --reload --port 8000
```

Check the API:

```bash
curl http://127.0.0.1:8000/api/health
```

</details>

<details>
<summary><b>7️⃣ Start React Dashboard</b></summary>

Open another terminal:

```bash
cd frontend

npm install
npm run dev
```

Then open the URL printed by Vite.

Usually:

```text
http://localhost:5173
```

The dashboard connects to:

```text
http://127.0.0.1:8000
```

---

# 📊 Dashboard

The React dashboard provides an interactive view of the federation.

```text
┌──────────────────────────────────────────────────┐
│                 🛡️ FEDSHIELD                     │
├──────────────────────────────────────────────────┤
│                                                  │
│  FEDERATION STATUS             CLIENTS           │
│  ● ACTIVE                       5 / 5             │
│                                                  │
├──────────────────────────────────────────────────┤
│                                                  │
│              FEDERATION MAP                      │
│                                                  │
│       🏢 Org 1 ─────┐                            │
│       🏢 Org 2 ─────┤                            │
│       🏢 Org 3 ─────┼──► 🌐 FedAvg               │
│       🏢 Org 4 ─────┤                            │
│       🏢 Org 5 ─────┘                            │
│                                                  │
├──────────────────────────────────────────────────┤
│                                                  │
│       📈 FEDERATED LEARNING ROUNDS               │
│                                                  │
│       Accuracy / Loss / F1 over rounds           │
│                                                  │
├──────────────────────────────────────────────────┤
│                                                  │
│       📊 MODEL COMPARISON                        │
│                                                  │
│       Local │ Centralized │ Federated            │
│                                                  │
├──────────────────────────────────────────────────┤
│                                                  │
│       🧪 LIVE INTRUSION TESTER                   │
│                                                  │
│       Normal | DoS | PortScan | BruteForce       │
│                                                  │
└──────────────────────────────────────────────────┘
```

---

# ⚠️ Dataset Disclaimer

## Important

This prototype was developed in a **sandboxed environment without network access to Kaggle or the University of New Brunswick dataset servers**.

Therefore, the actual CIC-IDS2017 CSV files could not be downloaded during development.

Instead, FedShield includes:

```text
backend/data/generate_dataset.py
```

which generates a **synthetic flow-based dataset**.

The synthetic dataset:

* follows a practical subset of the CIC-IDS2017 flow feature schema
* contains approximately 22 flow-level features
* includes duration, packet counts, byte rates, packet rates, IAT statistics and flag counts
* simulates multiple attack classes
* introduces class overlap and noise
* creates non-IID client distributions
* distributes data across 5 simulated organizations

---

# 📌 Attack Classes

```text
                    Network Traffic
                          │
             ┌────────────┴────────────┐
             │                         │
          Normal                    Attacks
                                       │
              ┌────────────┬───────────┼───────────┐
              │            │           │           │
             DoS       PortScan    BruteForce   Botnet
                                                   │
                                               WebAttack
```

---

# 📈 Are the Metrics Real?

**Yes — within the synthetic dataset.**

All reported:

* Accuracy
* Precision
* Recall
* F1
* FPR
* FNR
* Confusion matrices

are computed from actual model predictions.

They are **not manually fabricated**.

However:

> ⚠️ These metrics should **not** be interpreted as performance claims on real CIC-IDS2017 traffic.

They represent performance on the included synthetic dataset.

---

# 🔄 Using the Real CIC-IDS2017 Dataset

To replace the synthetic data with the real dataset:

### Step 1 — Download

Download the **MachineLearningCSV** flow files from the University of New Brunswick CIC-IDS2017 dataset page.

### Step 2 — Place the files

```text
backend/data/raw/
```

### Step 3 — Create a loader

Map the real dataset columns to the features expected by:

```text
backend/data/generate_dataset.py
```

or update the `FEATURES` list to match the real dataset.

### Step 4 — Create client partitions

Split the data into:

```text
client_1.csv
client_2.csv
client_3.csv
client_4.csv
client_5.csv
```

Possible partitioning strategies:

```text
Source IP
    ↓
Network / organization
    ↓
Client

OR

Day
    ↓
Traffic period
    ↓
Client

OR

Artificial non-IID partition
```

### Step 5 — Retrain

The remaining pipeline can stay unchanged:

```text
Preprocessing
      ↓
PyTorch Model
      ↓
Local Training
      ↓
FedAvg
      ↓
Evaluation
      ↓
FastAPI
      ↓
React Dashboard
```

---

# 🔒 Privacy Model

The most important privacy property of FedShield is:

```text
              CLIENT

       ┌───────────────────┐
       │ Raw Network Data  │
       │                   │
       │ IPs               │
       │ Packets           │
       │ Bytes             │
       │ Flow Statistics   │
       └─────────┬─────────┘
                 │
                 │ stays here
                 ▼
          Local Training
                 │
                 ▼
          Model Parameters
                 │
                 │ shared
                 ▼
            FedAvg Server
```

### Raw data:

❌ Not transmitted

### Model updates:

✅ Transmitted

### Global model:

✅ Distributed back to clients

---

# ⚠️ Current Limitations

This is an **MVP research prototype**, not a production security system.

| Area                       | Current Implementation   |
| -------------------------- | ------------------------ |
| Dataset                    | Synthetic                |
| Clients                    | Simulated on one machine |
| Aggregation                | FedAvg                   |
| Differential Privacy       | Not implemented          |
| Secure Aggregation         | Not implemented          |
| Malicious Client Detection | Not implemented          |
| Robust Aggregation         | Not implemented          |
| Real-Time Traffic          | Not implemented          |
| Explainable AI             | Not implemented          |
| Client Trust Scoring       | Not implemented          |

---

# 🔮 Future Roadmap

```text
                    FEDSHIELD 2.0
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
 Differential       Secure            Robust
   Privacy        Aggregation       Aggregation
        │                │                │
        └────────────────┼────────────────┘
                         │
                         ▼
                 Malicious Client
                    Detection
                         │
                         ▼
                  Client Trust
                    Scoring
                         │
                         ▼
                  Explainable AI
                         │
                         ▼
                Real-Time Detection
```

Potential extensions:

* 🔐 Differential Privacy
* 🔒 Secure Aggregation
* 🛡️ Malicious Client Detection
* ⚖️ Robust FL Aggregation
* 🔎 Explainable AI
* 📡 Real-Time Traffic Simulation
* ⭐ Client Trust Scoring
* 🌍 Deployment across real organizations

---

# 🏆 Why Federated Learning for IDS?

Traditional centralized IDS:

```text
Organization 1 ──┐
Organization 2 ──┤
Organization 3 ──┼──► Central Server
Organization 4 ──┤       │
Organization 5 ──┘       ▼
                    Centralized Dataset
```

This creates privacy and data-sharing concerns.

FedShield instead uses:

```text
Organization 1 ──► Local Training ──┐
Organization 2 ──► Local Training ──┤
Organization 3 ──► Local Training ──┼──► FedAvg
Organization 4 ──► Local Training ──┤
Organization 5 ──► Local Training ──┘
```

### The result

> **Collaborative intelligence without centralized raw network traffic.**

---

# 🧪 Reproducibility

Running:

```bash
python generate_dataset.py
```

followed by the training scripts regenerates the dataset and models.

Training is intentionally stochastic because model initialization and data-loader shuffling do not use fixed seeds.

Therefore:

```text
Run 1 → F1 = X
Run 2 → F1 = Y
Run 3 → F1 = Z
```

Small variations are expected.

For a research-grade experiment, deterministic seeds can be introduced later.

---

# 👨‍💻 Demo Flow

For a project demonstration, use this sequence:

```text
1. Open React Dashboard
          ↓
2. Show 5 Organizations
          ↓
3. Start / demonstrate Federation
          ↓
4. Show FedAvg rounds
          ↓
5. Show model metrics
          ↓
6. Compare Local vs Centralized vs Federated
          ↓
7. Open Live Prediction Tester
          ↓
8. Send DoS / PortScan sample
          ↓
9. Show predicted attack + confidence
          ↓
10. Explain that raw data remained local
```

---

# 💡 One-Line Project Explanation

> **FedShield is a privacy-preserving federated learning IDS that enables multiple organizations to collaboratively detect network attacks without sharing their raw network traffic.**

---

# 🛠️ Built With

**Frontend**

React • Vite

**Backend**

Python • FastAPI

**Machine Learning**

PyTorch

**Federated Learning**

Flower • FedAvg

**Dataset**

Synthetic CIC-IDS2017-compatible flow data

---

# 📜 Project Status

```text
████████████████████████░░  MVP

✅ Federated Learning
✅ FedAvg
✅ PyTorch IDS
✅ Non-IID Data
✅ Local Training
✅ Centralized Baseline
✅ Federated Baseline
✅ Evaluation Metrics
✅ FastAPI
✅ React Dashboard
✅ Live Prediction
⬜ Differential Privacy
⬜ Secure Aggregation
⬜ Real CIC-IDS2017
⬜ Real-Time Traffic
⬜ Explainable AI
```

---

## 🛡️ FedShield

**Private data. Collaborative intelligence. Smarter intrusion detection.**
## 👥 Team FedShield

| 👤 Team Member |
|---|
| **Ajitesh D** |
| **Kaushik Raaghav B** |
| **Adhwaith SS** |
| **Sumyugtha M** |
| **Dharshini S** |
| **Prateeka R** |

### 🤝 Team Mission

> Building a privacy-preserving intrusion detection system where organizations
> can collaboratively learn from network threats without sharing their raw data.
