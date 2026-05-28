# 🤖 AI Solver - Analisi Log Proattiva

AI Solver è un'applicazione basata su **Streamlit** e guidata da un **Agente Intelligente Orchestratore** sviluppato tramite la **Datapizza Agent Suite**. 

Il sistema è progettato per automatizzare il flusso di Troubleshooting e Incident Management. Ricevendo in input un file di log applicativo grezzo (es. dump di produzione, stack trace Java/Spring Boot), l'agente seleziona ed esegue autonomamente una catena di tool specializzati per pulire i dati, classificare l'anomalia, tradurre il bug in linguaggio business ed elaborare una patch tecnica per il team di sviluppo.

---

## 🛠️ Architettura e Descrizione del Progetto

L'applicazione non implementa una pipeline lineare rigida, ma si affida alle capacità di pianificazione (reasoning) di un **Orchestrator Agent**. L'agente analizza il contesto e ha accesso ai seguenti tool custom (decorati con `@tool`):

1. **`tool_lettura_file`**: Ingestione e riduzione del rumore. Isola solo le righe critiche (`ERROR`, `EXCEPTION`, `SEVERE`) ottimizzando la context window del modello.
2. **`tool_classificazione_bug`**: Classificazione tassonomica deterministica. Assegna il bug a una categoria fissa (`Errore di Rete`, `Eccezione DB`, `Configurazione Errata`, `Bug Applicativo`).
3. **`tool_scrittura_problema`**: Traduzione funzionale. Genera una spiegazione in italiano focalizzata sui sintomi percepiti dall'utente, pensata per il Business e l'Application Management (AM).
4. **`tool_proposta_risoluzione`**: Diagnostica profonda. Genera l'analisi della causa radice (RCA) e propone una soluzione tecnica pratica (es. patch di codice o query SQL).
5. **`tool_aggregazione_risultati`**: Serializzazione. Impacchetta l'intero stato dell'analisi in un payload JSON strutturato, pronto per essere salvato all'interno di un sistema di Memory a lungo termine.

---

## 📦 Dipendenze del Progetto

Il prototipo richiede le seguenti dipendenze principali (incluse nel file `requirements.txt`):

* **`python-dotenv`** -> Gestione sicura delle variabili d'ambiente e delle chiavi API.
* **`streamlit`** -> Interfaccia utente interattiva e frontend della dashboard.
* **`datapizza`** -> Core SDK per la gestione dell'OpenAIClient, del decorator `@tool` e del modulo `Agent`.
* **`openai`** -> Driver di backend per la comunicazione con i modelli della famiglia GPT.

---

## 🚀 Istruzioni per Eseguire il Prototipo

### 1. Clonare il repository e accedere alla cartella
```bash
git clone [https://github.com/tuo-team/ai-solver.git](https://github.com/tuo-team/ai-solver.git)
cd ai-solver
```

### 2. Installare le dipendenze presenti nel file requirements.txt

### 3. Configurare le variabili d'ambiente
#### Inserire nel file .env la propria OpenAi Key

### 4. Avviare l'applicativo
#### Lanciare il server di stremalit tramite il comando:
```bash
python -m streamlit run .\main.py
```