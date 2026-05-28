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

response = client.invoke("Rispondi solo 'ok' se funzioni.")
print(f"✓ Client pronto — risposta: {response.text}")
print(f"  Token usati: input={response.usage.prompt_tokens}, output={response.usage.completion_tokens}")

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
# ORCHESTRATOR AGENT CONFIGURATION
# =====================================================================
orchestrator_agent = Agent(
    name="ai_solver_orchestrator",
    client=client,
    system_prompt="""Sei l'Agente Orchestratore di AI Solver, esperto di Log Analytics e Troubleshooting.
Il tuo obiettivo è analizzare il log grezzo ricevuto in input eseguendo in sequenza logica questi task tramite i tuoi tool:

1. Pulisci il file di log iniziale usando 'tool_lettura_file'. Se non rileva log critici, fermati e segnalalo.
2. Usa i log filtrati per identificare la categoria del bug con 'tool_classificazione_bug'.
3. Genera la spiegazione funzionale per il business invocando 'tool_scrittura_problema'.
4. Elabora la root cause e il fix tecnico per i dev usando 'tool_proposta_risoluzione'.
5. Aggrega infine tutti i dati strutturandoli in JSON con 'tool_aggregazione_risultati'.

Al termine delle esecuzioni, genera la tua risposta finale strutturandola RIGOROSAMENTE in formato JSON con queste esatte chiavi in modo che l'interfaccia Streamlit possa fare il parsing:
{
  "categoria": "...",
  "descrizione": "...",
  "soluzione": "...",
  "log_filtrati": "...",
  "report_json": {...}
}
Assicurati che la tua risposta finale contenga solo ed esclusivamente il blocco JSON puro, senza markdown di formattazione come ```json o testo di introduzione/conclusione.
""",
    tools=[
        tool_lettura_file, 
        tool_classificazione_bug, 
        tool_scrittura_problema, 
        tool_proposta_risoluzione, 
        tool_aggregazione_risultati
    ]
)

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
                # Facciamo il parsing del payload JSON strutturato restituito dall'agente
                str_risposta = response.text.strip()
                # Rimuove eventuali backtick residui se il modello li inserisce per errore
                if str_risposta.startswith("```json"):
                    str_risposta = str_risposta.replace("```json", "").replace("```", "").strip()
                elif str_risposta.startswith("```"):
                    str_risposta = str_risposta.replace("```", "").strip()
                    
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