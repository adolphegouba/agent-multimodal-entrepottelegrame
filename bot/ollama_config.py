import ollama
import requests
import json
from typing import Dict, Optional

class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.client = ollama.Client(host=base_url)
        self.available_models = self._get_available_models()
    
    def _get_available_models(self) -> list:
        """Récupère les modèles disponibles"""
        try:
            response = self.client.list()
            return [model['name'] for model in response['models']]
        except:
            return []
    
    def is_available(self) -> bool:
        """Vérifie si Ollama est disponible"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def get_recommended_model(self) -> str:
        """Retourne le meilleur modèle disponible"""
        preferred_models = [
            "llama3.1", "llama3", "mistral", "codellama", "llama2"
        ]
        
        for model in preferred_models:
            if any(model in available_model for available_model in self.available_models):
                return model
        
        return self.available_models[0] if self.available_models else None

# Instance globale
ollama_client = OllamaClient()