# 🛡️ FedShield

### Federated Learning–Based Network Intrusion Detection System

**FedShield** is a privacy-preserving Network Intrusion Detection System (IDS) prototype that uses **Federated Learning (FL)** to collaboratively train an intrusion detection model across multiple simulated organizations without sharing their raw network-traffic data.

> 🔐 **Core idea:** Data stays with each organization. Only model weight updates are exchanged.

---

## 👥 Team FedShield

| # | Team Member           | Role            |
| - | --------------------- | --------------- |
| 1 | **Ajitesh D**         | ⭐ **Team Lead** |
| 2 | **Kaushik Raaghav B** | Team Member     |
| 3 | **Adhwaith SS**       | Team Member     |
| 4 | **Sumyugtha M**       | Team Member     |
| 5 | **Dharshini S**       | Team Member     |
| 6 | **Prateeka R**        | Team Member     |

### 🤝 Team Mission

> **Building a privacy-preserving intrusion detection system where organizations can collaboratively learn from network threats without sharing their raw network data.**

---

# 🚀 Project Overview

Traditional intrusion detection systems often require organizations to send network traffic to a centralized server for training.

FedShield takes a different approach.

### Traditional IDS

```text
Organization 1 ──┐
Organization 2 ──┤
Organization 3 ──┼──► Central Server
Organization 4 ──┤       │
Organization 5 ──┘       ▼
                     Raw Dataset
```

### FedShield

```text
Organization 1 ──► Local Training ──┐
Organization 2 ──► Local Training ──┤
Organization 3 ──► Local Training ──┼──► FedAvg
Organization 4 ──► Local Training ──┤
Organization 5 ──► Local Training ──┘
                                      │
                                      ▼
                                Global Model
```

> 🔐 **Raw network traffic never leaves the organization.**

Only model weight updates are exchanged.

---

# 🌐 System Architecture

```text
                         🛡️ FEDSHIELD
                              │
                              ▼
                    ┌───────────────────┐
                    │   Flower Server   │
                    │                   │
                    │      FedAvg       │
                    │                   │
                    │   Global Model    │
                    └─────────┬─────────┘
                              │
                    Global Model / Updates
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
 ┌─────────────┐       ┌─────────────┐       ┌─────────────┐
 │ Organization│       │ Organization│       │ Organization│
 │      1      │       │      2      │       │      3      │
 └──────┬──────┘       └──────┬──────┘       └──────┬──────┘
        │                     │                     │
        ▼                     ▼                     ▼
   Local Data            Local Data            Local Data
        │                     │                     │
        ▼                     ▼                     ▼
 Local Training          Local Training          Local Training
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              │
                     Model Weight Updates
                              │
                              ▼
                       ┌─────────────┐
                       │    FedAvg   │
                       │ Aggregation │
                       └──────┬──────┘
                              │
                              ▼
                       Updated Global
                           Model
```

---

# 🔄 How FedShield Works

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
       │ Only model updates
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
Back to Clients
         │
         ▼
   Next FL Round
```

### Federated Learning Steps

1. Each organization keeps its network traffic locally.
2. The global model is sent to each client.
3. Each client trains the model using its own local data.
4. Clients send only model weight updates.
5. Flower performs FedAvg aggregation.
6. A new global model is generated.
7. The updated model is distributed back to clients.
8. The process repeats for multiple rounds.

---

# 🎯 Key Features

| Feature               | Description                                            |
| --------------------- | ------------------------------------------------------ |
| 🔐 Privacy-Preserving | Raw network traffic remains on the client              |
| 🤝 Federated Learning | Multiple organizations collaboratively train one model |
| ⚡ FedAvg              | Uses Flower's Federated Averaging strategy             |
| 🧠 PyTorch IDS        | Lightweight neural network for intrusion detection     |
| 🌐 FastAPI            | REST API backend                                       |
| ⚛️ React Dashboard    | Interactive monitoring and visualization               |
| 🏢 Non-IID Data       | Organizations have different attack distributions      |
| 📈 Model Comparison   | Local vs Centralized vs Federated                      |
| 🧪 Live Prediction    | Test network-flow samples                              |
| 📁 Batch Prediction   | Predict multiple flows through CSV                     |

---

# 🧠 Machine Learning Model

FedShield uses a lightweight PyTorch neural network.

```text
                    Input Features
                          │
                          ▼
                  ┌──────────────┐
                  │ Linear Layer │
                  │   64 units   │
                  └──────┬───────┘
                         │
                        ReLU
                         │
                         ▼
                  ┌──────────────┐
                  │ Linear Layer │
                  │   32 units   │
                  └──────┬───────┘
                         │
                        ReLU
                         │
                         ▼
                  ┌──────────────┐
                  │ Linear Layer │
                  │   16 units   │
                  └──────┬───────┘
                         │
                        ReLU
                         │
                         ▼
                  ┌──────────────┐
                  │ Output Layer │
                  └──────┬───────┘
                         │
                         ▼
                  Attack Prediction
