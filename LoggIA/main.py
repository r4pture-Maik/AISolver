
import os
from dotenv import load_dotenv
import streamlit as st
from datapizza.clients.google import GoogleClient

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY_AITHO")

client = GoogleClient(
    api_key=GEMINI_API_KEY,
    model="gemini-3.1-flash-lite-preview"
)


def tool_lettura_file(file_content: str) -> list:
    """
    TASK 1: Ingestione e pulizia dei log[cite: 11].
    Sfoltisce il testo isolando solo le righe critiche per ottimizzare il contesto[cite: 11].
    """
    righe_rilevanti = []
    parole_chiave = ["ERROR", "EXCEPTION", "CRITICAL", "Stacktrace", "Exception", "Severe"]
    
    linee = file_content.splitlines()
    for riga in linee:
        if any(kw in riga for kw in parole_chiave):
            righe_rilevanti.append(riga.strip())
            
    return righe_rilevanti

def tool_classificazione_bug(log_selezionati: list) -> str:
    """
    TASK 2: Classificazione Tassonomica tramite .invoke()[cite: 12].
    """
    if not log_selezionati:
        return "Nessun log anomalo rilevato"
        
    contesto_log = "\n".join(log_selezionati[:10])
    prompt = (
        "Analizza questi log e categorizza il bug indicando solo una delle seguenti opzioni: "
        "[Errore di Rete, Eccezione DB, Configurazione Errata, Bug Applicativo].\n"
        f"Log:\n{contesto_log}"
    )
    
    # Invocazione tramite client del framework Datapizza
    return client.invoke(prompt).strip()

def tool_scrittura_problema(log_selezionati: list, categoria: str) -> str:
    """
    TASK 3: Spiegazione funzionale del sintomo per Business e AM[cite: 13].
    """
    if not log_selezionati:
        return "Nessun dettaglio disponibile."
        
    contesto_log = "\n".join(log_selezionati[:10])
    prompt = (
        f"Traduci questo log tecnico della categoria '{categoria}' in una spiegazione chiara e leggibile in italiano. "
        "Identifica chiaramente cosa è andato storto e quale sintomo si è manifestato per l'utente.\n"
        f"Log:\n{contesto_log}"
    )
    
    return client.invoke(prompt)

def tool_proposta_risoluzione(descrizione_problema: str, log_tecnici: list) -> str:
    """
    TASK 4: Diagnostica e soluzioni strutturate per il Team Dev[cite: 14, 15].
    """
    contesto = "\n".join(log_tecnici[:5])
    prompt = (
        "In base al problema riscontrato:\n"
        f"{descrizione_problema}\n"
        f"E ai dettagli tecnici estratti:\n{contesto}\n"
        "Genera una causa radice e una soluzione tecnica pratica (es. patch di codice o query correttiva)."
    )
    
    return client.invoke(prompt)

def tool_aggregazione_risultati(categoria: str, descrizione: str, soluzione: str) -> dict:
    """
    TASK 5: Impacchettamento in formato JSON strutturato per la Memory[cite: 16].
    """
    return {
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

# =====================================================================
# INTERFACCIA STREAMLIT
# =====================================================================
st.set_page_config(page_title="AI Solver - Dashboard Analisi", layout="wide", page_icon="🤖")

st.title("🤖 AI Solver - Analisi Log Proattiva")
st.caption("Framework di sviluppo: Datapizza Agent Suite | Team: AI Solver [cite: 1]")
st.markdown("---")

# Layout principale a due colonne: Input a sinistra, Risultati a destra
col_input, col_risultati = st.columns([1, 2])

with col_input:
    st.header("📥 Input Dati")
    
    # Metodo di caricamento file log
    uploaded_file = st.file_uploader("Carica un file di log del Prodotto (.txt, .log)", type=["txt", "log"])
    
    # Stringa di log predefinita per facilitare i test immediati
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
        
    # Bottone di attivazione dell'Agente Orchestratore
    btn_analizza = st.button("Avvia Agente di Analisi 🚀", use_container_width=True, type="primary")

with col_risultati:
    st.header("📊 Risultati dell'Orchestratore")
    
    if btn_analizza:
        with st.spinner("L'Agente di Analisi sta coordinando i Tool..."):
            
            # --- 1. ESECUZIONE TOOL LETTURA (TASK 1) ---
            log_filtrati = tool_lettura_file(log_content)
            
            if not log_filtrati:
                st.warning("⚠️ Nessun log di errore o eccezione rilevato nel file.")
            else:
                # --- 2. ESECUZIONE TOOL CLASSIFICAZIONE (TASK 2) ---
                categoria = tool_classificazione_bug(log_filtrati)
                
                # --- 3. ESECUZIONE TOOL SCRITTURA PROBLEMA (TASK 3) ---
                descrizione = tool_scrittura_problema(log_filtrati, categoria)
                
                # --- 4. ESECUZIONE TOOL RISOLUZIONE (TASK 4) ---
                soluzione = tool_proposta_risoluzione(descrizione, log_filtrati)
                
                # --- 5. ESECUZIONE TOOL AGGREGAZIONE (TASK 5) ---
                report_json = tool_aggregazione_risultati(categoria, descrizione, soluzione)
                
                # ---- VISUALIZZAZIONE OUTPUT DIVISI PER STAKEHOLDER ----
                
                # Tab 1: Vista per il Business e Team AM (Sintomi e Categorie)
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
                    st.code("\n".join(log_filtrati), language="log")
                    
                with tab_memory:
                    st.subheader("💾 Payload per il salvataggio nella Memory")
                    st.json(report_json)
                    
                st.success("✨ Analisi completata con successo! Problema intercettato alla radice.")
    else:
        st.write("Fai clic su 'Avvia Agente di Analisi' nella colonna di sinistra per osservare l'elaborazione dei Tool.")