from database.models import SessionLocal, Produit
from nlp.processor import NLPProcessor, QueryExecutor

def test_recherche_elec001():
    db = SessionLocal()
    nlp = NLPProcessor()
    query_exec = QueryExecutor()
    
    try:
        # Test 1: Recherche directe en base
        print("🔍 TEST RECHERCHE DIRECTE:")
        produit = db.query(Produit).filter(Produit.reference == 'ELEC001').first()
        if produit:
            print(f"✅ ELEC001 trouvé: {produit.nom}")
        else:
            print("❌ ELEC001 non trouvé en base")
        
        # Test 2: Recherche via QueryExecutor
        print("\n🔍 TEST QUERY EXECUTOR:")
        entities = {'reference': ['ELEC001']}
        produits = query_exec.search_product(entities)  # CORRIGÉ : "search_product" avec "t"
        print(f"Résultats QueryExecutor: {len(produits)} produits")
        for p in produits:
            print(f"  - {p.reference}: {p.nom}")
            
        # Test 3: Test NLP complet
        print("\n🔍 TEST NLP COMPLET:")
        query = "ELEC001"
        processed = nlp.process_query(query)
        print(f"Entités: {processed['entities']}")
        produits_nlp = query_exec.search_product(processed['entities'])  # CORRIGÉ : "search_product" avec "t"
        print(f"Résultats après NLP: {len(produits_nlp)} produits")
        
    finally:
        db.close()

if __name__ == '__main__':
    test_recherche_elec001()