```

### Model Structure

```text
64 → 32 → 16 → Output
```

---

# 🦠 Attack Classes

FedShield supports the following traffic classes:

```text
                 Network Traffic
                       │
          ┌────────────┴────────────┐
          │                         │
       Normal                    Attacks
                                    │
          ┌─────────┬─────────┬─────┼─────────┐
          │         │         │     │         │
         DoS    PortScan  BruteForce Botnet WebAttack
```

### Classes

* 🟢 **Normal**
* 🔴 **DoS**
* 🟠 **PortScan**
* 🟡 **BruteForce**
* 🟣 **Botnet**
* 🔵 **WebAttack**

---

# 🏢 Simulated Organizations

FedShield simulates **5 independent organizations**.

```text
              🛡️ FEDSHIELD FEDERATION

     🏢 Organization 1
             │
             │
     🏢 Organization 2
             │
             │
     🏢 Organization 3 ──────► 🌐 FedAvg Server
             │                       │
     🏢 Organization 4               │
             │                       ▼
     🏢 Organization 5          Global Model
```

Each organization has its own local dataset.

The data is intentionally **non-IID**, meaning every organization can have a different distribution of attacks.

---

# 🔄 Federated Learning Configuration

| Parameter     |   Value |
| ------------- | ------: |
| Organizations |       5 |
| FL Rounds     |       8 |
| Local Epochs  |       2 |
| Aggregation   |  FedAvg |
| Framework     |  Flower |
| Model         | PyTorch |

### Example FL Round

```text
                    ROUND 1

       ┌───────────┐
       │ Client 1  │──────┐
       └───────────┘      │
                          │
       ┌───────────┐      │
       │ Client 2  │──────┤
       └───────────┘      │
                          │
       ┌───────────┐      ├──────► FedAvg
       │ Client 3  │──────┤
       └───────────┘      │
                          │
       ┌───────────┐      │
       │ Client 4  │──────┤
       └───────────┘      │
                          │
       ┌───────────┐      │
       │ Client 5  │──────┘
       └───────────┘
                          │
                          ▼
                    Global Model
```

---

# 📊 Model Comparison

FedShield compares three training approaches.

```text
                         IDS Training
                              │
             ┌────────────────┼────────────────┐
             │                │                │
             ▼                ▼                ▼
       Local Only        Centralized       Federated
             │                │                │
             ▼                ▼                ▼
      Each organization    All data       Local data
      trains separately    pooled         + FedAvg
             │                │                │
             └────────────────┼────────────────┘
                              │
                              ▼
                     Performance Metrics
```

### 1️⃣ Local Only

Each organization trains independently using only its own data.

### 2️⃣ Centralized

All organization data is pooled together and used to train a single model.

### 3️⃣ Federated

Organizations train locally and collaborate using FedAvg without sharing raw data.

---

# 📈 Evaluation Metrics

FedShield calculates:

* Accuracy
* Precision
* Recall
* F1 Score
* False Positive Rate (FPR)
* False Negative Rate (FNR)
* Confusion Matrix

Results are saved in:

```text
backend/results/

