from nlp.processor import NLPProcessor

def test_nlp():
    nlp = NLPProcessor()
    
    tests = [
        "ELEC001",
        "Où se trouve ELEC001 ?",
        "chercher ELEC001",
        "smartphone",
        "trouver produit"
    ]
    
    for test in tests:
        print(f"\n🔍 TEST: '{test}'")
        result = nlp.process_query(test)
        print(f"   Intention: {result['intent']}")
        print(f"   Références: {result['entities']['reference']}")
        print(f"   Produits: {result['entities']['produit']}")

if __name__ == '__main__':
    test_nlp()