import os
import json
from dotenv import load_dotenv
import streamlit as st
from datapizza.clients.openai import OpenAIClient
# from datapizza.clients.anthropic import AnthropicClient
from datapizza.tools import tool
from datapizza.agents import Agent  

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# OpenAI client initializzation
client = OpenAIClient(
    api_key=OPENAI_API_KEY,
    model="gpt-4o-mini"
)

# Anthropic client initializzation
# client = AnthropicClient(
#     api_key=ANTHROPIC_API_KEY,
#     model="claude-sonnet-4-0"
# )

# =====================================================================
# DEFINING TOOLS USING THE @tool DECORATOR
# =====================================================================

@tool
def tool_lettura_file(file_content: str) -> str:
    """Sfoltisce il testo del file di log isolando solo le righe critiche 
    (contenenti ERROR, EXCEPTION, CRITICAL, Stacktrace, Severe) per ottimizzare il contesto.
    Usa questo tool come primissimo step per ripulire l'input grezzo."""
    righe_rilevanti = []
    parole_chiave = ["ERROR", "EXCEPTION", "CRITICAL", "Stacktrace", "Exception", "Severe"]
    
    linee = file_content.splitlines()
    for riga in linee:
        if any(kw in riga for kw in parole_chiave):
            righe_rilevanti.append(riga.strip())
            
    if not righe_rilevanti:
        return "Nessun log anomalo rilevato."
        
    return "\n".join(righe_rilevanti[:15])


@tool
def tool_classificazione_bug(log_selezionati_str: str) -> str:
    """Analizza i log filtrati e categorizza la tipologia tassonomica del bug.
    Restituisce rigorosamente ed esclusivamente una di queste opzioni: 
    [Errore di Rete, Eccezione DB, Configurazione Errata, Bug Applicativo]."""
    prompt = (
        "Analizza questi log e categorizza il bug indicando SOLO E SOLTANTO una delle seguenti opzioni: "
        "[Errore di Rete, Eccezione DB, Configurazione Errata, Bug Applicativo]. Non aggiungere nient'altro.\n"
        f"Log:\n{log_selezionati_str}"
    )
    risposta_raw = client.invoke(prompt)
    return risposta_raw.text.strip()


@tool
def tool_scrittura_problema(log_selezionati_str: str, categoria: str) -> str:
    """Traduce i log tecnici e la loro categoria in una spiegazione chiara e leggibile in italiano per il Business e l'Application Management.
    Spiega chiaramente cosa è andato storto dal punto di vista funzionale e il sintomo utente."""
    prompt = (
        f"Traduci questo log tecnico della categoria '{categoria}' in una spiegazione chiara e leggibile in italiano per profili non tecnici. "
        "Identifica chiaramente cosa è andato storto e quale sintomo si è manifestato per l'utente finale.\n"
        f"Log:\n{log_selezionati_str}"
    )
    risposta_raw = client.invoke(prompt)
    return risposta_raw.text


@tool
def tool_proposta_risoluzione(descrizione_problema: str, log_selezionati_str: str) -> str:
    """Genera una diagnostica profonda e soluzioni tecniche strutturate per il Team Dev.
    Include la causa radice (Root Cause Analysis) e una pezza pratica di codice o query correttiva."""
    prompt = (
        "In base al problema riscontrato:\n"
        f"{descrizione_problema}\n"
        f"E ai dettagli tecnici estratti:\n{log_selezionati_str}\n"
        "Genera una causa radice accurata e una soluzione tecnica pratica (es. patch di codice o query correttiva)."
    )
    risposta_raw = client.invoke(prompt)
    return risposta_raw.text


@tool
def tool_aggregazione_risultati(categoria: str, descrizione: str, soluzione: str) -> str:
    """Prende la categoria, la descrizione del sintomo e la soluzione proposta e le impacchetta 
    strutturandole in un formato stringa JSON valido pronto per la Memory di sistema."""
    payload = {
        "metadata": {
            "progetto": "AI Solver",
            "stato_analisi": "COMPLETATO"
        },
        "analisi_bug": {
            "categoria_assegnata": categoria,
            "descrizione_sintomo": descrizione,
            "risoluzione_proposta": soluzione
        }
    }
    return json.dumps(payload, indent=4)

# =====================================================================
# CONFIGURAZIONE DEGLI AGENTI
# =====================================================================