├── local_only.json
├── centralized.json
└── federated.json
```

---

# 🧪 Live Prediction Tester

The React dashboard includes an interactive traffic prediction panel.

```text
┌─────────────────────────────────────┐
│       🧪 LIVE PREDICTION TESTER     │
├─────────────────────────────────────┤
│                                     │
│ Traffic Type:                       │
│                                     │
│ [ Normal              ▼ ]           │
│                                     │
│ ┌─────────────────────────────────┐ │
│ │       🔍 PREDICT TRAFFIC        │ │
│ └─────────────────────────────────┘ │
│                                     │
│ Prediction: NORMAL                  │
│ Confidence: 94.2%                   │
│ Severity: LOW                       │
│                                     │
└─────────────────────────────────────┘
```

### Available Presets

```text
🟢 Normal
🔴 DoS
🟠 Port Scan
🟡 Brute Force
```

The dashboard sends the selected traffic features to the FastAPI backend and receives the prediction from the federated global model.

---

# 🌐 FastAPI Backend

The backend is implemented using **FastAPI**.

## Health Check

```http
GET /api/health
```

Run:

```bash
curl http://127.0.0.1:8000/api/health
```

---

## Model Results

```http
GET /api/results/summary
```

Run:

```bash
curl http://127.0.0.1:8000/api/results/summary
```

The response contains:

```text
local_only
centralized
federated
```

metric blocks.

---

# 📁 Batch CSV Prediction

FedShield supports batch prediction through:

```http
POST /api/predict/csv
```

Example:

```bash
curl -X POST \
  http://127.0.0.1:8000/api/predict/csv \
  -F "file=@traffic.csv"
```

The CSV should contain the same feature columns used by the model.

`Label` and `client_id` are not required for prediction.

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

# 🛠️ Technology Stack

| Layer                 | Technology                            |
| --------------------- | ------------------------------------- |
| 🎨 Frontend           | React                                 |
| ⚡ Build Tool          | Vite                                  |
| 🌐 Backend            | FastAPI                               |
| 🐍 Language           | Python                                |
| 🧠 ML Framework       | PyTorch                               |
| 🤝 Federated Learning | Flower                                |
| 📊 Visualization      | React Components                      |
| 📁 Dataset            | Synthetic CIC-IDS2017-compatible data |

---

# ⚙️ Requirements

Before starting, install:

* **Python 3.10+**
* **Node.js 18+**
* **npm**

Python dependencies are available in:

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

The synthetic dataset can be regenerated using:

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

```text
Clients:       5
Rounds:        8
Local epochs:  2
Aggregation:   FedAvg
```

Output:

```text
results/federated.json
models/federated_global_model.pt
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

Vite will display the local development URL.

Usually:

```text
http://localhost:5173
```

The dashboard communicates with:

```text
http://127.0.0.1:8000
```

---

# 📊 Interactive Dashboard

The dashboard provides:

```text
┌─────────────────────────────────────────────────────┐
│                    🛡️ FEDSHIELD                     │
├─────────────────────────────────────────────────────┤
│                                                     │
│  FEDERATION STATUS          CLIENTS                 │
│  ● ACTIVE                    5 / 5                   │
│                                                     │
├─────────────────────────────────────────────────────┤
│                                                     │
│              🌐 FEDERATION MAP                      │
│                                                     │
│   🏢 Org 1 ────────┐                                │
│   🏢 Org 2 ────────┤                                │
│   🏢 Org 3 ────────┼──► 🌐 FedAvg                   │
│   🏢 Org 4 ────────┤                                │
│   🏢 Org 5 ────────┘                                │
│                                                     │
├─────────────────────────────────────────────────────┤
│                                                     │
│              📈 FL ROUND PERFORMANCE                │
│                                                     │
│        Accuracy / Loss / F1 over rounds             │
│                                                     │
├─────────────────────────────────────────────────────┤
│                                                     │
│              📊 MODEL COMPARISON                    │
│                                                     │
│       Local │ Centralized │ Federated               │
│                                                     │
├─────────────────────────────────────────────────────┤
│                                                     │
│              🧪 LIVE PREDICTION                     │
│                                                     │
│       Normal | DoS | PortScan | BruteForce          │
│                                                     │
└─────────────────────────────────────────────────────┘
```

