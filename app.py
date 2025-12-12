import streamlit as st
import plotly.graph_objects as go
from fpdf import FPDF
from datetime import datetime
import re

# --- 1. CONFIGURATION & CSS PREMIUM ---
st.set_page_config(page_title="Bilan Patrimonial Pro", page_icon="🏛️", layout="wide")

st.markdown("""
<style>
    /* Global */
    .stApp {background-color: #f8f9fa !important; color: #212529 !important;}
    h1, h2, h3, h4, p, li, label, div {color: #212529 !important; font-family: 'Segoe UI', sans-serif;}
    
    /* Cartes Questions */
    .question-card {
        background-color: #ffffff; padding: 25px; border-radius: 12px;
        border: 1px solid #e9ecef; margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.03);
    }
    .category-title {
        color: #0d6efd; font-weight: bold; text-transform: uppercase; font-size: 12px; letter-spacing: 1px; margin-bottom: 10px;
    }
    
    /* Sidebar Banques */
    .parrain-box {
        padding: 15px; border-radius: 8px; margin-bottom: 15px; text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05); transition: transform 0.2s;
    }
    .parrain-box:hover {transform: scale(1.02);}
    .bourso {background-color: #fff0f7 !important; border-left: 4px solid #d63384;}
    .fortuneo {background-color: #f0fdf4 !important; border-left: 4px solid #198754;}
    
    /* Boutons & Liens */
    .bank-link {
        display: block; margin-top: 8px; padding: 8px; border-radius: 6px;
        text-decoration: none; font-weight: 600; font-size: 13px; text-align: center;
    }
    .btn-bourso {background-color: #d63384 !important; color: white !important;}
    .btn-fortuneo {background-color: #198754 !important; color: white !important;}
    
    /* Bouton Principal */
    .stButton button {
        background: linear-gradient(135deg, #0d6efd 0%, #0a58ca 100%) !important;
        color: white !important; border: none; padding: 16px 32px; font-size: 18px; border-radius: 8px;
        box-shadow: 0 4px 15px rgba(13, 110, 253, 0.3); width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# --- 2. DONNÉES & PARRAINAGE ---
PARRAINAGE = {
    "Bourso": {"code": "GASA8477", "desc": "Compte courant + PEA (Frais 0€)", "url": "https://www.boursobank.com/"},
    "Fortuneo": {"code": "13528376", "desc": "Assurance Vie & Gestion Privée", "url": "https://www.fortuneo.fr/"}
}

# --- 3. FONCTIONS D'ANALYSE ---

def analyse_profil(phase, data):
    # Initialisation
    score_risque = 0 # Sur 100
    alloc = {}
    conseils = []
    nom_profil = ""
    
    # --- LOGIQUE JEUNE (CONSTRUCTION) ---
    if phase == "Jeune Actif (18-35 ans)":
        score_risque += data['horizon'] * 2
        score_risque += data['connaissance'] * 2
        score_risque += data['reaction'] * 3
        score_risque += data['revenus_stab'] * 2
        
        if data['projet_immo'] == "Oui, court terme":
            conseils.append("🏠 **Projet Immo** : Gardez votre apport en sécurité (Livret A/LDDS/LEP). N'investissez pas cet argent en bourse.")
            alloc = {"Cash/Apport": 60, "Fonds Euro": 20, "Actions (ETF)": 20}
            nom_profil = "Épargnant Prudent (Projet Immo)"
        else:
            if score_risque < 40:
                alloc = {"Livrets": 30, "Fonds Euro": 40, "Actions": 30}
                nom_profil = "Bâtisseur Prudent"
            elif score_risque < 75:
                alloc = {"Livrets": 10, "Actions (ETF World)": 70, "Crypto": 20}
                nom_profil = "Investisseur Offensif"
                conseils.append("📈 **Stratégie DCA** : Programmez un virement automatique mensuel vers votre PEA (ETF World).")
            else:
                alloc = {"Actions (ETF/Titres)": 60, "Crypto": 30, "Private Equity": 10}
                nom_profil = "Tête Brûlée (Growth)"
                
            if data['crypto_avis'] == "Convaincu":
                conseils.append("⚡ **Crypto** : Limitez-vous à 5-10% max de votre patrimoine total.")

        conseils.append("💎 **L'Incontournable** : Ouvrez un **PEA chez BoursoBank** dès maintenant (0% d'impôt sur les gains après 5 ans).")

    # --- LOGIQUE ACTIF (CONSOLIDATION) ---
    elif phase == "Vie Active (35-55 ans)":
        score_risque += data['horizon_retraite'] * 2
        score_risque += data['tolérance'] * 3
        
        besoin_defisc = False
        if data['impots'] in ["Tranche 30%", "Tranche 41% ou +"]:
            besoin_defisc = True
            conseils.append("⚖️ **Urgence Fiscale** : Votre TMI est élevée. Ouvrez un **PER** pour réduire vos impôts.")
            
        if data['proprietaire'] == "Non":
            conseils.append("🏠 **Résidence Principale** : C'est la priorité. Sécurisez votre apport.")
        
        if score_risque < 40:
            nom_profil = "Gestionnaire Bon Père de Famille"
            alloc = {"Fonds Euro": 50, "SCPI (Immo)": 40, "Actions": 10}
        elif score_risque < 70:
            nom_profil = "Stratège Équilibré"
            part_per = 20 if besoin_defisc else 0
            alloc = {"Fonds Euro": 30, "SCPI": 30, "Actions (PEA)": 40 - part_per}
            if besoin_defisc: alloc["PER (Actions)"] = 20
        else:
            nom_profil = "Investisseur Dynamique"
            alloc = {"Immo": 20, "Actions/PEA": 50, "Private Equity/Crypto": 30}

        conseils.append("🏦 **Banque** : Utilisez BoursoBank pour réduire les frais annuels.")
        conseils.append("💼 **Assurance Vie** : Privilégiez Fortuneo pour l'accès aux SCPI.")

    # --- LOGIQUE SENIOR (TRANSMISSION) ---
    elif phase == "Senior / Retraite (55+ ans)":
        score_risque += data['volatilite'] * 4
        
        if data['succession_prete'] == "Non":
            conseils.append("🎁 **Priorité Absolue** : Ouvrez une Assurance Vie avant vos 70 ans !")
        
        if data['besoin_revenus'] == "Oui":
            conseils.append("💶 **Rente** : Orientez votre capital vers des SCPI de rendement.")
            alloc_base = {"Fonds Euro": 40, "SCPI (Rente)": 50, "Actions": 10}
            nom_profil = "Rentier Serein"
        else:
            if score_risque > 50:
                conseils.append("🦁 **Transmission Dynamique** : Investissez en actions pour vos petits-enfants.")
                alloc_base = {"Fonds Euro": 40, "Actions Mondiales": 60}
                nom_profil = "Patriarche Audacieux"
            else:
                alloc_base = {"Fonds Euro": 80, "Unités de Compte": 20}
                nom_profil = "Protecteur du Capital"
        
        alloc = alloc_base

    return nom_profil, alloc, conseils

# --- 4. UI: QUESTIONNAIRE ---
def afficher_questions(phase):
    reponses = {}
    
    st.markdown(f"### 📋 Questionnaire : {phase}")
    st.caption("Répondez sincèrement pour une analyse précise.")
    
    c1, c2 = st.columns(2)
    
    if phase == "Jeune Actif (18-35 ans)":
        with c1:
            st.markdown('<div class="question-card"><div class="category-title">Situation</div>', unsafe_allow_html=True)
            reponses['revenus_stab'] = st.select_slider("Stabilité des revenus", options=[0, 5, 10], format_func=lambda x: {0:"Instable/Étudiant", 5:"Début de carrière", 10:"CDI/Stable"}[x])
            reponses['epargne'] = st.radio("Capacité d'épargne mensuelle", ["< 100€", "200-500€", "> 1000€"])
            st.markdown('</div>', unsafe_allow_html=True)
            st.markdown('<div class="question-card"><div class="category-title">Psychologie</div>', unsafe_allow_html=True)
            reponses['reaction'] = st.select_slider("Si
