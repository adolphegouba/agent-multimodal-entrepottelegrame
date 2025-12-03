import ollama
import json
import re
import logging
from typing import Dict, List, Optional
from ollama_config import ollama_client

logger = logging.getLogger(__name__)

class OllamaEnhancedAgent:
    """Agent utilisant Ollama pour la compréhension du langage naturel"""
    
    def __init__(self):
        self.ollama_available = ollama_client.is_available()
        self.model_name = ollama_client.get_recommended_model() if self.ollama_available else None
        
        # Base de données des produits
        self.products_db = self._initialize_products_db()
        
        print(f"🤖 Agent Ollama initialisé - Modèle: {self.model_name} - Disponible: {self.ollama_available}")
    
    def _initialize_products_db(self) -> Dict:
        """Initialise la base de données des produits"""
        return {
            'ELEC001': {
                'nom': 'Smartphone Samsung Galaxy S23',
                'reference': 'ELEC001',
                'quantite': 45,
                'emplacement': 'A-01-15',
                'zone': 'Zone A - Électronique',
                'categorie': 'Électronique',
                'description': 'Smartphone Android haut de gamme avec écran 6.1 pouces'
            },
            'ELEC002': {
                'nom': 'iPhone 15 Pro',
                'reference': 'ELEC002',
                'quantite': 32,
                'emplacement': 'A-01-16',
                'zone': 'Zone A - Électronique',
                'categorie': 'Électronique',
                'description': 'Smartphone Apple avec puce A17 Pro'
            },
            'ELEC003': {
                'nom': 'Casque Audio Sony WH-1000XM5',
                'reference': 'ELEC003',
                'quantite': 28,
                'emplacement': 'A-02-08',
                'zone': 'Zone A - Électronique',
                'categorie': 'Électronique',
                'description': 'Casque antibruit haute qualité'
            },
            'MEN001': {
                'nom': 'Aspirateur Dyson V11',
                'reference': 'MEN001',
                'quantite': 15,
                'emplacement': 'B-03-12',
                'zone': 'Zone B - Électroménager',
                'categorie': 'Électroménager',
                'description': 'Aspirateur balai sans fil haute performance'
            },
            'ALIM001': {
                'nom': 'Café Arabica Premium 1kg',
                'reference': 'ALIM001',
                'quantite': 120,
                'emplacement': 'C-05-03',
                'zone': 'Zone C - Alimentation',
                'categorie': 'Alimentation',
                'description': 'Grains de café 100% Arabica origine Brésil'
            }
        }
    
    def process_message(self, text: str) -> Dict:
        """Traite le message avec Ollama ou fallback"""
        try:
            # Nettoyer le texte
            cleaned_text = text.strip()
            
            # Si Ollama est disponible, l'utiliser
            if self.ollama_available and self.model_name:
                return self._process_with_ollama(cleaned_text)
            else:
                # Fallback vers l'agent simple
                return self._process_with_fallback(cleaned_text)
                
        except Exception as e:
            logger.error(f"❌ Erreur traitement message: {e}")
            return self._get_error_response()
    
    def _process_with_ollama(self, text: str) -> Dict:
        """Traite le message avec Ollama"""
        try:
            # Prompt optimisé pour la gestion d'entrepôt
            system_prompt = """Tu es un assistant intelligent spécialisé dans la gestion d'entrepôt. 
Tu aides les opérateurs à trouver des produits, connaître les stocks et gérer l'inventaire.

TÂCHES PRINCIPALES:
1. RECHERCHE PRODUIT: Trouver où se trouve un produit, son stock, sa référence
2. STATISTIQUES: Donner des infos sur le stock total, l'occupation
3. CONSEIL EMPLACEMENT: Aider à trouver où ranger de nouveaux produits

FORMAT DE RÉPONSE:
- Sois concis et précis
- Utilise des emojis appropriés
- Donne les références produits quand possible
- Si tu ne sais pas, demande plus de précisions

Réponds toujours en français."""
            
            user_prompt = f"""
Utilisateur: {text}

Contexte entrepôt - Produits disponibles:
{json.dumps(list(self.products_db.values()), ensure_ascii=False, indent=2)}

Ta réponse (en français, concise, avec emojis si pertinent):
"""
            
            response = ollama_client.client.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={"temperature": 0.3}
            )
            
            ollama_response = response['message']['content']
            
            return {
                'success': True,
                'message': ollama_response,
                'source': 'ollama'
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur Ollama: {e}")
            return self._process_with_fallback(text)
    
    def _process_with_fallback(self, text: str) -> Dict:
        """Fallback sans Ollama"""
        text_lower = text.lower()
        
        # Recherche par référence
        reference_match = re.search(r'[A-Z]{2,5}\d{2,5}', text.upper())
        if reference_match:
            ref = reference_match.group()
            if ref in self.products_db:
                product = self.products_db[ref]
                return {
                    'success': True,
                    'message': self._format_product_response(product, ref),
                    'source': 'fallback'
                }
        
        # Recherche par nom
        for ref, product in self.products_db.items():
            if any(word in text_lower for word in product['nom'].lower().split()):
                return {
                    'success': True,
                    'message': self._format_product_response(product, ref),
                    'source': 'fallback'
                }
        
        # Réponse générique
        return {
            'success': True,
            'message': self._get_generic_response(text),
            'source': 'fallback'
        }
    
    def _format_product_response(self, product: Dict, reference: str) -> str:
        """Formate la réponse produit"""
        return f"""📦 **{product['nom']}** ({reference})

📍 **Emplacement:** {product['emplacement']}
📊 **Stock:** {product['quantite']} unités
🏷️ **Zone:** {product['zone']}

{product.get('description', '')}"""
    
    def _get_generic_response(self, text: str) -> str:
        """Réponse générique"""
        return f"""🤖 **Assistant Entrepôt Intelligent**

Je comprends que vous cherchez: "{text}"

💡 **Je peux vous aider avec:**

🔍 **Recherche de produits:**
• Par référence: "ELEC001", "MEN001" 
• Par nom: "smartphone", "aspirateur", "café"

📊 **Informations stock:**
• "Statistiques entrepôt"
• "Stock total"

💬 **Posez-moi votre question en langage naturel !**"""
    
    def _get_error_response(self) -> Dict:
        """Réponse d'erreur"""
        return {
            'success': False,
            'message': "❌ Désolé, je rencontre des difficultés techniques.",
            'source': 'error'
        }