---

# 📡 Dataset

## ⚠️ Important Dataset Disclaimer

This prototype was developed in a **sandboxed environment without network access to Kaggle or the University of New Brunswick dataset servers**.

Therefore, the actual CIC-IDS2017 CSV files could not be downloaded during development.

Instead, FedShield includes:

```text
backend/data/generate_dataset.py
```

which generates a synthetic flow-based dataset.

---

# 🧬 Synthetic Dataset Design

The generator uses a practical subset of approximately **22 flow-level features** inspired by the CIC-IDS2017 schema.

The features include concepts such as:

* Flow duration
* Packet counts
* Byte counts
* Byte rates
* Packet rates
* Inter-arrival-time statistics
* Flag counts
* Other flow-level network statistics

The generator also introduces:

* Realistic class-conditional statistics
* Noise
* Class overlap
* Different attack distributions
* Non-IID client partitions

---

# 📈 Are the Metrics Real?

**Yes — for the synthetic dataset.**

All reported:

```text
Accuracy
Precision
Recall
F1
FPR
FNR
Confusion Matrix
```

values are calculated from actual model predictions.

They are **not manually fabricated**.

However:

> ⚠️ These metrics are not performance claims for real CIC-IDS2017 traffic.

They represent model performance on the synthetic dataset included with this prototype.

---

# 🔄 Replacing the Synthetic Dataset

The prototype can be adapted to real CIC-IDS2017 data.

<details>
<summary><b>Step 1 — Download CIC-IDS2017</b></summary>

Download the **MachineLearningCSV** flow files from the University of New Brunswick CIC-IDS2017 dataset page.

</details>

<details>
<summary><b>Step 2 — Place CSV Files</b></summary>

Place the downloaded files inside:

```text
backend/data/raw/
```

</details>

<details>
<summary><b>Step 3 — Create a Data Loader</b></summary>

Create a loader that reads the real CSV files and maps the columns to the features expected by:

```text
backend/data/generate_dataset.py
```

Alternatively, update the `FEATURES` list to match the real dataset columns.

</details>

<details>
<summary><b>Step 4 — Create Client Partitions</b></summary>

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
Organization
    ↓
Client
```

or:

```text
Day
    ↓
Traffic Period
    ↓
Client
```

or:

```text
Artificial Non-IID Partition
```

</details>

<details>
<summary><b>Step 5 — Retrain</b></summary>

The remaining pipeline can remain unchanged:

```text
Dataset
   ↓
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

</details>

---

# 🔐 Privacy Model

The main privacy principle of FedShield is:

```text
                     CLIENT

             ┌───────────────────┐
             │ Raw Network Data  │
             │                   │
             │ IP Information    │
             │ Packet Statistics │
             │ Byte Statistics   │
             │ Flow Statistics   │
             └─────────┬─────────┘
                       │
                       │ STAYS LOCAL
                       ▼
                 Local Training
                       │
                       ▼
                 Model Weights
                       │
                       │ SHARED
                       ▼
                  FedAvg Server
```

### Raw network traffic

❌ **Not transmitted**

### Model weight updates

✅ **Transmitted**

### Global model

✅ **Returned to clients**

---

# ⚠️ What's Real vs. Simplified?

FedShield is an MVP/research prototype.

## ✅ Real Components

The following components are implemented:

* Federated Averaging using Flower
* PyTorch model
* Local training loops
* Non-IID data partitioning
* Preprocessing pipeline
* Evaluation metrics
* FastAPI backend
* React dashboard
* Federated global model
* Live prediction pipeline

## ⚠️ Simplifications

