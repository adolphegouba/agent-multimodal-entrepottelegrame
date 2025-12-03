from database.models import SessionLocal, Produit

def test_database():
    db = SessionLocal()
    try:
        produits = db.query(Produit).all()
        print('📦 PRODUITS DANS LA BASE:')
        for p in produits:
            print(f'  {p.reference} - {p.nom} - {p.emplacement.code}')
        print(f'\n🎯 TOTAL: {len(produits)} produits')
        
        # Test recherche spécifique
        elec001 = db.query(Produit).filter(Produit.reference == 'ELEC001').first()
        if elec001:
            print(f'\n✅ ELEC001 TROUVÉ: {elec001.nom} en {elec001.emplacement.code}')
        else:
            print('\n❌ ELEC001 NON TROUVÉ')
            
    finally:
        db.close()

if __name__ == '__main__':
    test_database()