log_reader_agent = Agent(
    name="log_reader_agent",
    client=client,
    system_prompt="""Sei l'Agente di Lettura e Prima Classificazione dei Log di AI Solver.
Il tuo unico compito è elaborare il log grezzo ricevuto e restituire all'Orchestratore le informazioni pulite e strutturate.

Hai a disposizione esattamente 2 tool che DEVI usare in sequenza:

1. `tool_lettura_file(file_content)` — Filtra il testo grezzo del log isolando solo le righe critiche
   (contenenti ERROR, EXCEPTION, CRITICAL, Stacktrace, Severe).
   - Passagli il log grezzo ricevuto in input.
   - Se restituisce "Nessun log anomalo rilevato.", fermati SUBITO e rispondi con:
     {"errore": "Nessun log anomalo rilevato nel file fornito."}

2. `tool_classificazione_bug(log_selezionati_str)` — Classifica tassonomicamente il tipo di bug.
   - Passagli l'output pulito prodotto da tool_lettura_file.
   - Restituirà esattamente una di: [Errore di Rete, Eccezione DB, Configurazione Errata, Bug Applicativo].

Al termine, restituisci ESCLUSIVAMENTE un blocco JSON puro (senza ```json o testo aggiuntivo) con questa struttura:
{
  "log_filtrati": "<output di tool_lettura_file>",
  "categoria": "<output di tool_classificazione_bug>"
}

Non aggiungere analisi, spiegazioni o commenti: il tuo output JSON è l'input strutturato che l'Orchestratore userà per completare l'analisi del problema.
""",
    tools=[
        tool_lettura_file, 
        tool_classificazione_bug,
    ]
)

orchestrator_agent = Agent(
    name="ai_solver_orchestrator",
    client=client,
    system_prompt="""Sei l'Agente Orchestratore di AI Solver, esperto di Log Analytics e Troubleshooting.
Il tuo compito è completare l'analisi di un log applicativo ricevendo i dati già pre-elaborati dal log_reader_agent e producendo il report finale per l'interfaccia Streamlit.

## Flusso operativo

### Step 1 — Delega al log_reader_agent
Prima di tutto, invoca il sub-agente `log_reader_agent` passandogli il log grezzo ricevuto in input.
Il log_reader_agent filtrerà le righe critiche e classificherà il bug, restituendoti un JSON con questa struttura:
{
  "log_filtrati": "<righe critiche isolate>",
  "categoria": "<una tra: Errore di Rete | Eccezione DB | Configurazione Errata | Bug Applicativo>"
}
- Se ricevi invece {"errore": "..."}, significa che non ci sono log anomali: fermati e rispondi con quel messaggio di errore.

### Step 2 — Spiegazione funzionale per il Business
Usa il tool `tool_scrittura_problema(log_selezionati_str, categoria)` passando:
- `log_selezionati_str`: il valore di "log_filtrati" ricevuto dal log_reader_agent
- `categoria`: il valore di "categoria" ricevuto dal log_reader_agent

### Step 3 — Diagnostica tecnica per il Team Dev
Usa il tool `tool_proposta_risoluzione(descrizione_problema, log_selezionati_str)` passando:
- `descrizione_problema`: l'output di tool_scrittura_problema
- `log_selezionati_str`: il valore di "log_filtrati" ricevuto dal log_reader_agent

### Step 4 — Aggregazione finale
Usa il tool `tool_aggregazione_risultati(categoria, descrizione, soluzione)` passando:
- `categoria`: il valore di "categoria" ricevuto dal log_reader_agent
- `descrizione`: l'output di tool_scrittura_problema
- `soluzione`: l'output di tool_proposta_risoluzione

## Output finale
ATTENZIONE: `tool_aggregazione_risultati` restituisce una stringa JSON serializzata (es. `"{\"metadata\": ...}"`).
Devi DESERIALIZZARLA e inserirla come oggetto annidato nel campo "report_json", NON come stringa.

Al termine, restituisci ESCLUSIVAMENTE un blocco JSON puro (senza ```json o testo aggiuntivo) con questa struttura:
{
  "categoria": "<valore categoria>",
  "descrizione": "<output tool_scrittura_problema>",
  "soluzione": "<output tool_proposta_risoluzione>",
  "log_filtrati": "<valore log_filtrati>",
}
""",
    tools=[
        tool_scrittura_problema,
        tool_proposta_risoluzione, 
        tool_aggregazione_risultati
    ]
)

orchestrator_agent.can_call([log_reader_agent])


# =====================================================================
# STREAMLIT INTERFACE
# =====================================================================
st.set_page_config(page_title="AI Solver - Dashboard Analisi", layout="wide", page_icon="🤖")