| Component                  | Current Implementation |
| -------------------------- | ---------------------- |
| Dataset                    | Synthetic              |
| FL Clients                 | Simulated processes    |
| Deployment                 | Single machine         |
| Differential Privacy       | Not implemented        |
| Secure Aggregation         | Not implemented        |
| Malicious Client Detection | Not implemented        |
| Robust Aggregation         | Not implemented        |
| Real-Time Traffic          | Not implemented        |
| Explainable AI             | Not implemented        |
| Client Trust Scoring       | Not implemented        |

---

# 🔮 Future Roadmap

```text
                       FEDSHIELD 2.0
                            │
             ┌──────────────┼──────────────┐
             │              │              │
             ▼              ▼              ▼
       Differential     Secure          Robust
          Privacy     Aggregation     Aggregation
             │              │              │
             └──────────────┼──────────────┘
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

### Planned Features

* 🔐 Differential Privacy
* 🔒 Secure Aggregation
* 🛡️ Malicious Client Detection
* ⚖️ Robust Aggregation
* 🔎 Explainable AI
* 📡 Real-Time Traffic Simulation
* ⭐ Client Trust Scoring
* 🌍 Deployment across real organizations
* 🧠 Advanced IDS models

---

# 🏆 Why Federated Learning for IDS?

A centralized IDS requires organizations to potentially share sensitive network data.

FedShield avoids this requirement.

### Centralized Approach

```text
Organization ──► Raw Data ──► Central Server
                                │
                                ▼
                         Train Global Model
```

### Federated Approach

```text
Organization ──► Local Data
                       │
                       ▼
                 Local Training
                       │
                       ▼
                 Model Updates
                       │
                       ▼
                    FedAvg
                       │
                       ▼
                 Global Model
                       │
                       ▼
                 Back to Clients
```

### Key Advantage

> **Organizations can collaboratively improve intrusion detection while keeping their raw network traffic local.**

---

# 🧪 Reproducibility

Running the dataset generator and training scripts regenerates the complete pipeline.

```bash
python generate_dataset.py

python train_local.py

python train_centralized.py

python -m federated.run_federated
```

Training is stochastic because model initialization and data-loader shuffling are not fixed with deterministic seeds.

Therefore, small differences between runs are expected.

```text
Run 1 → Metric A
Run 2 → Metric B
Run 3 → Metric C
```

This is normal for machine-learning training.

---

# 🎬 Recommended Demo Flow

For a hackathon/judge demonstration:

```text
       START
         │
         ▼
   Open Dashboard
         │
         ▼
 Show 5 Organizations
         │
         ▼
 Show Federation Map
         │
         ▼
 Show FedAvg Rounds
         │
         ▼
 Show Model Metrics
         │
         ▼
 Compare 3 Models
         │
         ▼
 Open Live Prediction
         │
         ▼
 Select DoS / PortScan
         │
         ▼
 Show Prediction
         │
         ▼
 Explain Privacy
         │
         ▼
        END
```

### Suggested Explanation to Judges

> **"Each organization trains the IDS model using its own network traffic. Instead of sending the raw traffic to a central server, only the model updates are shared. Flower's FedAvg aggregates these updates into a global model, which is then sent back to the organizations. This allows collaborative threat intelligence while preserving data locality."**

---

# 💡 One-Line Project Explanation

> 🛡️ **FedShield is a privacy-preserving federated learning IDS that enables multiple organizations to collaboratively detect network attacks without sharing their raw network traffic.**

---

# 👥 Team

## Team FedShield

| # | 👤 Member             | Role            |
| - | --------------------- | --------------- |
| 1 | **Ajitesh D**         | ⭐ **Team Lead** |
| 2 | **Kaushik Raaghav B** | Team Member     |
| 3 | **Adhwaith SS**       | Team Member     |
| 4 | **Sumyugtha M**       | Team Member     |
| 5 | **Dharshini S**       | Team Member     |
| 6 | **Prateeka R**        | Team Member     |

---

# 🛡️ FedShield

### **Private Data. Collaborative Intelligence. Smarter Intrusion Detection.**

> **Train together. Share knowledge, not data.**

### 👑 Team Lead

**Ajitesh D**
