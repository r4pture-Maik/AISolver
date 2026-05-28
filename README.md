# 🤖 AI Solver - Proactive Log Analysis

AI Solver is an application based on **Streamlit** and powered by an **Intelligent Orchestration Agent** developed using the **Datapizza Agent Suite**. 
The system is designed to automate the troubleshooting and incident management workflow. Upon receiving a raw application log file (e.g., production dump, Java/Spring Boot stack trace) as input, the agent autonomously selects and executes a chain of specialized tools to clean the data, classify the anomaly, translate the bug into business language, and generate a technical patch for the development team.

---

### 👥 The Agent Team

1. **`log_reader_agent` (Operational Sub-Agent)**: Dedicated to the front-line processing. It ingests the raw log file, isolates relevant lines from background noise, and executes the taxonomic classification of the issue.
2. **`ai_solver_orchestrator` (Orchestrator Agent)**: The core brain of the system. It coordinates the overall lifecycle of the analysis, delegates the initial data pre-processing to the `log_reader_agent`, enriches the context by translating it for non-technical stakeholders, and structures the final payload.

## 🛠️ Architecture and Project Description

The application does not implement a rigid linear pipeline, but relies on the reasoning capabilities of an **Orchestrator Agent**. The agent analyzes the context and has access to the following custom tools (annotated with `@tool`):

1. **`tool_file_reading`**: Ingestion and noise reduction. It isolates only critical lines (`ERROR`, `EXCEPTION`, `SEVERE`) by optimizing the model’s context window.
2. **`tool_classificazione_bug`**: Deterministic taxonomic classification. Assigns the bug to a fixed category (`Network Error`, `DB Exception`, `Incorrect Configuration`, `Application Bug`).
3. **`tool_scrittura_problema`**: Functional translation. Generates an explanation in Italian focused on the symptoms perceived by the user, designed for Business and Application Management (AM).
4. **`tool_proposta_risoluzione`**: In-depth diagnostics. Generates a root cause analysis (RCA) and proposes a practical technical solution (e.g., code patch or SQL query).
5. **`tool_aggregation_results`**: Serialization. Packages the entire analysis status into a structured JSON payload, ready to be saved within a long-term memory system.

---

## 📦 Project Dependencies

The prototype requires the following main dependencies (listed in the `requirements.txt` file):

* **`python-dotenv`** -> Secure management of environment variables and API keys.
* **`streamlit`** -> Interactive user interface and dashboard frontend.
* **`datapizza`** -> Core SDK for managing the OpenAIClient, the `@tool` decorator, and the `Agent` module.
* **`openai`** -> Backend driver for communicating with GPT family models.

---

## 🚀 Instructions for Running the Prototype

### 1. Clone the repository and navigate to the folder
```bash
git clone [https://github.com/r4pture-Maik/AISolver.git](https://github.com/r4pture-Maik/AISolver.git)
cd LoggIA
```

### 2. Install the dependencies listed in the requirements.txt file

### 3. Configure the environment variables
#### Enter your OpenAI Key in the .env file

### 4. Start the application
#### Launch the Streamlit server using the command:
```bash
python -m streamlit run .\main.py
```

## 🚀 Demo
### Screen 1
![Testo alternativo](screenshots/screenshot1.png)
### Screen 2
![Testo alternativo](screenshots/screenshot2.png)