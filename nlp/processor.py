import spacy
import re
from typing import Dict, List, Optional, Tuple
from database.models import SessionLocal, Produit, Emplacement, Zone

class NLPProcessor:
    def __init__(self):
        self.nlp = self._load_spacy_model()
        self._setup_intents()
    
    def _load_spacy_model(self):
        try:
            return spacy.load("fr_core_news_sm")
        except OSError:
            print("📥 Téléchargement du modèle spaCy français...")
            import subprocess
            import sys
            subprocess.check_call([sys.executable, "-m", "spacy", "download", "fr_core_news_sm"])
            return spacy.load("fr_core_news_sm")
    
    def _setup_intents(self):
        self.intents = {
            'recherche_produit': {
                'keywords': ['trouver', 'chercher', 'localiser', 'où est', 'position', 'emplacement', 'stock', 'disponible'],
                'response': '🔍 Recherche de produits'
            },
            'depot_nouveau_produit': {
                'keywords': ['déposer', 'nouveau produit', 'première entrée', 'arrivage nouveau', 'où mettre nouveau', 'ranger nouveau'],
                'response': '📦 Dépôt nouveau produit'
            },
            'reapprovisionnement': {
                'keywords': ['ranger', 'réapprovisionner', 'remettre en stock', 'où ranger', 'retour stock', 'ajouter stock', 'reappro'],
                'response': '🔄 Réapprovisionnement'
            },
            'statistique': {
                'keywords': ['statistique', 'total', 'nombre', 'quantité', 'combien', 'stock total'],
                'response': '📊 Statistiques entrepôt'
            },
            'aide': {
                'keywords': ['aide', 'help', 'comment', 'que peux-tu'],
                'response': 'ℹ️ Aide et informations'
            }
        }
    
    def detect_intent(self, text: str) -> Tuple[str, str]:
        text_lower = text.lower()
        
        for intent, data in self.intents.items():
            if any(keyword in text_lower for keyword in data['keywords']):
                return intent, data['response']
        
        return 'recherche_produit', '🔍 Recherche de produits'
    
    def extract_entities(self, text: str) -> Dict:
        doc = self.nlp(text)
        entities = {
            'produit': [],
            'reference': [],
            'categorie': [],
            'emplacement': [],
            'quantite': [],
            'zone': []
        }
        
        
        for ent in doc.ents:
            if ent.label_ in ['PRODUCT', 'ORG', 'MISC']:
                entities['produit'].append(ent.text)
            elif ent.label_ == 'LOC':
                if any(zone in ent.text.upper() for zone in ['ZONE', 'A', 'B', 'C', 'D']):
                    entities['zone'].append(ent.text)
                else:
                    entities['emplacement'].append(ent.text)
            elif ent.label_ in ['CARDINAL', 'QUANTITY']:
                entities['quantite'].append(ent.text)
        
        # Extraction des catégories depuis le texte
        category_keywords = {
            'électronique': ['smartphone', 'tablette', 'casque', 'électronique', 'electronique', 'high-tech'],
            'électroménager': ['aspirateur', 'machine', 'café', 'ménager', 'menager', 'electroménager'],
            'alimentation': ['café', 'thé', 'alimentaire', 'alimentation', 'boisson', 'grains'],
            'fragile': ['vase', 'cristal', 'fragile', 'décoration', 'luxe']
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                entities['categorie'].append(category)
                break
        
        reference_pattern = r'[A-Z]{2,5}\d{2,5}'
        entities['reference'] = re.findall(reference_pattern, text.upper())
        
        zone_pattern = r'zone\s+[A-D]|[A-D]\s*$'
        zones = re.findall(zone_pattern, text.upper())
        entities['zone'].extend([z.replace(' ', '') for z in zones])
        
        return entities
    
    def process_query(self, text: str) -> Dict:
        intent, intent_label = self.detect_intent(text)
        entities = self.extract_entities(text)
        
        return {
            'intent': intent,
            'intent_label': intent_label,
            'entities': entities,
            'original_text': text,
            'confidence': 0.9
        }

class QueryExecutor:
    def __init__(self):
        self.db_session = SessionLocal()
    
    def __del__(self):
        if hasattr(self, 'db_session'):
            self.db_session.close()
    
    def search_product(self, entities: Dict) -> List[Produit]:
        """Recherche des produits basée sur les entités"""
        try:
            query = self.db_session.query(Produit).join(Emplacement).join(Zone)
            
            # D'abord chercher par référence (priorité)
            if entities['reference']:
                query = query.filter(Produit.reference.in_(entities['reference']))
                results = query.limit(15).all()
                if results:  # Si on trouve par référence, on retourne directement
                    return results
            
            # Ensuite chercher par nom de produit (uniquement si pas de référence)
            if entities['produit']:
                product_names = entities['produit']
                conditions = []
                for name in product_names:
                    # Ignorer les références dans les noms de produits
                    if not re.match(r'[A-Z]{2,5}\d{2,5}', name):
                        conditions.append(Produit.nom.ilike(f"%{name}%"))
                        conditions.append(Produit.description.ilike(f"%{name}%"))
                if conditions:
                    query = query.filter(*conditions)
            
            if entities['categorie']:
                categories = entities['categorie']
                query = query.filter(Produit.categorie.in_(categories))
            
            if entities['zone']:
                zones = [z.upper().replace('ZONE', '').strip() for z in entities['zone']]
                query = query.filter(Zone.nom.in_(zones))
            
            return query.limit(15).all()
        except Exception as e:
            print(f"❌ Erreur recherche produit: {e}")
            return []
    
    def recommend_location_for_new_product(self, product_info: Dict) -> Dict:
        """Recommande un emplacement pour un NOUVEAU produit"""
        try:
            db = self.db_session
            
            # 1. Déterminer la zone par catégorie
            category = product_info.get('categorie', '')
            zone_name = self._get_zone_by_category(category)
            
            # 2. Chercher emplacement libre dans la zone optimale
            optimal_location = db.query(Emplacement).filter(
                Emplacement.zone.has(nom=zone_name),
                Emplacement.statut == 'libre'
            ).first()
            
            # 3. Si zone optimale pleine, chercher ailleurs
            if not optimal_location:
                optimal_location = db.query(Emplacement).filter(
                    Emplacement.statut == 'libre'
                ).first()
            
            if optimal_location:
                return {
                    'success': True,
                    'type': 'nouveau',
                    'location': optimal_location,
                    'message': (
                        f'📦 **DÉPÔT NOUVEAU PRODUIT**\n\n'
                        f'📍 **Emplacement recommandé :** `{optimal_location.code}`\n'
                        f'🏷️ **Zone :** {optimal_location.zone.nom}\n'
                        f'📊 **Capacité :** {optimal_location.capacite} unités\n'
                        f'💡 **Conseil :** Scannez le code-barres à l\'arrivée'
                    )
                }
            else:
                return {
                    'success': False,
                    'message': '❌ **AUCUN EMPLACEMENT LIBRE**\n\nL\'entrepôt est complet. Libérez des espaces avant de nouveaux dépôts.'
                }
                
        except Exception as e:
            print(f"❌ Erreur recommandation nouveau produit: {e}")
            return {
                'success': False,
                'message': '❌ Erreur lors de la recherche d\'emplacement'
            }

    def recommend_location_for_existing_product(self, product_reference: str) -> Dict:
        """Recommande où ranger un produit EXISTANT (réapprovisionnement)"""
        try:
            db = self.db_session
            
            # 1. Chercher le produit existant
            existing_product = db.query(Produit).filter(
                Produit.reference == product_reference.upper()
            ).first()
            
            if not existing_product:
                return {
                    'success': False,
                    'message': f'❌ Produit `{product_reference}` non trouvé. Utilisez "déposer" pour un nouveau produit.'
                }
            
            # 2. Vérifier si l'emplacement original a de la place
            original_location = existing_product.emplacement
            if original_location.occupe < original_location.capacite:
                return {
                    'success': True,
                    'type': 'reappro_existing',
                    'location': original_location,
                    'message': (
                        f'🔄 **RÉAPPROVISIONNEMENT**\n\n'
                        f'📦 **Produit :** {existing_product.nom}\n'
                        f'📍 **Remettre à :** `{original_location.code}`\n'
                        f'📊 **Stock actuel :** {existing_product.quantite} unités\n'
                        f'💡 **Capacité restante :** {original_location.capacite - original_location.occupe} unités'
                    )
                }
            
            # 3. Si emplacement plein, chercher à proximité
            nearby_location = db.query(Emplacement).filter(
                Emplacement.zone_id == original_location.zone_id,
                Emplacement.statut == 'libre'
            ).first()
            
            if nearby_location:
                return {
                    'success': True,
                    'type': 'reappro_nearby',
                    'location': nearby_location,
                    'message': (
                        f'🔄 **RÉAPPROVISIONNEMENT**\n\n'
                        f'📦 **Produit :** {existing_product.nom}\n'
                        f'📍 **Emplacement original plein** → **Nouvel emplacement :** `{nearby_location.code}`\n'
                        f'🏷️ **Même zone :** {nearby_location.zone.nom}\n'
                        f'📊 **Capacité :** {nearby_location.capacite} unités\n'
                        f'⚠️ **Mettre à jour la fiche produit**'
                    )
                }
            
            # 4. Fallback général
            free_location = db.query(Emplacement).filter(
                Emplacement.statut == 'libre'
            ).first()
            
            if free_location:
                return {
                    'success': True,
                    'type': 'reappro_fallback',
                    'location': free_location,
                    'message': (
                        f'🔄 **RÉAPPROVISIONNEMENT**\n\n'
                        f'📦 **Produit :** {existing_product.nom}\n'
                        f'📍 **Zone saturée** → **Emplacement disponible :** `{free_location.code}`\n'
                        f'🏷️ **Zone :** {free_location.zone.nom}\n'
                        f'📊 **Capacité :** {free_location.capacite} unités\n'
                        f'⚠️ **Mettre à jour la fiche produit**'
                    )
                }
            else:
                return {
                    'success': False,
                    'message': '❌ **ENTREPÔT COMPLET**\n\nAucun emplacement libre pour le réapprovisionnement.'
                }
                
        except Exception as e:
            print(f"❌ Erreur recommandation réapprovisionnement: {e}")
            return {
                'success': False,
                'message': '❌ Erreur lors de la recherche d\'emplacement'
            }

    def _get_zone_by_category(self, category: str) -> str:
        """Détermine la zone optimale par catégorie"""
        category_lower = category.lower() if category else ''
        
        if any(word in category_lower for word in ['électronique', 'electronique', 'high-tech', 'smartphone', 'tablette', 'casque']):
            return 'Zone A'
        elif any(word in category_lower for word in ['ménager', 'menager', 'electroménager', 'aspirateur', 'machine', 'café']):
            return 'Zone B'
        elif any(word in category_lower for word in ['alimentaire', 'alimentation', 'café', 'thé', 'boisson', 'grains']):
            return 'Zone C'
        elif any(word in category_lower for word in ['fragile', 'luxe', 'décoration', 'cristal', 'vase']):
            return 'Zone D'
        else:
            return 'Zone A'  # Zone par défaut

    def search_location(self, location_code: str) -> Optional[Emplacement]:
        try:
            return self.db_session.query(Emplacement).filter(
                Emplacement.code == location_code.upper()
            ).first()
        except Exception as e:
            print(f"❌ Erreur recherche emplacement: {e}")
            return None
    
    def get_warehouse_stats(self) -> Dict:
        try:
            total_products = self.db_session.query(Produit).count()
            total_locations = self.db_session.query(Emplacement).count()
            occupied_locations = self.db_session.query(Emplacement).filter(
                Emplacement.occupe > 0
            ).count()
            
            low_stock = self.db_session.query(Produit).filter(
                Produit.quantite <= Produit.quantite_min
            ).count()
            
            return {
                'total_products': total_products,
                'total_locations': total_locations,
                'occupied_locations': occupied_locations,
                'free_locations': total_locations - occupied_locations,
                'low_stock_products': low_stock,
                'occupation_rate': round((occupied_locations / total_locations * 100) if total_locations > 0 else 0, 1)
            }
        except Exception as e:
            print(f"❌ Erreur statistiques: {e}")
            return {}