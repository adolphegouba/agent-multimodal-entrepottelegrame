from nlp.processor import NLPProcessor

def test_depot():
    nlp = NLPProcessor()
    
    tests = [
        "Je dois déposer un nouveau smartphone",
        "déposer produit électronique",
        "ranger ELEC001",
        "nouveau smartphone"
    ]
    
    for test in tests:
        print(f"\n🔍 TEST: '{test}'")
        result = nlp.process_query(test)
        print(f"   Intention: {result['intent']}")
        print(f"   Catégorie: {result['entities']['categorie']}")
        print(f"   Produit: {result['entities']['produit']}")
        print(f"   Référence: {result['entities']['reference']}")

if __name__ == '__main__':
    test_depot()