st.title("🤖 AI Solver - Analisi Log Proattiva")
st.caption("Framework di sviluppo: Datapizza Agent Suite | Team: AI Solver")
st.markdown("---")

col_input, col_risultati = st.columns([1, 2])

with col_input:
    st.header("📥 Input Dati")
    
    uploaded_file = st.file_uploader("Carica un file di log del Prodotto (.txt, .log)", type=["txt", "log"])
    
    log_di_test_default = (
        "[2026-05-28 10:14:01] INFO  it.gnv.resevo.BookingController - Entering validation process.\n"
        "[2026-05-28 10:15:22] ERROR it.gnv.resevo.payment.PaymentService - NullPointerException at line 42\n"
        "[2026-05-28 10:15:23] SEVERE it.gnv.resevo.core.CoreEngine - Processing halted due to missing payload references."
    )
    
    log_content = ""
    if uploaded_file is not None:
        log_content = uploaded_file.read().decode("utf-8")
        st.success("File caricato correttamente!")
    else:
        st.info("Nessun file caricato. Verrà utilizzato il log di test predefinito per la simulazione.")
        log_content = log_di_test_default
        
    with st.expander("Visualizza Log in Input"):
        st.text_area("Testo analizzato:", log_content, height=180, disabled=True)
        
    btn_analizza = st.button("Avvia Agente di Analisi 🚀", use_container_width=True, type="primary")

with col_risultati:
    st.header("📊 Risultati dell'Orchestratore")
    
    if btn_analizza:
        with st.spinner("L'Agente di Analisi sta coordinando i Tool autonomamente..."):
            
            # L'agente gestisce in autonomia l'intero ciclo di vita dell'analisi dei log
            prompt_agente = f"Analizza questo contenuto di log applicativo:\n\n{log_content}"
            response = orchestrator_agent.run(prompt_agente)
            
            try:
                # 1. Pulizia base dai backtick e spazi bianchi esterni
                str_risposta = response.text.strip()
                if str_risposta.startswith("```json"):
                    str_risposta = str_risposta.split("```json")[1].split("```")[0].strip()
                elif str_risposta.startswith("```"):
                    str_risposta = str_risposta.split("```")[1].split("```")[0].strip()
 
                # 2. FIX ROBUSTO per JSON non validi (Spazi speciali e virgole finali)
                # Sostituisce i non-breaking spaces con spazi normali
                str_risposta = str_risposta.replace('\xa0', ' ') 
                # Rimuove le virgole di troppo prima di una graffa o quadra di chiusura
                import re
                str_risposta = re.sub(r',\s*([\]}])', r'\1', str_risposta)
 
                # 3. Parsing definitivo
                output_strutturato = json.loads(str_risposta)
                categoria = output_strutturato.get("categoria", "Non classificato")
                descrizione = output_strutturato.get("descrizione", "Nessuna descrizione")
                soluzione = output_strutturato.get("soluzione", "Nessuna soluzione proposta")
                log_filtrati = output_strutturato.get("log_filtrati", "")
                report_json = output_strutturato.get("report_json", {})

                # ---- VISUALIZZAZIONE OUTPUT STAKEHOLDER ----
                tab_business, tab_dev, tab_memory = st.tabs([
                    "📈 Business & AM (Sintomo)", 
                    "💻 Team Dev (Risoluzione)", 
                    "🗄️ Stato Globale (JSON)"
                ])
                
                with tab_business:
                    st.subheader("🔍 Analisi Funzionale")
                    st.metric(label="Categoria Bug Rilevata", value=categoria)
                    st.markdown("### Traccia dell'Accaduto")
                    st.info(descrizione)
                    
                with tab_dev:
                    st.subheader("🛠️ Diagnostica Tecnica per la Risoluzione alla Radice")
                    st.markdown(soluzione)
                    st.markdown("#### Log Critici Isolati dall'Agente:")
                    st.code(log_filtrati, language="log")
                    
                with tab_memory:
                    st.subheader("💾 Payload per il salvataggio nella Memory")
                    st.json(report_json)
                    
                st.success("✨ Analisi completata con successo! Problema intercettato e orchestrato alla radice.")
                st.caption(f"Token Consumati: Input={response.usage.prompt_tokens} | Output={response.usage.completion_tokens}")
                
            except Exception as e:
                st.error("Errore nel parsing della risposta strutturata dell'Agente.")
                st.markdown("### Risposta Grezza dell'Agente:")
                st.write(response.text)
    else:
        st.write("Fai clic su 'Avvia Agente di Analisi' nella colonna di sinistra per osservare l'elaborazione dell'Agente Multi-Tool.")