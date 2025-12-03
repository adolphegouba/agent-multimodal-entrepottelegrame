import json
import re
import logging
import random
from typing import Dict
from ollama_config import ollama_client

logger = logging.getLogger(__name__)

class OllamaEnhancedAgent:
    """Agent avec intelligence conversationnelle"""
    
    def __init__(self):
        self.ollama_available = ollama_client.is_available()
        self.model_name = ollama_client.get_recommended_model() if self.ollama_available else None
        
        # Base de données des produits
        self.products_db = self._initialize_products_db()
        
        print(f"🧠 Agent conversationnel - Ollama: {self.ollama_available}")
    
    def _initialize_products_db(self) -> Dict:
        """Base de données des produits"""
        return {
            'ELEC001': {
                'nom': 'Smartphone Samsung Galaxy S23',
                'quantite': 45,
                'emplacement': 'A-01-15',
                'zone': 'Zone A - Électronique',
                'description': 'Smartphone Android haut de gamme'
            },
            'ELEC002': {
                'nom': 'iPhone 15 Pro',
                'quantite': 32,
                'emplacement': 'A-01-16',
                'zone': 'Zone A - Électronique',
                'description': 'Smartphone Apple avec puce A17 Pro'
            },
            'ELEC003': {
                'nom': 'Casque Audio Sony WH-1000XM5',
                'quantite': 28,
                'emplacement': 'A-02-08',
                'zone': 'Zone A - Électronique',
                'description': 'Casque antibruit haute qualité'
            },
            'MEN001': {
                'nom': 'Aspirateur Dyson V11',
                'quantite': 15,
                'emplacement': 'B-03-12',
                'zone': 'Zone B - Électroménager',
                'description': 'Aspirateur balai sans fil'
            },
            'ALIM001': {
                'nom': 'Café Arabica Premium 1kg',
                'quantite': 120,
                'emplacement': 'C-05-03',
                'zone': 'Zone C - Alimentation',
                'description': 'Grains de café 100% Arabica'
            }
        }
    
    def process_message(self, text: str) -> Dict:
        """Traite le message avec intelligence conversationnelle"""
        try:
            cleaned_text = text.strip().lower()
            
            print(f"💬 Message: '{text}'")
            
            # 1. Détection d'intention conversationnelle
            if any(word in cleaned_text for word in ['salut', 'bonjour', 'hello', 'coucou']):
                return self._handle_greeting(text)
            
            if any(phrase in cleaned_text for phrase in ["je m'appelle", "mon nom est", "je suis"]):
                return self._handle_introduction(text)
            
            if any(word in cleaned_text for word in ['merci', 'thanks']):
                return self._handle_thanks()
            
            # 2. Recherche de produits
            reference_match = re.search(r'[A-Z]{2,5}\d{2,5}', text.upper())
            if reference_match:
                ref = reference_match.group()
                if ref in self.products_db:
                    return self._handle_product_search(ref)
                else:
                    return {
                        'success': False,
                        'message': f"❌ Produit `{ref}` non trouvé.\n\n💡 Références: ELEC001, ELEC002, ELEC003, MEN001, ALIM001"
                    }
            
            # 3. Recherche par nom
            for ref, product in self.products_db.items():
                if any(word in cleaned_text for word in product['nom'].lower().split()):
                    return self._handle_product_search(ref)
            
            # 4. Statistiques
            if any(word in cleaned_text for word in ['statistique', 'stats', 'combien', 'total']):
                return self._handle_statistics()
            
            # 5. Aide
            if any(word in cleaned_text for word in ['aide', 'help', 'que peux-tu']):
                return self._handle_help()
            
            # 6. Utiliser Ollama pour le reste
            if self.ollama_available and self.model_name:
                return self._process_with_ollama(text)
            else:
                return self._handle_unknown(text)
                
        except Exception as e:
            logger.error(f"❌ Erreur: {e}")
            return {'success': False, 'message': "❌ Désolé, erreur technique."}
    
    def _handle_greeting(self, text: str) -> Dict:
        """Gère les salutations"""
        responses = [
            "👋 Bonjour ! Je suis votre assistant d'entrepôt intelligent. Comment puis-je vous aider ?",
            "👋 Salut ! Je suis là pour vous aider avec la gestion de l'entrepôt. Que souhaitez-vous faire ?",
            "👋 Hello ! Assistant entrepôt à votre service. Comment puis-je vous assister aujourd'hui ?"
        ]
        
        response = random.choice(responses)
        
        return {'success': True, 'message': response}
    
    def _handle_introduction(self, text: str) -> Dict:
        """Gère les présentations"""
        # Extraire le nom
        name_patterns = [
            r"je m'appelle ([^.?!]*)",
            r"mon nom est ([^.?!]*)", 
            r"je suis ([^.?!]*)"
        ]
        
        user_name = ""

        for pattern in name_patterns:
            match = re.search(pattern, text.lower())
            if match:
                user_name = match.group(1).strip().title()
                break
        
        if user_name:
            response = f"👋 Enchanté {user_name} ! Je suis votre assistant d'entrepôt.\n\nQue souhaitez-vous faire ? Recherche de produits, statistiques, ou autre chose ?"
        else:
            response = "👋 Enchanté ! Je suis votre assistant d'entrepôt.\n\nComment puis-je vous aider ?"
        
        return {'success': True, 'message': response}
    
    def _handle_thanks(self) -> Dict:
        """Gère les remerciements"""
        responses = [
            "😊 De rien ! N'hésitez pas si vous avez d'autres questions.",
            "😊 Je suis là pour ça ! Autre chose ?",
            "😊 Avec plaisir ! Besoin d'autre chose ?"
        ]
        
        response = random.choice(responses)
        
        return {'success': True, 'message': response}
    
    def _handle_product_search(self, reference: str) -> Dict:
        """Gère la recherche de produits"""
        product = self.products_db[reference]
        
        response = f"""📦 **{product['nom']}** ({reference})

📍 **Emplacement:** {product['emplacement']}
📊 **Stock:** {product['quantite']} unités
🏷️ **Zone:** {product['zone']}

{product['description']}

💡 _Allez à l'emplacement {product['emplacement']}_"""
        
        return {'success': True, 'message': response}
    
    def _handle_statistics(self) -> Dict:
        """Gère les statistiques"""
        total_products = len(self.products_db)
        total_stock = sum(p['quantite'] for p in self.products_db.values())
        
        response = f"""📊 **STATISTIQUES ENTREPÔT**

📦 **Produits différents:** {total_products}
📈 **Stock total:** {total_stock} unités

🏷️ **Catégories:**
• Électronique: 3 produits
• Électroménager: 1 produit  
• Alimentation: 1 produit

_Base mise à jour en temps réel_"""
        
        return {'success': True, 'message': response}
    
    def _handle_help(self) -> Dict:
        """Gère les demandes d'aide"""
        response = """🤖 **COMMENT PUIS-JE VOUS AIDER ?**

🔍 **RECHERCHE PRODUITS:**
• "ELEC001", "MEN001"
• "smartphone", "aspirateur", "café"
• "Je cherche le produit ABC123"

📊 **INFORMATIONS:**
• "Statistiques"
• "Stock total"

💬 **CONVERSATION:**
• "Bonjour"
• "Je m'appelle [nom]"
• "Merci"

🎯 **Parlez-moi naturellement !**"""
        
        return {'success': True, 'message': response}
    
    def _handle_unknown(self, text: str) -> Dict:
        """Gère les messages non compris"""
        response = f"""🤖 Je n'ai pas bien compris: "{text}"

💡 **Je peux vous aider avec:**

• 🔍 **Recherche produits** (ELEC001, smartphone, etc.)
• 📊 **Statistiques** entrepôt
• 💬 **Conversation** naturelle

💬 **Essayez:**
• "Bonjour, je m'appelle [votre nom]"
• "Je cherche ELEC001"
• "Statistiques du stock"

Quel est votre besoin ?"""
        
        return {'success': True, 'message': response}
    
    def _process_with_ollama(self, text: str) -> Dict:
        """Utilise Ollama pour les requêtes complexes"""
        try:
            system_prompt = """Tu es un assistant conversationnel spécialisé dans la gestion d'entrepôt.
Sois amical, naturel et utile. Réponds en français avec des emojis si pertinent."""
            
            user_prompt = f"Utilisateur: {text}\n\nContexte: Assistant entrepôt\nRéponse:"
            
            response = ollama_client.client.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            ollama_response = response['message']['content']
            
            return {'success': True, 'message': ollama_response, 'source': 'ollama'}
            
        except Exception as e:
            print(f"❌ Erreur Ollama: {e}")
            return self._handle_unknown(text)  # CORRECTION: Pas de point à la fin !