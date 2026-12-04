# ===== 1. Importer les bibliothÃ¨ques =====
import os
from typing import Literal

from fastapi import FastAPI
import mlflow
import mlflow.sklearn
import pandas as pd
from pydantic import BaseModel

# ===== 2. CrÃ©er l'application =====
# Le titre s'affiche dans la documentation interactive (/docs)
app = FastAPI(title="API Churn")

# ===== 3. Lire la configuration dans les variables d'environnement =====
# Rien n'est Ã©crit Â« en dur Â» : le mÃªme code fonctionne sur le poste,
# dans un conteneur seul, ou dans Docker Compose. Seules les variables changent.
# os.getenv("NOM", "valeur") renvoie la valeur dÃ©finie ou la valeur par dÃ©faut.
TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
MODEL_URI = os.getenv("MODEL_URI", "models:/churn-model@champion")

# ===== 4. Charger le champion UNE SEULE FOIS, au dÃ©marrage =====
# MODEL_URI peut Ãªtre une adresse du Registry (models:/...) ou un simple dossier
mlflow.set_tracking_uri(TRACKING_URI)
model = mlflow.sklearn.load_model(MODEL_URI)
print(f"ModÃ¨le chargÃ© depuis : {MODEL_URI}")


# ===== 5. DÃ©crire les donnÃ©es attendues (validÃ©es automatiquement) =====
class Client(BaseModel):
    age: int
    salaire: float
    abonnement: Literal["Basique", "Standard", "Premium"]
    anciennete: float
    consommation: float


# ===== 6. Route /health : vÃ©rifier que l'API est en vie =====
@app.get("/health")
def health():
    return {"status": "ok"}


# ===== 7. Route /predict : recevoir un client, renvoyer la prÃ©diction =====
@app.post("/predict")
def predict(client: Client):
    # a) Transformer le client reÃ§u en DataFrame d'une seule ligne
    ligne = pd.DataFrame([client.model_dump()])

    # b) One-hot encoding : convertir les variables catÃ©gorielles en indicatrices (0/1)
    ligne = pd.get_dummies(ligne)

    # c) Aligner les colonnes avec celles de l'entraÃ®nement (ordre identique, 0 si absente)
    ligne = ligne.reindex(columns=model.feature_names_in_, fill_value=0)

    # d) PrÃ©dire : 1 = part (churn), 0 = reste
    resultat = int(model.predict(ligne)[0])

    return {
        "churn": resultat,
        "message": "Le client va partir" if resultat == 1 else "Le client reste",
    }